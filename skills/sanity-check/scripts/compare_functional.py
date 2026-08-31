#!/usr/bin/env python3
"""
compare_functional.py — Compares live vs preview crawl results and produces regression findings.
"""

import argparse
import json
from pathlib import Path


IMPACT_MAP = {
    "atc_button": "Critical",
    "price": "Critical",
    "product_cards": "Major",
    "nav_links": "Major",
    "h1": "Major",
    "console_errors": "Major",
    "failed_requests": "Major",
    "search_box": "Minor",
    "cart_count": "Minor",
}

PAGE_FEATURE_MAP = {
    "homepage": [
        ("h1", "Hero Heading"),
        ("nav_links", "Navigation Links Count"),
        ("console_errors", "JavaScript Errors"),
        ("failed_requests", "Failed Network Requests"),
    ],
    "collection": [
        ("product_cards", "Product Listing Count"),
        ("console_errors", "JavaScript Errors"),
        ("failed_requests", "Failed Network Requests"),
    ],
    "product": [
        ("h1", "Product Title"),
        ("price", "Product Price"),
        ("atc_button", "Add to Cart Button"),
        ("atc_clicked", "Add to Cart Action"),
        ("console_errors", "JavaScript Errors"),
        ("failed_requests", "Failed Network Requests"),
    ],
    "cart": [
        ("console_errors", "JavaScript Errors"),
        ("failed_requests", "Failed Network Requests"),
    ],
}


def compare_value(key, live_val, preview_val) -> dict | None:
    """Returns a regression finding dict if values differ, else None."""

    # Normalize
    if isinstance(live_val, list):
        live_str = f"{len(live_val)} errors: {'; '.join([e.get('text','') for e in live_val[:3]])}" if live_val else "None"
        preview_str = f"{len(preview_val)} errors: {'; '.join([e.get('text','') for e in preview_val[:3]])}" if preview_val else "None"
    elif isinstance(live_val, dict):
        live_str = str(live_val)
        preview_str = str(preview_val)
    else:
        live_str = str(live_val) if live_val is not None else "N/A"
        preview_str = str(preview_val) if preview_val is not None else "N/A"

    # Special: count comparison with tolerance
    if key == "product_cards":
        live_int = int(live_val) if live_val else 0
        preview_int = int(preview_val) if preview_val else 0
        if live_int == preview_int:
            return None
        return {
            "issue": f"Product count mismatch: {live_int} on live vs {preview_int} on preview",
            "live_behavior": f"{live_int} products listed",
            "preview_behavior": f"{preview_int} products listed",
        }

    if key == "nav_links":
        live_int = int(live_val) if live_val else 0
        preview_int = int(preview_val) if preview_val else 0
        if live_int == preview_int:
            return None
        return {
            "issue": f"Nav link count changed: {live_int} → {preview_int}",
            "live_behavior": f"{live_int} nav links",
            "preview_behavior": f"{preview_int} nav links",
        }

    if key == "console_errors":
        live_count = len(live_val) if isinstance(live_val, list) else 0
        preview_count = len(preview_val) if isinstance(preview_val, list) else 0
        if preview_count <= live_count:
            return None
        return {
            "issue": f"New JS errors in preview ({preview_count - live_count} new)",
            "live_behavior": f"{live_count} console errors",
            "preview_behavior": f"{preview_count} console errors: {preview_str}",
        }

    if key == "failed_requests":
        live_count = len(live_val) if isinstance(live_val, list) else 0
        preview_count = len(preview_val) if isinstance(preview_val, list) else 0
        if preview_count <= live_count:
            return None
        return {
            "issue": f"More failed requests in preview (+{preview_count - live_count})",
            "live_behavior": f"{live_count} failed requests",
            "preview_behavior": f"{preview_count} failed: {'; '.join((preview_val or [])[:3])}",
        }

    if live_str == preview_str:
        return None

    return {
        "issue": f"Mismatch in {key}",
        "live_behavior": live_str,
        "preview_behavior": preview_str,
    }


def compare(live_dir: Path, preview_dir: Path, out_file: Path):
    live_data = json.loads((live_dir / "crawl_results.json").read_text())
    preview_data = json.loads((preview_dir / "crawl_results.json").read_text())

    findings = []
    issue_id = 1

    for page_key, checks in PAGE_FEATURE_MAP.items():
        live_page = live_data.get(page_key, {})
        preview_page = preview_data.get(page_key, {})

        if "error" in live_page or "error" in preview_page:
            findings.append({
                "id": f"REG-{issue_id:03d}",
                "page": page_key.capitalize(),
                "feature": "Page Load",
                "issue": "Page could not be crawled in one or both environments",
                "live_behavior": live_page.get("error", "OK"),
                "preview_behavior": preview_page.get("error", "OK"),
                "impact": "Critical",
                "status": "Open",
            })
            issue_id += 1
            continue

        live_elems = live_page.get("elements", {})
        preview_elems = preview_page.get("elements", {})

        for elem_key, feature_name in checks:
            live_val = live_elems.get(elem_key) if elem_key not in ("console_errors", "failed_requests", "atc_clicked") else live_page.get(elem_key)
            preview_val = preview_elems.get(elem_key) if elem_key not in ("console_errors", "failed_requests", "atc_clicked") else preview_page.get(elem_key)

            result = compare_value(elem_key, live_val, preview_val)
            if result:
                findings.append({
                    "id": f"REG-{issue_id:03d}",
                    "page": page_key.capitalize(),
                    "feature": feature_name,
                    "issue": result["issue"],
                    "live_behavior": result["live_behavior"],
                    "preview_behavior": result["preview_behavior"],
                    "impact": IMPACT_MAP.get(elem_key, "Minor"),
                    "status": "Open",
                })
                issue_id += 1

        # Perf check
        live_perf = live_page.get("perf", {})
        preview_perf = preview_page.get("perf", {})
        live_load = live_perf.get("page_loaded", 0) or 0
        preview_load = preview_perf.get("page_loaded", 0) or 0

        if live_load > 0 and preview_load > live_load * 1.2:
            findings.append({
                "id": f"REG-{issue_id:03d}",
                "page": page_key.capitalize(),
                "feature": "Page Load Performance",
                "issue": f"Preview loads {round((preview_load/live_load - 1)*100)}% slower than live",
                "live_behavior": f"{live_load}ms",
                "preview_behavior": f"{preview_load}ms",
                "impact": "Major",
                "status": "Open",
            })
            issue_id += 1

    print(f"\n{'='*60}")
    print(f"SANITY CHECK RESULTS: {len(findings)} issues found")
    print(f"{'='*60}")

    by_impact = {"Critical": [], "Major": [], "Minor": []}
    for f in findings:
        by_impact[f["impact"]].append(f)

    for impact, items in by_impact.items():
        if items:
            print(f"\n🔴 {impact}: {len(items)}" if impact == "Critical" else
                  f"\n🟠 {impact}: {len(items)}" if impact == "Major" else
                  f"\n🟡 {impact}: {len(items)}")
            for item in items:
                print(f"  [{item['id']}] {item['page']} > {item['feature']}: {item['issue']}")

    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w") as f:
        json.dump(findings, f, indent=2)

    print(f"\nDetailed results: {out_file}")
    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", required=True)
    parser.add_argument("--preview", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    compare(Path(args.live), Path(args.preview), Path(args.out))
