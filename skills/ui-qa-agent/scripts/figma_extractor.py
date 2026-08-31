#!/usr/bin/env python3
"""
figma_extractor.py — REST API fallback for Figma data extraction.
Use this only when Figma MCP is unavailable.
"""

import argparse
import json
import os
import re
import requests
from urllib.parse import urlparse, parse_qs


def parse_figma_url(url):
    parsed = urlparse(url)
    path_parts = parsed.path.strip("/").split("/")
    file_key = path_parts[1] if len(path_parts) > 1 else None
    params = parse_qs(parsed.query)
    node_id_raw = params.get("node-id", [None])[0]
    node_id = node_id_raw.replace("-", ":") if node_id_raw else None
    return file_key, node_id


def extract_color(fills):
    if not fills:
        return None
    fill = fills[0]
    if fill.get("type") != "SOLID":
        return None
    c = fill["color"]
    r, g, b = int(c["r"] * 255), int(c["g"] * 255), int(c["b"] * 255)
    return f"#{r:02X}{g:02X}{b:02X}"


def extract_typography(node):
    style = node.get("style", {})
    fills = node.get("fills", [])
    return {
        "text": node.get("characters", "")[:100],
        "font_family": style.get("fontFamily", ""),
        "font_size": style.get("fontSize", 0),
        "font_weight": style.get("fontWeight", 400),
        "line_height": style.get("lineHeightPx", 0),
        "color": extract_color(fills),
    }


def extract_spacing(node):
    return {
        "padding_top": node.get("paddingTop", 0),
        "padding_right": node.get("paddingRight", 0),
        "padding_bottom": node.get("paddingBottom", 0),
        "padding_left": node.get("paddingLeft", 0),
        "gap": node.get("itemSpacing", 0),
        "direction": node.get("layoutMode", "NONE"),
    }


def walk_node(node, typography_list, colors_set, components_list):
    node_type = node.get("type", "")

    if node_type == "TEXT":
        typography_list.append(extract_typography(node))

    fills = node.get("fills", [])
    color = extract_color(fills)
    if color:
        colors_set.add(color)

    if node_type in ("COMPONENT", "INSTANCE"):
        name = node.get("name", "")
        if name:
            components_list.append(name)

    for child in node.get("children", []):
        walk_node(child, typography_list, colors_set, components_list)


def export_frame_image(file_key, node_id, token, out_dir):
    headers = {"X-Figma-Token": token}
    url = f"https://api.figma.com/v1/images/{file_key}?ids={node_id}&format=png&scale=2"
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    image_url = data.get("images", {}).get(node_id.replace(":", "-"))
    if not image_url:
        return None
    img_resp = requests.get(image_url, timeout=30)
    img_resp.raise_for_status()
    safe_name = node_id.replace(":", "_")
    out_path = os.path.join(out_dir, f"{safe_name}.png")
    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(img_resp.content)
    return out_path


def extract(url, token, out_path):
    file_key, node_id = parse_figma_url(url)
    if not file_key:
        raise ValueError(f"Could not parse file key from URL: {url}")

    headers = {"X-Figma-Token": token} if token else {}
    api_url = f"https://api.figma.com/v1/files/{file_key}"
    if node_id:
        api_url = f"https://api.figma.com/v1/files/{file_key}/nodes?ids={node_id}"

    resp = requests.get(api_url, headers=headers, timeout=30)
    if resp.status_code == 403:
        print("ERROR: Figma file is private. Provide a token via --token or ask the user to make the file public.")
        return None
    resp.raise_for_status()
    data = resp.json()

    frames = []
    nodes = data.get("nodes", {data.get("document", {}).get("id", ""): {"document": data.get("document", {})}})

    for nid, node_data in nodes.items():
        doc = node_data.get("document", node_data)
        typography, colors_set, components = [], set(), []
        walk_node(doc, typography, colors_set, components)

        image_path = None
        if token and node_id:
            image_path = export_frame_image(file_key, node_id, token, "/tmp/figma_exports")

        frames.append({
            "name": doc.get("name", "Frame"),
            "node_id": nid,
            "width": doc.get("absoluteBoundingBox", {}).get("width", 1440),
            "height": doc.get("absoluteBoundingBox", {}).get("height", 900),
            "background": extract_color(doc.get("fills", [])) or "#FFFFFF",
            "typography": typography,
            "colors": list(colors_set),
            "spacing": extract_spacing(doc),
            "components": list(set(components)),
            "border_radius": doc.get("cornerRadius", 0),
            "image_path": image_path,
        })

    result = {
        "file_key": file_key,
        "frames": frames,
        "design_tokens": {"colors": {}, "typography": {}, "spacing": {}},
    }

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"Saved Figma data to {out_path}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract Figma design data via REST API")
    parser.add_argument("--url", required=True, help="Figma file or frame URL")
    parser.add_argument("--token", default=os.environ.get("FIGMA_TOKEN", ""), help="Figma personal access token")
    parser.add_argument("--out", default="/tmp/figma_data.json", help="Output JSON path")
    args = parser.parse_args()
    extract(args.url, args.token, args.out)
