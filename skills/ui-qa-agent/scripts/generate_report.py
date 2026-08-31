#!/usr/bin/env python3
"""
generate_report.py — Excel report builder with annotated screenshots and component pass/fail summary.
"""

import argparse
import json
import os
from collections import defaultdict

try:
    import openpyxl
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.drawing.image import Image as XLImage
    from PIL import Image, ImageDraw
except ImportError:
    print("Installing dependencies...")
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "openpyxl", "Pillow", "--break-system-packages", "-q"])
    import openpyxl
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.drawing.image import Image as XLImage
    from PIL import Image, ImageDraw


# ── Colours ────────────────────────────────────────────────────────────────────
RED    = PatternFill("solid", fgColor="FFD7D7")
ORANGE = PatternFill("solid", fgColor="FFE4C4")
YELLOW = PatternFill("solid", fgColor="FFFACD")
GREEN  = PatternFill("solid", fgColor="D7F5D7")
GREY   = PatternFill("solid", fgColor="F2F2F2")
BLUE   = PatternFill("solid", fgColor="D0E8FF")
WHITE  = PatternFill("solid", fgColor="FFFFFF")

SEVERITY_FILL = {"Critical": RED, "Major": ORANGE, "Minor": YELLOW}

THIN = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin")
)

def bold(size=11, color="000000"):
    return Font(bold=True, size=size, color=color)

def normal(size=10):
    return Font(size=size)

def center():
    return Alignment(horizontal="center", vertical="center", wrap_text=True)

def left():
    return Alignment(horizontal="left", vertical="center", wrap_text=True)


# ── Screenshot annotation ──────────────────────────────────────────────────────
REGION_MAP_RATIOS = {
    "top-left":      (0,     0,     1/3,   1/3),
    "top-center":    (1/3,   0,     2/3,   1/3),
    "top-right":     (2/3,   0,     1,     1/3),
    "middle-left":   (0,     1/3,   1/3,   2/3),
    "middle-center": (1/3,   1/3,   2/3,   2/3),
    "middle-right":  (2/3,   1/3,   1,     2/3),
    "bottom-left":   (0,     2/3,   1/3,   1),
    "bottom-center": (1/3,   2/3,   2/3,   1),
    "bottom-right":  (2/3,   2/3,   1,     1),
}

