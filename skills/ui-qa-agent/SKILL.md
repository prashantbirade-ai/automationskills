---
name: ui-qa-agent
description: "Automated UI/visual QA agent that compares a Figma design against a live website and generates a structured Excel bug report grouped by component. Use this skill whenever the user provides a Figma URL and a website URL, OR when they upload design PNG/image files and want to compare them against a live site. Triggers include: run a visual QA, find UI mismatches, check design consistency, design fidelity, visual drift, design parity, audit a webpage against its design specs, compare figma to live, visual regression test, pixel diff, QA the frontend, I exported my designs, here are my design screenshots. Also triggers when the user uploads PNG/image files alongside a website URL even without explicitly mentioning QA."
author: Prashant Birade
---

# UI QA Agent Skill

## Overview

This skill runs a full visual comparison between a Figma design and a live website,
then outputs a professional Excel bug report with annotated screenshots and a component pass/fail summary.

**Key inputs (choose one):**
- Figma design URL (share link or file URL with node-id) — used with MCP or REST API
- **OR** Exported PNG/PDF frames from Figma — no API key or MCP needed
- Live website URL (page to compare)

**Key outputs:**
- `QA_BugReport.xlsx` — structured Excel bug report with annotated screenshots, component pass/fail summary, and all issues
- `QA_BugReport.gs` — Google Apps Script for a live, colour-coded Google Sheets bug tracker with dashboard

---

## Step 0 — Setup

Install dependencies and confirm environment:

```bash
pip install playwright openpyxl Pillow requests --break-system-packages -q
python -m playwright install chromium
```

---

## Step 1 — Extract Figma Design Data (MCP Primary Path)

**Always try Figma MCP first** — it provides richer structured data than the REST API and directly surfaces design tokens, component specs, and layout intent.

### 1A — Using Figma MCP (Preferred)

Use the connected Figma MCP tools to extract design data:

```
1. Get file structure:
   → Call get_figma_data with the Figma file URL/node-id
   → Returns component hierarchy, design tokens, variables, layout specs

2. Extract design tokens:
   → Colors (hex values, semantic names)
   → Typography (font-family, font-size, font-weight, line-height per text node)
   → Spacing (padding, gap, margin from Auto Layout)
   → Border radius, shadows, effects

3. Export frame images:
   → Use download_figma_images or get_screenshot for each section/frame
   → Save to /tmp/figma_exports/{frame_name}.png

4. Check design parity (if available):
   → Use figma_check_design_parity to get an initial scored diff report
   → Provides a head start on known discrepancies
```

Parse the Figma URL to extract FILE_KEY and NODE_ID:
- URL format: `https://www.figma.com/design/FILE_KEY/...?node-id=NODE_ID`
- Node ID uses `-` in URLs but `:` in API calls — replace `-` with `:`

Save all extracted data to `/tmp/figma_data.json`:
```json
{
  "frames": [
    {
      "name": "Hero Section",
      "width": 1440,
      "height": 900,
      "background": "#FFFFFF",
      "typography": [{"text": "...", "font": "Inter", "size": 48, "weight": 700, "color": "#1A1A1A"}],
      "colors": ["#1A1A1A", "#0066FF"],
      "spacing": {"padding": "80px 120px", "gap": "24px"},
      "components": ["PrimaryButton", "HeroImage", "NavBar"],
      "image_path": "/tmp/figma_exports/hero.png"
    }
  ],
  "design_tokens": {
    "colors": {},
    "typography": {},
    "spacing": {}
  }
}
```

### 1B — Fallback: REST API

If Figma MCP is unavailable or returns an error:

```bash
python scripts/figma_extractor.py --url "FIGMA_URL" --out /tmp/figma_data.json
```

If the file is private and requires auth, proceed to **1C** below.

---

### 1C — No MCP, No API: User Exports PNGs from Figma ✅

**Use this when:** The user has no Figma token, MCP is not available, or they just want the quickest path.

**Ask the user to do this in Figma:**

