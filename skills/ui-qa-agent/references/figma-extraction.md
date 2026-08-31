# Figma Extraction Reference

## Priority: Always Use Figma MCP First

The Figma MCP is connected and should always be the first extraction method. It provides structured design tokens, component specs, and layout intent directly — far richer than a REST API JSON dump.

---

## MCP Tool Usage

### Primary Tools

```
get_figma_data(url="FIGMA_URL")
→ Returns: full component tree, layout specs, style bindings, variable references

download_figma_images(file_key="FILE_KEY", node_ids=["1:23", "1:45"])
→ Returns: PNG exports of specified frames saved to disk

figma_check_design_parity(file_key="FILE_KEY", node_id="1:23")
→ Returns: scored diff report with flagged discrepancies (if available)

get_code(file_key="FILE_KEY", node_id="1:23")
→ Returns: CSS/component code with exact token bindings
```

### Specific Prompt for MCP Extraction

When calling MCP, always be explicit:

> "Extract the [Frame Name] frame from Figma file [FILE_KEY]. Include:
> - All typography tokens (font-family, font-size, font-weight, line-height, color) per text node
> - All color tokens with hex values and semantic names
> - All spacing values (padding, gap, margin) from Auto Layout
> - All component names and their variants
> - Border radius and shadow values
> - Export the frame as a PNG screenshot"

---

## URL Parsing

```python
import re
from urllib.parse import urlparse, parse_qs

def parse_figma_url(url):
    """
    Supported formats:
    https://www.figma.com/design/FILE_KEY/Title?node-id=NODE_ID
    https://www.figma.com/file/FILE_KEY/Title?node-id=NODE_ID
    """
    parsed = urlparse(url)
    path_parts = parsed.path.strip("/").split("/")

    # file_key is always the segment after 'design' or 'file'
    file_key = path_parts[1] if len(path_parts) > 1 else None

    # node_id: URL uses '-', API uses ':'
    params = parse_qs(parsed.query)
    node_id_raw = params.get("node-id", [None])[0]
    node_id = node_id_raw.replace("-", ":") if node_id_raw else None

    return file_key, node_id
```

---

## REST API Fallback

Only use if MCP is unavailable or returns an error.

### Authentication

```python
headers = {
    "X-Figma-Token": "YOUR_FIGMA_ACCESS_TOKEN"  # Ask user to provide
}
```

### Key Endpoints

```python
BASE = "https://api.figma.com/v1"

# Get full file structure
GET {BASE}/files/{file_key}

# Get specific node
GET {BASE}/files/{file_key}/nodes?ids={node_id}

# Get styles
GET {BASE}/files/{file_key}/styles

# Export images
GET {BASE}/images/{file_key}?ids={node_id}&format=png&scale=2
```

### Node Types to Parse

| Node Type | What to Extract |
|---|---|
| `FRAME` | width, height, background fills, padding, itemSpacing |
| `TEXT` | characters, fontSize, fontFamily, fontWeight, fills (color), lineHeightPx |
| `RECTANGLE` / `VECTOR` | fills (color), cornerRadius, strokes |
| `COMPONENT` / `INSTANCE` | name, component key, variant properties |
| `GROUP` | children (recurse into) |
| `AUTO_LAYOUT` (on FRAME) | paddingLeft, paddingRight, paddingTop, paddingBottom, itemSpacing, direction |

### Color Extraction

```python
def extract_color(fills):
    """Extract hex color from Figma fills array."""
    if not fills:
        return None
    fill = fills[0]
    if fill.get("type") != "SOLID":
        return None
    c = fill["color"]
    r, g, b = int(c["r"]*255), int(c["g"]*255), int(c["b"]*255)
    a = c.get("a", 1.0)
    return f"#{r:02X}{g:02X}{b:02X}", round(a, 2)
```

### Typography Extraction

```python
def extract_typography(node):
    style = node.get("style", {})
    fills = node.get("fills", [])
    return {
        "text": node.get("characters", ""),
        "font_family": style.get("fontFamily", ""),
        "font_size": style.get("fontSize", 0),
        "font_weight": style.get("fontWeight", 400),
        "line_height": style.get("lineHeightPx", 0),
        "color": extract_color(fills)
    }
```

### Spacing from Auto Layout

```python
def extract_spacing(node):
    return {
        "padding_top":    node.get("paddingTop", 0),
        "padding_right":  node.get("paddingRight", 0),
        "padding_bottom": node.get("paddingBottom", 0),
        "padding_left":   node.get("paddingLeft", 0),
        "gap":            node.get("itemSpacing", 0),
        "direction":      node.get("layoutMode", "NONE")  # HORIZONTAL / VERTICAL
    }
```

---

## Handling Private Files

If the Figma file is private and REST API returns 403:

1. Tell the user: "The Figma file requires authentication. Please either:
   a. Make the file publicly viewable (View → Share → Anyone with the link), or
   b. Provide your Figma Personal Access Token (Settings → Security → Personal access tokens), or
   c. Export each design frame as PNG and upload them here."
2. If user provides a token, add it to the `X-Figma-Token` header.
3. If user uploads PNGs, skip token extraction and proceed with image-only comparison.

---

## Output Schema

Always save extracted data to `/tmp/figma_data.json`:

```json
{
  "file_key": "ABC123",
  "frames": [
    {
      "name": "Hero Section",
      "node_id": "1:23",
      "width": 1440,
      "height": 900,
      "background": "#FFFFFF",
      "typography": [
        {
          "text": "Welcome to our platform",
          "font_family": "Inter",
          "font_size": 48,
          "font_weight": 700,
          "line_height": 56,
          "color": "#1A1A1A"
        }
      ],
      "colors": ["#1A1A1A", "#0066FF", "#F5F5F5"],
      "spacing": {
        "padding_top": 80, "padding_right": 120,
        "padding_bottom": 80, "padding_left": 120,
        "gap": 24
      },
      "components": ["PrimaryButton", "HeroImage", "NavBar"],
      "border_radius": 8,
      "image_path": "/tmp/figma_exports/hero.png"
    }
  ],
  "design_tokens": {
    "colors": {
      "primary": "#0066FF",
      "text-primary": "#1A1A1A",
      "background": "#FFFFFF"
    },
    "typography": {
      "heading-xl": {"font": "Inter", "size": 48, "weight": 700},
      "body": {"font": "Inter", "size": 16, "weight": 400}
    },
    "spacing": {
      "xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 48
    }
  }
}
```
