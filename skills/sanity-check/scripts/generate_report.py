#!/usr/bin/env python3
"""
generate_report.py — Generates an Excel regression report from comparison results.
"""

import argparse
import json
from pathlib import Path
from datetime import datetime

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


# Colors
COLORS = {
    "Critical": "FFCCCC",
    "Major": "FFE5CC",
    "Minor": "FFFACC",
    "header_bg": "1F3864",
    "header_fg": "FFFFFF",
    "pass_bg": "CCFFCC",
    "alt_row": "F5F5F5",
}


def apply_header(ws, row, cols):
    for col_idx, (col_name, width) in enumerate(cols, 1):
        cell = ws.cell(row=row, column=col_idx, value=col_name)
        cell.font = Font(bold=True, color=COLORS["header_fg"], size=11)
        cell.fill = PatternFill("solid", fgColor=COLORS["header_bg"])
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(
            bottom=Side(style="thin", color="FFFFFF"),
            right=Side(style="thin", color="FFFFFF"),
        )
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.row_dimensions[row].height = 30


def generate_report(findings: list, out_path: Path):
    wb = openpyxl.Workbook()

    # ── Sheet 1: Regression Report ────────────────────────────────────────────
    ws = wb.active
    ws.title = "Regression Report"
    ws.freeze_panes = "A3"

    # Title row
    ws.merge_cells("A1:I1")
    title_cell = ws["A1"]
    title_cell.value = f"Sanity Check — Regression Report  |  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    title_cell.font = Font(bold=True, size=14, color=COLORS["header_fg"])
    title_cell.fill = PatternFill("solid", fgColor=COLORS["header_bg"])
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    cols = [
        ("Issue ID", 12),
        ("Page", 16),
        ("Feature", 22),
        ("Issue", 40),
        ("Live Behavior", 30),
        ("Preview Behavior", 30),
        ("Impact", 12),
        ("Status", 12),
        ("Notes", 30),
    ]
    apply_header(ws, 2, cols)

    impact_order = {"Critical": 0, "Major": 1, "Minor": 2}
    sorted_findings = sorted(findings, key=lambda x: (impact_order.get(x.get("impact", "Minor"), 3), x.get("page", "")))

    for row_idx, finding in enumerate(sorted_findings, 3):
        impact = finding.get("impact", "Minor")
        row_color = COLORS.get(impact, COLORS["alt_row"])

        values = [
            finding.get("id", ""),
            finding.get("page", ""),
            finding.get("feature", ""),
            finding.get("issue", ""),
            finding.get("live_behavior", ""),
            finding.get("preview_behavior", ""),
            impact,
            finding.get("status", "Open"),
            finding.get("notes", ""),
        ]

        for col_idx, value in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.fill = PatternFill("solid", fgColor=row_color)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(
                bottom=Side(style="thin", color="DDDDDD"),
                right=Side(style="thin", color="DDDDDD"),
            )
            if col_idx == 7:  # Impact column bold
                cell.font = Font(bold=True)

        ws.row_dimensions[row_idx].height = 40

    ws.auto_filter.ref = f"A2:{get_column_letter(len(cols))}2"

    # ── Sheet 2: Summary Dashboard ────────────────────────────────────────────
    ws2 = wb.create_sheet("Summary")

    ws2.column_dimensions["A"].width = 25
    ws2.column_dimensions["B"].width = 15

    ws2.merge_cells("A1:B1")
    ws2["A1"] = "Sanity Check Summary"
    ws2["A1"].font = Font(bold=True, size=14, color=COLORS["header_fg"])
    ws2["A1"].fill = PatternFill("solid", fgColor=COLORS["header_bg"])
    ws2["A1"].alignment = Alignment(horizontal="center")
    ws2.row_dimensions[1].height = 30

    counts = {"Critical": 0, "Major": 0, "Minor": 0}
    for f in findings:
        counts[f.get("impact", "Minor")] = counts.get(f.get("impact", "Minor"), 0) + 1

    summary_rows = [
        ("Total Issues Found", len(findings)),
        ("Critical", counts["Critical"]),
        ("Major", counts["Major"]),
        ("Minor", counts["Minor"]),
        ("", ""),
        ("Verdict", "❌ Regressions Found" if counts["Critical"] > 0 or counts["Major"] > 0 else "✅ Safe to Deploy"),
    ]

    for i, (label, value) in enumerate(summary_rows, 2):
        ws2[f"A{i}"] = label
        ws2[f"B{i}"] = value
        ws2[f"A{i}"].font = Font(bold=True)
        ws2[f"A{i}"].alignment = Alignment(vertical="center")
        ws2[f"B{i}"].alignment = Alignment(horizontal="center", vertical="center")

        if label == "Critical":
            ws2[f"B{i}"].fill = PatternFill("solid", fgColor=COLORS["Critical"])
        elif label == "Major":
            ws2[f"B{i}"].fill = PatternFill("solid", fgColor=COLORS["Major"])
        elif label == "Minor":
            ws2[f"B{i}"].fill = PatternFill("solid", fgColor=COLORS["Minor"])
        elif label == "Verdict":
            ws2[f"A{i}"].font = Font(bold=True, size=12)
            ws2[f"B{i}"].font = Font(bold=True, size=12)
            verdict_color = "FFCCCC" if counts["Critical"] > 0 or counts["Major"] > 0 else "CCFFCC"
            ws2[f"B{i}"].fill = PatternFill("solid", fgColor=verdict_color)

        ws2.row_dimensions[i].height = 25

    # ── Sheet 3: Pages Breakdown ──────────────────────────────────────────────
    ws3 = wb.create_sheet("By Page")
    ws3.column_dimensions["A"].width = 20
    ws3.column_dimensions["B"].width = 12
    ws3.column_dimensions["C"].width = 12
    ws3.column_dimensions["D"].width = 12
    ws3.column_dimensions["E"].width = 12

    page_cols = [("Page", 20), ("Critical", 12), ("Major", 12), ("Minor", 12), ("Total", 12)]
    apply_header(ws3, 1, page_cols)

    pages = {}
    for f in findings:
        page = f.get("page", "Unknown")
        if page not in pages:
            pages[page] = {"Critical": 0, "Major": 0, "Minor": 0}
        pages[page][f.get("impact", "Minor")] += 1

    for row_idx, (page, impact_counts) in enumerate(pages.items(), 2):
        total = sum(impact_counts.values())
        ws3.cell(row=row_idx, column=1, value=page)
        ws3.cell(row=row_idx, column=2, value=impact_counts["Critical"])
        ws3.cell(row=row_idx, column=3, value=impact_counts["Major"])
        ws3.cell(row=row_idx, column=4, value=impact_counts["Minor"])
        ws3.cell(row=row_idx, column=5, value=total)

        if impact_counts["Critical"] > 0:
            for col in range(1, 6):
                ws3.cell(row=row_idx, column=col).fill = PatternFill("solid", fgColor=COLORS["Critical"])
        elif impact_counts["Major"] > 0:
            for col in range(1, 6):
                ws3.cell(row=row_idx, column=col).fill = PatternFill("solid", fgColor=COLORS["Major"])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    print(f"\n✅ Report saved to: {out_path}")
    return str(out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--comparison", required=True, help="Path to comparison_results.json")
    parser.add_argument("--out", required=True, help="Output xlsx path")
    args = parser.parse_args()

    findings = json.loads(Path(args.comparison).read_text())
    generate_report(findings, Path(args.out))