> "Please export your design frames as PNG files and upload them here. To export from Figma:
> 1. Select the frame(s) you want to compare (click the frame name in the left panel)
> 2. In the right panel, scroll to **Export** at the bottom
> 3. Set format to **PNG**, scale to **2x** (for sharp screenshots)
> 4. Click **Export [frame name]**
> 5. Upload all exported PNGs to this chat"

**What to ask for:**
- One PNG per page section (e.g. `hero.png`, `navbar.png`, `footer.png`) — preferred
- OR one full-page PNG if they've designed it as a single tall frame
- If they have mobile designs, ask for those too (labelled `mobile_*.png`)

**Once images are uploaded, do this:**

```python
# scripts/process_uploaded_designs.py
import os, json, shutil
from PIL import Image

def process_uploads(upload_paths, out_dir="/tmp/figma_exports"):
    os.makedirs(out_dir, exist_ok=True)
    frames = []
    for path in upload_paths:
        img = Image.open(path)
        w, h = img.size
        name = os.path.splitext(os.path.basename(path))[0]
        # Normalize name: hero_section, navbar, etc.
        safe_name = name.lower().replace(" ", "_")
        dest = os.path.join(out_dir, f"{safe_name}.png")
        shutil.copy(path, dest)
        frames.append({
            "name": name.replace("_", " ").title(),
            "node_id": None,
            "width": w,
            "height": h,
            "background": None,         # Unknown — inferred by Vision
            "typography": [],           # Unknown — Vision will detect
            "colors": [],               # Unknown — Vision will detect
            "spacing": {},              # Unknown — Vision will detect
            "components": [],           # Unknown — Vision will detect
            "image_path": dest,
            "source": "user_upload"
        })
        print(f"Processed: {name} ({w}x{h})")

    figma_data = {
        "file_key": "user_upload",
        "frames": frames,
        "design_tokens": {},
        "source": "png_export"
    }
    out_path = "/tmp/figma_data.json"
    with open(out_path, "w") as f:
        json.dump(figma_data, f, indent=2)
    print(f"Saved {len(frames)} frames to {out_path}")
    return figma_data
```

**Important differences in PNG-only mode:**

| What changes | How to handle |
|---|---|
| No design tokens available | Claude Vision does all comparison — no CSS token matching |
| No spacing numbers | Vision estimates relative spacing (tight/loose) instead of exact px |
| No font names | Vision identifies font style (serif/sans-serif, bold/regular) visually |
| Frame naming | Use the uploaded filename as the component name |
| Comparison method | Skip Step 3B (CSS comparison) — rely entirely on Steps 3A + 3C |

**Matching uploads to website sections:**

When the user uploads multiple PNGs, map each one to the corresponding website section:
- `navbar.png` → capture `/tmp/screenshots/desktop_section_00.png` (top of page)
- `hero.png` → capture the hero section crop
- `footer.png` → capture the bottom section crop

Use filename keywords to infer the section: `nav/header` → top, `hero/banner` → upper-middle, `footer` → bottom, `pricing/cta` → middle.

If unsure, ask the user: *"Which section of the live website does [filename] correspond to?"*

---

## Step 2 — Capture Website Screenshots

```bash
python scripts/capture_website.py --url "WEBSITE_URL" --out /tmp/screenshots/
```

**Screenshot strategy:**
- Desktop viewport: 1440×900
- Mobile viewport: 390×844
- Wait for network idle before capturing (`waitUntil: 'networkidle'`)
- Block web fonts during capture to avoid font-load timeouts
- Use CDP (`Page.captureScreenshot`) if Playwright `page.screenshot()` times out
- Capture full page + section crops every 900px of scroll height
- Also capture specific components by CSS selector where identifiable
- For each screenshot, extract computed CSS values via Playwright:

```python
styles = page.evaluate("""() => {
  const el = document.querySelector('h1');
  const s = window.getComputedStyle(el);
  return { fontSize: s.fontSize, fontWeight: s.fontWeight, color: s.color, fontFamily: s.fontFamily };
}""")
```

**Fallback if domain is blocked:**
1. Detect: `curl -s -o /dev/null -w "%{http_code}" URL` returns `000` or `403`
2. Inform the user and provide `scripts/capture_website.py` for local execution
3. Accept uploaded screenshots and proceed with visual comparison

