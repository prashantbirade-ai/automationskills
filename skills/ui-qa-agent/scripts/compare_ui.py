#!/usr/bin/env python3
"""
compare_ui.py — Pixel diff + CSS comparison engine.
Merges pixel diff results with CSS value comparisons and outputs bugs.json.
"""

import argparse
import json
import os
import re


def load_json(path):
    with open(path) as f:
        return json.load(f)


def hex_to_rgb(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def parse_rgb(css_color):
    nums = re.findall(r"[\d.]+", css_color)
    if len(nums) >= 3:
        return int(float(nums[0])), int(float(nums[1])), int(float(nums[2]))
    return None


def colors_match(figma_hex, css_color, tolerance=5):
    if not figma_hex or not css_color:
        return True
    fr, fg, fb = hex_to_rgb(figma_hex)
    parsed = parse_rgb(css_color)
    if not parsed:
        return True
    wr, wg, wb = parsed
    return abs(fr - wr) <= tolerance and abs(fg - wg) <= tolerance and abs(fb - wb) <= tolerance


def fonts_match(figma_font, css_font_family):
    if not figma_font or not css_font_family:
        return True
    figma_clean = figma_font.lower().strip().strip("\"'")
    css_first = css_font_family.split(",")[0].lower().strip().strip("\"'")
    return figma_clean == css_first or figma_clean in css_first


def spacing_matches(figma_px, css_value, threshold=4):
    if not css_value or figma_px is None:
        return True
    nums = re.findall(r"[\d.]+", str(css_value))
    if not nums:
        return True
    px = float(nums[0])
    if "rem" in str(css_value):
        px *= 16
    return abs(figma_px - px) <= threshold


def compare_css(figma_data, css_values):
    bugs = []
    desktop_css = css_values.get("desktop", {})

    for frame in figma_data.get("frames", []):
        frame_name = frame.get("name", "Unknown Frame")

        # Check typography
        for typo in frame.get("typography", []):
            font = typo.get("font_family", "")
            size = typo.get("font_size", 0)
            color = typo.get("color")

            # Compare against h1 or h2 CSS
            for el_key in ("h1", "h2", "body_text"):
                el_css = desktop_css.get(el_key, {})
                if not el_css:
                    continue

                # Font family
                if not fonts_match(font, el_css.get("fontFamily", "")):
                    bugs.append({
                        "component": frame_name,
                        "issue_type": "Font",
                        "description": f"Font family mismatch on {el_key}",
                        "expected": font,
                        "actual": el_css.get("fontFamily", "unknown"),
                        "severity": "Major",
                        "region_hint": "top-center",
                        "source": "css",
                    })
                    break  # Only report once per frame

                # Color
                if color and not colors_match(color, el_css.get("color", "")):
                    bugs.append({
                        "component": frame_name,
                        "issue_type": "Color",
                        "description": f"Text color mismatch on {el_key}",
                        "expected": color,
                        "actual": el_css.get("color", "unknown"),
                        "severity": "Major",
                        "region_hint": "top-center",
                        "source": "css",
                    })
                    break

        # Check button styles
        btn_css = desktop_css.get("primary_button", {})
        if btn_css:
            for color in frame.get("colors", []):
                if not colors_match(color, btn_css.get("backgroundColor", "")):
                    bugs.append({
                        "component": f"{frame_name} — CTA Button",
                        "issue_type": "Button Style",
                        "description": "Button background color does not match design",
                        "expected": color,
                        "actual": btn_css.get("backgroundColor", "unknown"),
                        "severity": "Major",
                        "region_hint": "middle-center",
                        "source": "css",
                    })
                    break

        # Check spacing
        spacing = frame.get("spacing", {})
        nav_css = desktop_css.get("nav", {})
        if nav_css and spacing.get("padding_top"):
            if not spacing_matches(spacing["padding_top"], nav_css.get("padding", ""), threshold=8):
                bugs.append({
                    "component": f"{frame_name} — Navigation",
                    "issue_type": "Spacing",
                    "description": "Navigation padding does not match design",
                    "expected": f"{spacing['padding_top']}px top padding",
                    "actual": nav_css.get("padding", "unknown"),
                    "severity": "Minor",
                    "region_hint": "top-center",
                    "source": "css",
                })

    return bugs


def pixel_diff(figma_image_path, website_image_path, threshold=4):
    """Run pixel diff and return approximate changed regions."""
    try:
        from PIL import Image, ImageChops
        import numpy as np

        figma_img = Image.open(figma_image_path).convert("RGB")
        site_img = Image.open(website_image_path).convert("RGB")

        # Resize to same dimensions for comparison
        min_w = min(figma_img.width, site_img.width)
        min_h = min(figma_img.height, site_img.height)
        figma_img = figma_img.resize((min_w, min_h))
        site_img = site_img.resize((min_w, min_h))

        diff = ImageChops.difference(figma_img, site_img)
        arr = list(diff.getdata())
        changed_pixels = sum(1 for p in arr if max(p) > threshold * 10)
        total_pixels = min_w * min_h
        diff_percent = (changed_pixels / total_pixels) * 100

        return diff_percent
    except Exception as e:
        print(f"Pixel diff error: {e}")
        return 0


def deduplicate(bugs):
    seen = set()
    unique = []
    for bug in bugs:
        key = (
            bug.get("component", "").lower().strip(),
            bug.get("issue_type", "").lower().strip(),
            bug.get("description", "")[:60].lower().strip(),
        )
        if key not in seen:
            seen.add(key)
            unique.append(bug)
    return unique


def compare(figma_path, screenshots_dir, out_path):
    figma_data = load_json(figma_path)

    css_values_path = os.path.join(screenshots_dir, "css_values.json")
    css_values = load_json(css_values_path) if os.path.exists(css_values_path) else {}

    bugs = []

    # CSS comparison
    css_bugs = compare_css(figma_data, css_values)
    bugs.extend(css_bugs)
    print(f"CSS comparison found {len(css_bugs)} issues")

    # Pixel diff for each frame
    for frame in figma_data.get("frames", []):
        figma_img = frame.get("image_path")
        if not figma_img or not os.path.exists(figma_img):
            continue

        site_img = os.path.join(screenshots_dir, "desktop_section_00.png")
        if not os.path.exists(site_img):
            site_img = os.path.join(screenshots_dir, "desktop_full.png")
        if not os.path.exists(site_img):
            continue

        diff_pct = pixel_diff(figma_img, site_img)
        if diff_pct > 10:
            bugs.append({
                "component": frame.get("name", "Page"),
                "issue_type": "Layout",
                "description": f"Significant visual difference detected ({diff_pct:.1f}% of pixels differ)",
                "expected": "Matches Figma design",
                "actual": f"{diff_pct:.1f}% pixel difference from design",
                "severity": "Major" if diff_pct > 25 else "Minor",
                "region_hint": "middle-center",
                "source": "pixel_diff",
            })

    # Deduplicate
    bugs = deduplicate(bugs)

    # Add BUG IDs
    for i, bug in enumerate(bugs, 1):
        bug["id"] = f"BUG-{i:03d}"

    os.makedirs(os.path.dirname(out_path) if os.path.dirname(out_path) else ".", exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(bugs, f, indent=2)

    print(f"Found {len(bugs)} total issues. Saved to {out_path}")
    return bugs


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--figma", default="/tmp/figma_data.json")
    parser.add_argument("--screenshots", default="/tmp/screenshots/")
    parser.add_argument("--out", default="/tmp/bugs.json")
    args = parser.parse_args()
    compare(args.figma, args.screenshots, args.out)
