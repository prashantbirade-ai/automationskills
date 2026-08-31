#!/usr/bin/env python3
"""
crawl_site.py — Playwright crawler for live/preview sanity check.
Captures screenshots, DOM state, console errors, and performance metrics.
"""

import argparse
import json
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Page


def collect_console_errors(page: Page) -> list:
    errors = []
    page.on("console", lambda msg: errors.append({"type": msg.type, "text": msg.text}) if msg.type == "error" else None)
    return errors


def get_perf_metrics(page: Page) -> dict:
    try:
        metrics = page.evaluate("""() => {
            const t = window.performance.timing;
            return {
                ttfb: t.responseStart - t.navigationStart,
                dom_loaded: t.domContentLoadedEventEnd - t.navigationStart,
                page_loaded: t.loadEventEnd - t.navigationStart
            };
        }""")
        return metrics
    except Exception:
        return {"ttfb": -1, "dom_loaded": -1, "page_loaded": -1}


def capture_page(page: Page, url: str, name: str, out_dir: Path) -> dict:
    console_errors = []
    page.on("console", lambda msg: console_errors.append({"type": msg.type, "text": msg.text}) if msg.type == "error" else None)

    failed_requests = []
    page.on("requestfailed", lambda req: failed_requests.append(req.url))

    try:
        page.goto(url, wait_until="networkidle", timeout=30000)
    except Exception as e:
        page.goto(url, wait_until="domcontentloaded", timeout=30000)

    time.sleep(1)  # Allow lazy-loaded content

    screenshot_path = str(out_dir / f"{name}.png")
    page.screenshot(path=screenshot_path, full_page=True)

    perf = get_perf_metrics(page)

    # Capture key element states
    element_data = page.evaluate("""() => {
        const get = (sel) => {
            const el = document.querySelector(sel);
            return el ? { exists: true, text: el.innerText?.trim().slice(0, 200), visible: el.offsetParent !== null } : { exists: false };
        };
        const getAll = (sel) => [...document.querySelectorAll(sel)].length;
        return {
            title: document.title,
            h1: get('h1')?.text,
            nav_links: getAll('nav a'),
            product_cards: getAll('.product-card, .product-item, .grid__item[data-product-id], [class*="product-card"]'),
            atc_button: get('button[name="add"], .btn-add-to-cart, [data-action="add-to-cart"]'),
            price: get('.price__regular .money, .product__price .money, [itemprop="price"]')?.text,
            cart_count: get('.cart-count, .cart__count, [data-cart-count]')?.text,
            search_box: get('input[type="search"], input[name="q"]')?.exists,
        };
    }""")

    return {
        "url": url,
        "name": name,
        "screenshot": screenshot_path,
        "perf": perf,
        "elements": element_data,
        "console_errors": console_errors,
        "failed_requests": failed_requests[:20],
    }


def crawl(base_url: str, env: str, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}

    pages_to_crawl = [
        ("homepage", base_url.rstrip("/")),
        ("collection", base_url.rstrip("/") + "/collections/all"),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # Homepage
        print(f"[{env}] Crawling homepage...")
        results["homepage"] = capture_page(page, pages_to_crawl[0][1], "homepage", out_dir)

        # Try to find collection link from nav
        try:
            collection_links = page.eval_on_selector_all("nav a", "els => els.map(e => e.href)")
            collection_url = next((l for l in collection_links if "/collections/" in l), pages_to_crawl[1][1])
        except Exception:
            collection_url = pages_to_crawl[1][1]

        print(f"[{env}] Crawling collection: {collection_url}")
        results["collection"] = capture_page(page, collection_url, "collection", out_dir)

        # Try to find first product from collection
        try:
            product_url = page.eval_on_selector(
                "a[href*='/products/']",
                "el => el.href"
            )
            print(f"[{env}] Crawling product: {product_url}")
            results["product"] = capture_page(page, product_url, "product", out_dir)

            # Add to cart
            try:
                page.click("button[name='add'], .btn-add-to-cart, [data-action='add-to-cart']", timeout=5000)
                time.sleep(2)
                results["product"]["atc_clicked"] = True
            except Exception:
                results["product"]["atc_clicked"] = False

        except Exception as e:
            print(f"[{env}] Could not find product link: {e}")
            results["product"] = {"error": str(e)}

        # Cart
        print(f"[{env}] Crawling cart...")
        cart_url = base_url.rstrip("/") + "/cart"
        results["cart"] = capture_page(page, cart_url, "cart", out_dir)

        browser.close()

    output_file = out_dir / "crawl_results.json"
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)

    print(f"[{env}] Results saved to {output_file}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="Base URL to crawl")
    parser.add_argument("--env", required=True, choices=["live", "preview"], help="Environment name")
    parser.add_argument("--out", required=True, help="Output directory")
    args = parser.parse_args()

    crawl(args.url, args.env, Path(args.out))