---

## Step 3 — Visual Comparison

Read `references/comparison-rules.md` for the full validation ruleset.

### 3A — Pixel Diff (Pillow)

```bash
python scripts/compare_ui.py \
  --figma /tmp/figma_data.json \
  --screenshots /tmp/screenshots/ \
  --out /tmp/bugs.json
```

Uses `ImageChops.difference` to identify changed regions. Ignore differences < 4px.

### 3B — CSS Value Comparison

| Check | Report if |
|---|---|
| Font size | Any difference |
| Font weight | Any difference |
| Colors (hex) | Any difference |
| Spacing/padding | > 4px |
| Border-radius | > 2px |
| Button style | Any difference |
| Layout alignment | Any misalignment |
| Missing elements | In Figma but absent on site |
| Icons/images | Wrong image, missing, wrong size |

### 3C — Claude Vision Semantic Comparison (Most Important Step)

For each Figma frame vs. website screenshot pair, call Claude Vision with this exact structured prompt:

```
You are a professional UI QA engineer. Compare the two images provided:
- Image 1: The Figma design (expected)
- Image 2: The live website screenshot (actual)

Inspect every visible UI section and component. For each issue found, output a JSON array:

[
  {
    "component": "Component or section name (e.g. Hero, NavBar, CTA Button)",
    "issue_type": "Layout | Spacing | Color | Font | Missing Element | Extra Element | Button Style | Image | Alignment | Responsive",
    "description": "Clear human-readable description of the mismatch",
    "expected": "What the Figma design shows",
    "actual": "What the live website shows",
    "severity": "Critical | Major | Minor",
    "region_hint": "top-left | top-center | top-right | middle-left | middle-center | middle-right | bottom-left | bottom-center | bottom-right"
  }
]

Severity guide:
- Critical: Broken layout, missing key content, completely wrong colors, invisible text
- Major: Wrong font, spacing off > 20px, wrong button style, misaligned sections
- Minor: Small spacing differences 4–20px, subtle color variations, icon size differences

Return ONLY the JSON array. No preamble, no explanation.
```

Send both images in one API call (image-then-text ordering for best results).
Merge Vision output with pixel diff and CSS comparison into `/tmp/bugs.json`.
Deduplicate by (component + issue_type + description).

---

## Step 4 — Generate Excel Bug Report with Annotated Screenshots

```bash
python scripts/generate_report.py \
  --bugs /tmp/bugs.json \
  --screenshots /tmp/screenshots/ \
  --figma-images /tmp/figma_exports/ \
  --out /mnt/user-data/outputs/QA_BugReport.xlsx
```

### Report Structure

**Tab 1 — Summary Dashboard**

| Component | Total | Critical | Major | Minor | Status |
|---|---|---|---|---|---|
| Header | 2 | 0 | 1 | 1 | ⚠️ Issues |
| Hero Section | 0 | 0 | 0 | 0 | ✅ Pass |
| CTA Button | 3 | 1 | 2 | 0 | 🔴 Critical |

Overall: `X issues across Y components | Z% components passing`

**Tab 2 — Bug Report**

| Column | Description |
|---|---|
| Bug ID | BUG-001, BUG-002... |
| Page URL | Live page URL tested |
| Component Name | e.g. "Header", "Hero Section", "CTA Button" |
| Issue Type | Layout / Spacing / Color / Font / Missing Element / Button Style / Image |
| Description | Clear human-readable description |
| Expected (Figma) | What the design specifies |
| Actual (Website) | What was found on the live site |
| Severity | Critical / Major / Minor |
| Screenshot (Website) | Annotated thumbnail with red bounding box on bug region |
| Screenshot (Figma) | Figma frame thumbnail |

Sorted by: Component Name → Severity (Critical first)

### Screenshot Annotation

Before embedding in the report, draw a red bounding box around the flagged region using Pillow:

```python
from PIL import Image, ImageDraw

def annotate_screenshot(image_path, region_hint, output_path):
    img = Image.open(image_path)
    draw = ImageDraw.Draw(img)
    w, h = img.size

    region_map = {
        "top-left":      (0,      0,      w//3,    h//3),
        "top-center":    (w//3,   0,      2*w//3,  h//3),
        "top-right":     (2*w//3, 0,      w,       h//3),
        "middle-left":   (0,      h//3,   w//3,    2*h//3),
        "middle-center": (w//3,   h//3,   2*w//3,  2*h//3),
        "middle-right":  (2*w//3, h//3,   w,       2*h//3),
        "bottom-left":   (0,      2*h//3, w//3,    h),
        "bottom-center": (w//3,   2*h//3, 2*w//3,  h),
        "bottom-right":  (2*w//3, 2*h//3, w,       h),
    }
    box = region_map.get(region_hint, (0, 0, w, h))
    draw.rectangle(box, outline="red", width=4)
    img.save(output_path)
    return output_path
```

If Playwright bounding box data is available from CSS inspection, use exact pixel coordinates for precision.

---

## Step 4B — Google Apps Script Bug Report

After generating `bugs.json`, generate `QA_BugReport.gs` for Google Sheets.

### 📋 How to use the Google Apps Script Bug Report

1. Open Google Sheets — create a blank spreadsheet at [sheets.new](https://sheets.new)
2. Click **Extensions → Apps Script**
3. Delete existing code, paste the entire script Claude provides
4. Click **Save**, then **Run → `setupQAReport`**
5. Grant permissions. A **"🐛 QA Tools"** menu will appear.

**To load bugs:**
- Go to the **"Bug Data (Paste Here)"** tab
- Paste the bug rows (one bug per row)
- Click **🐛 QA Tools → Generate / Refresh Report**

| Tab | Contents |
|---|---|
| `Dashboard` | Totals, severity breakdown, component pass/fail |
| `QA Bug Report` | All bugs sorted by component → severity, colour-coded |
| `Bug Data (Paste Here)` | Raw input with dropdowns for Severity & Status |

**Colour coding:**
- 🔴 Critical — full row red
- 🟠 Major — full row orange
- 🟡 Minor — severity cell yellow
- ✅ Pass — component row green in Dashboard

**Bug rows column order:**
```
Bug ID | Page URL | Component Name | Issue Type | Description | Expected (Figma) | Actual (Website) | Severity | Status | Notes
```
Set Status to `Open` for all new bugs.

---

## Step 5 — Present Results

```python
present_files([
  "/mnt/user-data/outputs/QA_BugReport.xlsx",
  "/mnt/user-data/outputs/QA_BugReport.gs",
])
```

Always summarize:
- Component pass/fail overview (e.g. `3/7 components passing`)
- Total bugs: X Critical, Y Major, Z Minor
- Top 3 most impactful issues
- Remind the user to paste `QA_BugReport.gs` into Google Sheets for a live colour-coded tracker

---

## MCP Integration Details

Since Figma MCP is connected, always use these tools in priority order:

| Tool | When to use |
|---|---|
| `get_figma_data` | Always first — primary design extraction |
| `download_figma_images` | Export frame PNGs for visual comparison |
| `figma_check_design_parity` | If available — auto scored diff report |
| `get_code` | Extract component specs and variable bindings |

**Prompt tip:** Be specific — instead of "get the design", say "extract the Hero frame from file ABC123 including all typography tokens, color variables, spacing values, and component names."

---

## Reference Files

- `references/figma-extraction.md` — Figma MCP tool usage, REST API details, node types, style parsing
- `references/comparison-rules.md` — Full validation ruleset with thresholds and examples
- `references/bug-severity.md` — Severity classification guide with business impact examples

## Scripts

- `scripts/figma_extractor.py` — REST API fallback for Figma data extraction
- `scripts/capture_website.py` — Playwright screenshot + CSS value capture
- `scripts/compare_ui.py` — Pixel diff + CSS comparison engine
- `scripts/generate_report.py` — Excel report builder with screenshot annotation
- `scripts/QA_BugReport.gs` — Google Apps Script for Google Sheets bug tracker