def annotate_screenshot(image_path, region_hint, out_path, thumb_size=(300, 200)):
    try:
        img = Image.open(image_path).convert("RGB")
        w, h = img.size
        draw = ImageDraw.Draw(img)

        ratios = REGION_MAP_RATIOS.get(region_hint, (0, 0, 1, 1))
        box = (int(ratios[0]*w), int(ratios[1]*h), int(ratios[2]*w), int(ratios[3]*h))
        draw.rectangle(box, outline="red", width=max(4, w//120))

        img.thumbnail(thumb_size, Image.LANCZOS)
        img.save(out_path, "PNG")
        return out_path
    except Exception as e:
        print(f"Annotation error for {image_path}: {e}")
        return None


# ── Sheet helpers ──────────────────────────────────────────────────────────────
def set_col_widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

def header_row(ws, headers, row=1, fill=BLUE):
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.font = bold(11)
        cell.fill = fill
        cell.alignment = center()
        cell.border = THIN

def apply_row_fill(ws, row_num, fill, ncols):
    for col in range(1, ncols + 1):
        ws.cell(row=row_num, column=col).fill = fill
        ws.cell(row=row_num, column=col).border = THIN


# ── Summary tab ───────────────────────────────────────────────────────────────
def build_summary(wb, bugs):
    ws = wb.create_sheet("Summary Dashboard", 0)
    ws.sheet_view.showGridLines = False
    ws.row_dimensions[1].height = 40

    # Title
    ws.merge_cells("A1:G1")
    title = ws["A1"]
    title.value = "🔍 UI QA Report — Component Summary"
    title.font = bold(16)
    title.fill = BLUE
    title.alignment = center()

    # Aggregate by component
    comp_stats = defaultdict(lambda: {"Critical": 0, "Major": 0, "Minor": 0})
    for bug in bugs:
        comp = bug.get("component", "Unknown").split("—")[0].strip()
        sev = bug.get("severity", "Minor")
        comp_stats[comp][sev] += 1

    # Header
    headers = ["Component", "Total Issues", "🔴 Critical", "🟠 Major", "🟡 Minor", "Status", "Notes"]
    header_row(ws, headers, row=3)
    set_col_widths(ws, [30, 14, 14, 14, 14, 18, 30])

    total_bugs = len(bugs)
    passing = 0
    row = 4
    for comp, stats in sorted(comp_stats.items()):
        total = stats["Critical"] + stats["Major"] + stats["Minor"]
        if total == 0:
            status, status_fill = "✅ Pass", GREEN
            passing += 1
        elif stats["Critical"] > 0:
            status, status_fill = "🔴 Critical Issues", RED
        elif stats["Major"] > 0:
            status, status_fill = "⚠️ Major Issues", ORANGE
        else:
            status, status_fill = "🟡 Minor Issues", YELLOW

        data = [comp, total, stats["Critical"], stats["Major"], stats["Minor"], status, ""]
        for col, val in enumerate(data, 1):
            cell = ws.cell(row=row, column=col, value=val)
            cell.alignment = left() if col in (1, 7) else center()
            cell.border = THIN
            cell.font = normal()
            if col == 6:
                cell.fill = status_fill
            elif col in (3,) and val > 0:
                cell.fill = RED
            elif col in (4,) and val > 0:
                cell.fill = ORANGE
            elif col in (5,) and val > 0:
                cell.fill = YELLOW
        row += 1

    # Overall summary
    row += 1
    ws.merge_cells(f"A{row}:G{row}")
    summary_text = (
        f"Total: {total_bugs} issues  |  "
        f"Critical: {sum(s['Critical'] for s in comp_stats.values())}  |  "
        f"Major: {sum(s['Major'] for s in comp_stats.values())}  |  "
        f"Minor: {sum(s['Minor'] for s in comp_stats.values())}  |  "
        f"{passing}/{len(comp_stats)} components passing"
    )
    cell = ws.cell(row=row, column=1, value=summary_text)
    cell.font = bold(12)
    cell.fill = GREY
    cell.alignment = center()
    cell.border = THIN

    ws.freeze_panes = "A4"
    return ws


# ── Bug report tab ─────────────────────────────────────────────────────────────
def build_bug_report(wb, bugs, screenshots_dir, figma_dir, tmp_dir):
    ws = wb.create_sheet("QA Bug Report", 1)
    ws.sheet_view.showGridLines = False
    ws.row_dimensions[1].height = 40

    ws.merge_cells("A1:J1")
    title = ws["A1"]
    title.value = "🐛 UI QA Bug Report"
    title.font = bold(16)
    title.fill = BLUE
    title.alignment = center()

    headers = [
        "Bug ID", "Page URL", "Component", "Issue Type",
        "Description", "Expected (Figma)", "Actual (Website)",
        "Severity", "Screenshot (Website)", "Screenshot (Figma)"
    ]
    header_row(ws, headers, row=3)
    set_col_widths(ws, [10, 30, 22, 16, 40, 28, 28, 12, 22, 22])

    # Sort: Component → Severity
    sev_order = {"Critical": 0, "Major": 1, "Minor": 2}
    sorted_bugs = sorted(bugs, key=lambda b: (
        b.get("component", "").split("—")[0].strip(),
        sev_order.get(b.get("severity", "Minor"), 2)
    ))

    os.makedirs(tmp_dir, exist_ok=True)
    row = 4

    for bug in sorted_bugs:
        sev = bug.get("severity", "Minor")
        fill = SEVERITY_FILL.get(sev, WHITE)

        data = [
            bug.get("id", ""),
            "",  # Page URL — filled by user
            bug.get("component", ""),
            bug.get("issue_type", ""),
            bug.get("description", ""),
            bug.get("expected", ""),
            bug.get("actual", ""),
            sev,
            "",  # Screenshot website (image)
            "",  # Screenshot Figma (image)
        ]

        for col, val in enumerate(data, 1):
            cell = ws.cell(row=row, column=col, value=val)
            cell.fill = fill
            cell.border = THIN
            cell.font = normal()
            cell.alignment = left() if col > 2 else center()

        ws.row_dimensions[row].height = 90

        # Annotated website screenshot
        region = bug.get("region_hint", "middle-center")
        site_img_raw = os.path.join(screenshots_dir, "desktop_full.png")
        if os.path.exists(site_img_raw):
            ann_path = os.path.join(tmp_dir, f"ann_{bug.get('id','bug')}.png")
            ann = annotate_screenshot(site_img_raw, region, ann_path)
            if ann and os.path.exists(ann):
                try:
                    img_obj = XLImage(ann)
                    img_obj.width, img_obj.height = 160, 90
                    ws.add_image(img_obj, f"I{row}")
                except Exception as e:
                    print(f"Could not embed screenshot: {e}")

        row += 1

    ws.freeze_panes = "A4"
    return ws


# ── Main ───────────────────────────────────────────────────────────────────────
def generate(bugs_path, screenshots_dir, figma_dir, out_path):
    with open(bugs_path) as f:
        bugs = json.load(f)

    wb = openpyxl.Workbook()
    # Remove default sheet
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    tmp_dir = "/tmp/annotated_screenshots"
    build_summary(wb, bugs)
    build_bug_report(wb, bugs, screenshots_dir, figma_dir, tmp_dir)

    os.makedirs(os.path.dirname(out_path) if os.path.dirname(out_path) else ".", exist_ok=True)
    wb.save(out_path)
    print(f"Report saved to {out_path}")

    critical = sum(1 for b in bugs if b.get("severity") == "Critical")
    major    = sum(1 for b in bugs if b.get("severity") == "Major")
    minor    = sum(1 for b in bugs if b.get("severity") == "Minor")
    print(f"Summary: {len(bugs)} total | {critical} Critical | {major} Major | {minor} Minor")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bugs",         default="/tmp/bugs.json")
    parser.add_argument("--screenshots",  default="/tmp/screenshots/")
    parser.add_argument("--figma-images", default="/tmp/figma_exports/")
    parser.add_argument("--out",          default="/mnt/user-data/outputs/QA_BugReport.xlsx")
    args = parser.parse_args()
    generate(args.bugs, args.screenshots, args.figma_images, args.out)
