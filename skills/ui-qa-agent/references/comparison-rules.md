# Comparison Rules Reference

## Overview

Three comparison methods run in parallel and their results are merged:
1. **Pixel Diff** — Pillow `ImageChops.difference` for visual changes
2. **CSS Inspection** — Playwright computed styles for exact values
3. **Claude Vision** — Semantic understanding of layout intent and missing elements

---

## Threshold Table

| Check | Method | Report if | Ignore if |
|---|---|---|---|
| Font family | CSS + Vision | Any difference | Same family, different variant (e.g. Inter vs Inter Display) |
| Font size | CSS | Any difference (even 1px) | — |
| Font weight | CSS | Any difference | — |
| Text color | CSS + Vision | Any hex difference | Opacity-only difference < 5% |
| Background color | CSS + Vision | Any hex difference | — |
| Padding / margin | CSS | > 4px difference | ≤ 4px (render rounding) |
| Gap between elements | CSS | > 4px difference | ≤ 4px |
| Border radius | CSS | > 2px difference | ≤ 2px |
| Border width | CSS | Any difference | — |
| Border color | CSS | Any difference | — |
| Box shadow | CSS | Any difference | — |
| Element alignment | Vision | Any visible misalignment | Sub-pixel (< 2px) shifts |
| Missing element | Vision | Present in Figma, absent on site | Hidden elements (display:none intentionally) |
| Extra element | Vision | Present on site, absent in Figma | — |
| Image | Vision | Wrong image, wrong size, missing | Lazy-loaded images (flag as "needs verification") |
| Icon | Vision + Pixel | Wrong icon, wrong size, wrong color | — |
| Button label | Vision | Different text | Capitalisation differences only |
| Button style | CSS + Vision | Background, border-radius, padding mismatch | — |
| Link color | CSS | Any difference | — |
| Responsive layout | Vision | Structural differences on mobile vs. Figma mobile frame | Minor reflow of text |

---

## Color Comparison Rules

```python
def colors_match(figma_hex, website_rgb_string):
    """
    Compare Figma hex color to browser computed rgb() string.
    Returns True if colors match within tolerance.
    """
    import re

    # Parse browser rgb(r, g, b) or rgba(r, g, b, a)
    nums = re.findall(r'\d+\.?\d*', website_rgb_string)
    if not nums:
        return False
    wr, wg, wb = int(nums[0]), int(nums[1]), int(nums[2])

    # Parse Figma hex
    figma_hex = figma_hex.lstrip('#')
    fr, fg, fb = int(figma_hex[0:2], 16), int(figma_hex[2:4], 16), int(figma_hex[4:6], 16)

    # Allow tolerance of ±3 per channel (rendering differences)
    tolerance = 3
    return (abs(fr - wr) <= tolerance and
            abs(fg - wg) <= tolerance and
            abs(fb - wb) <= tolerance)
```

---

## Font Comparison Rules

```python
def fonts_match(figma_font, css_font_family):
    """
    Figma: "Inter"
    CSS: '"Inter", -apple-system, BlinkMacSystemFont, ...'
    """
    figma_clean = figma_font.lower().strip().strip('"\'')
    css_first = css_font_family.split(',')[0].lower().strip().strip('"\'')
    return figma_clean == css_first or figma_clean in css_first
```

---

## Spacing Comparison Rules

```python
def spacing_matches(figma_px, css_value_string, threshold=4):
    """
    figma_px: integer from Figma (e.g. 24)
    css_value_string: browser computed value like "24px" or "1.5rem"
    threshold: report if difference > threshold pixels
    """
    import re
    val = re.findall(r'[\d.]+', css_value_string)
    if not val:
        return True  # Can't parse, skip
    css_px = float(val[0])
    if 'rem' in css_value_string:
        css_px *= 16  # Assume 1rem = 16px
    return abs(figma_px - css_px) <= threshold
```

---

## Vision Comparison: What to Look For

When sending images to Claude Vision, the model should check these in order:

### 1. Structure / Layout
- Is the overall page structure the same? (header, hero, sections, footer order)
- Are columns/grids aligned correctly?
- Are there any sections completely missing?

### 2. Typography
- Are headings the right size relative to body text?
- Do fonts visually match (serif vs sans-serif)?
- Is there any text cut off or overflowing?

### 3. Colors & Branding
- Does the primary color/CTA color match?
- Is the background the correct color?
- Are any elements an obviously wrong color?

### 4. Components
- Are all buttons present and styled correctly?
- Are cards/panels in the right position?
- Are icons present and the right size?

### 5. Images & Media
- Are hero images / background images present?
- Are images the right aspect ratio?
- Are any placeholder images visible that should be real content?

### 6. Spacing & Density
- Does the page feel appropriately spaced vs. the design?
- Are there obvious crowding or large gaps not in the design?

---

## Deduplication Rules

After merging results from all three methods:

```python
def deduplicate_bugs(bugs):
    seen = set()
    unique = []
    for bug in bugs:
        key = (
            bug["component"].lower().strip(),
            bug["issue_type"].lower().strip(),
            bug["description"][:60].lower().strip()  # First 60 chars
        )
        if key not in seen:
            seen.add(key)
            unique.append(bug)
    return unique
```

---

## Edge Cases

| Scenario | How to handle |
|---|---|
| Lazy-loaded images not visible in screenshot | Flag as "Image: Needs manual verification — may be lazy-loaded" with Minor severity |
| Animated elements (carousels, sliders) | Capture first/default state only; note in description |
| Web fonts not loaded | Screenshots captured with `--block-fonts` flag; compare shapes/weights only |
| Dark mode | Only compare against the mode shown in the Figma design; note if site has dark mode toggle |
| Hover/active states | Do not compare — only compare default/resting state |
| Dynamic content (user data, live prices) | Skip text content comparison for dynamic fields; compare structure only |
| Responsive breakpoints | Compare desktop (1440px) vs Figma desktop frame, and mobile (390px) vs Figma mobile frame separately |
