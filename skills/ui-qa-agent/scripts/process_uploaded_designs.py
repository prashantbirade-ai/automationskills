#!/usr/bin/env python3
"""
process_uploaded_designs.py — Handle user-uploaded Figma PNG exports.
Use this when MCP and REST API are both unavailable.
Converts uploaded PNGs into the standard figma_data.json format.
"""

import argparse
import json
import os
import shutil

try:
    from PIL import Image
except ImportError:
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "Pillow", "--break-system-packages", "-q"])
    from PIL import Image


# Keyword → page region hint mapping
SECTION_HINTS = {
    "nav":     "top-center",
    "header":  "top-center",
    "hero":    "top-center",
    "banner":  "top-center",
    "footer":  "bottom-center",
    "pricing": "middle-center",
    "cta":     "middle-center",
    "card":    "middle-center",
    "feature": "middle-center",
    "section": "middle-center",
}


def infer_region(filename):
    lower = filename.lower()
    for keyword, hint in SECTION_HINTS.items():
        if keyword in lower:
            return hint
    return "middle-center"


def infer_viewport(width):
    """Guess if this is a desktop or mobile design based on width."""
    if width <= 430:
        return "mobile"
    elif width <= 768:
        return "tablet"
    return "desktop"


def process_uploads(upload_paths, out_dir="/tmp/figma_exports"):
    """
    Process a list of uploaded PNG paths into the standard figma_data.json.

    Args:
        upload_paths: list of local file paths to uploaded PNGs
        out_dir: where to copy the normalized PNGs

    Returns:
        dict: figma_data structure ready for compare_ui.py
    """
    os.makedirs(out_dir, exist_ok=True)
    frames = []

    for path in upload_paths:
        if not os.path.exists(path):
            print(f"WARNING: File not found: {path}")
            continue

        ext = os.path.splitext(path)[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            print(f"Skipping non-image file: {path}")
            continue

        try:
            img = Image.open(path).convert("RGB")
            w, h = img.size
        except Exception as e:
            print(f"Cannot open image {path}: {e}")
            continue

        raw_name = os.path.splitext(os.path.basename(path))[0]
        safe_name = raw_name.lower().replace(" ", "_").replace("-", "_")
        dest = os.path.join(out_dir, f"{safe_name}.png")

        # Save as PNG (normalise format)
        img.save(dest, "PNG")

        viewport = infer_viewport(w)
        region = infer_region(safe_name)
        display_name = raw_name.replace("_", " ").replace("-", " ").title()

        frames.append({
            "name": display_name,
            "node_id": None,
            "width": w,
            "height": h,
            "viewport": viewport,
            "background": None,     # Vision will infer
            "typography": [],       # Vision will detect
            "colors": [],           # Vision will detect
            "spacing": {},          # Vision will estimate
            "components": [],       # Vision will identify
            "region_hint": region,
            "image_path": dest,
            "source": "user_upload",
        })
        print(f"✅ Processed: {display_name} ({w}x{h}, {viewport})")

    if not frames:
        print("ERROR: No valid image files found in upload_paths.")
        return None

    figma_data = {
        "file_key": "user_upload",
        "frames": frames,
        "design_tokens": {},
        "source": "png_export",
        "notes": (
            "Design data extracted from user-uploaded PNGs. "
            "Token-level comparison (exact font sizes, spacing px) is not available. "
            "Comparison relies on Claude Vision semantic analysis."
        ),
    }

    out_path = "/tmp/figma_data.json"
    with open(out_path, "w") as f:
        json.dump(figma_data, f, indent=2)

    print(f"\nSaved {len(frames)} frames → {out_path}")
    print("NOTE: Running in Vision-only mode (no design tokens). Steps 3A + 3C will run; Step 3B (CSS comparison) will be skipped.")
    return figma_data


def print_upload_instructions():
    """Print instructions to show the user when asking them to export from Figma."""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║           How to Export Frames from Figma                        ║
╠══════════════════════════════════════════════════════════════════╣
║  1. Open your Figma file                                         ║
║  2. Click the frame name in the left panel to select it          ║
║  3. In the right panel, scroll down to the Export section        ║
║  4. Click the + button to add an export setting                  ║
║  5. Set format to PNG, scale to 2x                               ║
║  6. Click "Export [frame name]"                                  ║
║  7. Repeat for each section (Hero, NavBar, Footer, etc.)         ║
║  8. Upload all exported PNGs here                                ║
╚══════════════════════════════════════════════════════════════════╝

Tips for best results:
  • Export each major section as a separate PNG (not one tall image)
  • Use descriptive names: hero.png, navbar.png, pricing.png, footer.png
  • Export at 2x scale for crisp comparison
  • If you have mobile designs, export those too (mobile_hero.png, etc.)
""")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process user-uploaded Figma PNG exports")
    parser.add_argument("--files", nargs="+", required=True, help="Paths to uploaded PNG files")
    parser.add_argument("--out", default="/tmp/figma_exports", help="Output directory for processed PNGs")
    parser.add_argument("--instructions", action="store_true", help="Print export instructions for the user")
    args = parser.parse_args()

    if args.instructions:
        print_upload_instructions()
    else:
        process_uploads(args.files, args.out)
