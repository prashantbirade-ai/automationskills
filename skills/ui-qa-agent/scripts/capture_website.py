#!/usr/bin/env python3
"""
capture_website.py — Playwright screenshot + CSS value capture.
Captures full-page, section crops, and extracts computed CSS values.
"""

import argparse
import json
import os
import subprocess
import sys


def check_network(url):
    """Returns True if domain is reachable."""
    domain = url.split("/")[2]
    result = subprocess.run(
        ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "5", f"https://{domain}"],
        capture_output=True, text=True
    )
    code = result.stdout.strip()
    return code not in ("000", "403", "")


def capture(url, out_dir):
    os.makedirs(out_dir, exist_ok=True)

    if not check_network(url):
        print(f"NETWORK_BLOCKED: Cannot reach {url}")
        print("Please run this script locally and upload screenshots, or provide them manually.")
        return None

    script = f"""
import asyncio, json, os
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        results = {{}}

        for label, viewport in [("desktop", {{"width": 1440, "height": 900}}), ("mobile", {{"width": 390, "height": 844}})]:
            page = await browser.new_page(viewport=viewport)

            # Block web fonts to avoid timeout
            await page.route("**/*.woff*", lambda r: r.abort())
            await page.route("**/*.ttf", lambda r: r.abort())

            await page.goto("{url}", wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(2000)  # Let any JS animations settle

            out = "{out_dir}"

            # Full page screenshot
            full_path = os.path.join(out, f"{{label}}_full.png")
            await page.screenshot(path=full_path, full_page=True)
            print(f"Captured: {{full_path}}")

            # Section crops every 900px
            total_height = await page.evaluate("document.body.scrollHeight")
            section_idx = 0
            for y in range(0, total_height, 900):
                section_path = os.path.join(out, f"{{label}}_section_{{section_idx:02d}}.png")
                await page.screenshot(
                    path=section_path,
                    clip={{"x": 0, "y": y, "width": viewport["width"], "height": min(900, total_height - y)}}
                )
                print(f"Captured section: {{section_path}}")
                section_idx += 1

            # Extract CSS values for key elements
            css_data = await page.evaluate("""() => {{
                const results = {{}};
                const selectors = {{
                    "h1": "h1, .h1",
                    "h2": "h2, .h2",
                    "body_text": "p",
                    "primary_button": "button, .btn, .button, [class*='btn-primary'], [class*='cta']",
                    "nav": "nav, header, .navbar, .nav",
                    "hero": ".hero, [class*='hero'], section:first-of-type",
                    "footer": "footer"
                }};
                for (const [name, selector] of Object.entries(selectors)) {{
                    const el = document.querySelector(selector);
                    if (el) {{
                        const s = window.getComputedStyle(el);
                        results[name] = {{
                            fontSize: s.fontSize,
                            fontWeight: s.fontWeight,
                            fontFamily: s.fontFamily,
                            color: s.color,
                            backgroundColor: s.backgroundColor,
                            padding: s.padding,
                            margin: s.margin,
                            borderRadius: s.borderRadius,
                            lineHeight: s.lineHeight,
                            display: s.display
                        }};
                    }}
                }}
                return results;
            }}""")
            results[label] = css_data

        await browser.close()

        css_out = os.path.join("{out_dir}", "css_values.json")
        with open(css_out, "w") as f:
            import json
            json.dump(results, f, indent=2)
        print(f"CSS values saved to {{css_out}}")

asyncio.run(main())
"""

    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"ERROR: {result.stderr}")
        return None

    print(result.stdout)
    return out_dir


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Capture website screenshots and CSS values")
    parser.add_argument("--url", required=True, help="Website URL to capture")
    parser.add_argument("--out", default="/tmp/screenshots", help="Output directory")
    args = parser.parse_args()
    capture(args.url, args.out)
