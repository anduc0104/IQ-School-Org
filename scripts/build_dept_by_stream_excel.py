# -*- coding: utf-8 -*-
"""Excel: phòng ban theo luồng (không có nhân sự)."""
from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(r"c:\Users\Admin\Desktop\IQ Diagram")
OUT = ROOT / "Phong_ban_theo_Luong_IQ.xlsx"

STREAM_COLORS = {
    "Cấp lãnh đạo": "81D4FA",
    "Luồng 1": "90CAF9",
    "Luồng 2": "A5D6A7",
    "Luồng 3": "FFCC80",
    "Luồng 4": "CE93D8",
}
STREAM_LABELS = {
    "Cấp lãnh đạo": "Cấp lãnh đạo",
    "Luồng 1": "Luồng 1 – Chuyên môn",
    "Luồng 2": "Luồng 2 – Dịch vụ & chăm sóc học sinh",
    "Luồng 3": "Luồng 3 – Tuyển sinh & phát triển",
    "Luồng 4": "Luồng 4 – Quản trị & vận hành",
}
STREAM_ORDER = ["Cấp lãnh đạo", "Luồng 1", "Luồng 2", "Luồng 3", "Luồng 4"]

COLOR_HEADER = "455A64"
COLOR_TEXT = "212121"
COLOR_WHITE = "FFFFFF"
THIN = Border(
    left=Side(style="thin", color="90A4AE"),
    right=Side(style="thin", color="90A4AE"),
    top=Side(style="thin", color="90A4AE"),
    bottom=Side(style="thin", color="90A4AE"),
)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def hex_fill(c: str) -> PatternFill:
    return PatternFill("solid", fgColor=c.lstrip("#").upper())


def load_structure():
    flat = json.loads((ROOT / "client/public/data/nodes.json").read_text(encoding="utf-8"))["flat"]
    by_id = {n["id"]: n for n in flat}

    def stream_of(node):
        cur = node
        while cur:
            if cur.get("node_type") == "stream":
                return cur["name"]
            if cur.get("level", 99) <= 2 and cur.get("node_type") == "leadership":
                return "Cấp lãnh đạo"
            cur = by_id.get(cur.get("parent_id"))
        return None

    # Leadership seats (HĐQT, HĐ trường, CEO) + streams as section headers + departments
    groups = {s: [] for s in STREAM_ORDER}

    for n in flat:
        if n["node_type"] == "leadership" and n["name"] in ("HĐQT", "Hội đồng trường", "CEO"):
            groups["Cấp lãnh đạo"].append(
                {
                    "name": n["name"],
                    "sort": n.get("level", 0) * 10 + n.get("sort_order", 0),
                    "type": "Lãnh đạo",
                }
            )
        elif n["node_type"] == "department":
            s = stream_of(n)
            if s in groups:
                groups[s].append(
                    {
                        "name": n["name"],
                        "sort": n.get("sort_order", 0),
                        "type": "Phòng ban",
                    }
                )

    for s in groups:
        groups[s].sort(key=lambda x: (x["sort"], x["name"]))
    return groups


def main():
    groups = load_structure()
    wb = Workbook()

    # --- Sheet 1: danh sách dọc ---
    ws = wb.active
    ws.title = "Phòng ban theo luồng"
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:D1")
    ws["A1"] = "CẤU TRÚC PHÒNG BAN THEO LUỒNG — IQ SCHOOL"
    ws["A1"].font = Font(name="Calibri", bold=True, size=16, color=COLOR_TEXT)
    ws["A1"].alignment = CENTER
    ws.row_dimensions[1].height = 30

    ws.merge_cells("A2:D2")
    ws["A2"] = "Chỉ liệt kê phòng ban / đơn vị thuộc từng luồng — không gồm nhân sự"
    ws["A2"].font = Font(name="Calibri", italic=True, size=10, color="546E7A")
    ws["A2"].alignment = CENTER
    ws.row_dimensions[2].height = 20

    # Legend
    for i, s in enumerate(STREAM_ORDER):
        cell = ws.cell(3, i + 1, STREAM_LABELS[s])
        cell.fill = hex_fill(STREAM_COLORS[s])
        cell.font = Font(name="Calibri", bold=True, size=9, color=COLOR_TEXT)
        cell.alignment = CENTER
        cell.border = THIN
    ws.row_dimensions[3].height = 34

    headers = ["STT", "Luồng", "Tên đơn vị / phòng ban", "Loại"]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(5, i, h)
        cell.fill = hex_fill(COLOR_HEADER)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
        cell.alignment = CENTER
        cell.border = THIN
    ws.row_dimensions[5].height = 26
    ws.freeze_panes = "A6"

    r = 6
    stt = 0
    merge_ranges = []
    for s in STREAM_ORDER:
        items = groups[s]
        if not items:
            continue
        color = STREAM_COLORS[s]
        label = STREAM_LABELS[s]
        start = r
        for idx, item in enumerate(items, 1):
            stt += 1
            ws.cell(r, 1, stt)
            ws.cell(r, 2, label)
            ws.cell(r, 3, item["name"])
            ws.cell(r, 4, item["type"])
            for c in range(1, 5):
                ws.cell(r, c).border = THIN
                ws.cell(r, c).alignment = CENTER
                ws.cell(r, c).font = Font(name="Calibri", size=11, color=COLOR_TEXT)
            ws.cell(r, 2).fill = hex_fill(color)
            ws.cell(r, 2).font = Font(name="Calibri", bold=True, size=10, color=COLOR_TEXT)
            ws.cell(r, 3).fill = hex_fill(color)
            ws.cell(r, 3).font = Font(name="Calibri", bold=True, size=11, color=COLOR_TEXT)
            ws.cell(r, 1).fill = hex_fill(COLOR_WHITE)
            ws.cell(r, 4).fill = hex_fill(COLOR_WHITE)
            ws.row_dimensions[r].height = 24
            r += 1
        if r - 1 > start:
            merge_ranges.append((start, r - 1))
        # blank separator
        r += 1

    for s, e in merge_ranges:
        ws.merge_cells(start_row=s, start_column=2, end_row=e, end_column=2)
        ws.cell(s, 2).alignment = CENTER

    widths = {1: 8, 2: 38, 3: 28, 4: 14}
    for c, w in widths.items():
        ws.column_dimensions[get_column_letter(c)].width = w

    # --- Sheet 2: dạng cột theo luồng (nhìn nhanh) ---
    ws2 = wb.create_sheet("Nhìn nhanh theo cột")
    ws2.sheet_view.showGridLines = False
    ws2.merge_cells("A1:E1")
    ws2["A1"] = "PHÒNG BAN THEO TỪNG LUỒNG (1 CỘT = 1 LUỒNG)"
    ws2["A1"].font = Font(name="Calibri", bold=True, size=15, color=COLOR_TEXT)
    ws2["A1"].alignment = CENTER
    ws2.row_dimensions[1].height = 28

    ws2.merge_cells("A2:E2")
    ws2["A2"] = "Không gồm nhân sự — chỉ tên phòng ban / đơn vị"
    ws2["A2"].font = Font(name="Calibri", italic=True, size=10, color="546E7A")
    ws2["A2"].alignment = CENTER

    for i, s in enumerate(STREAM_ORDER, 1):
        cell = ws2.cell(4, i, STREAM_LABELS[s])
        cell.fill = hex_fill(STREAM_COLORS[s])
        cell.font = Font(name="Calibri", bold=True, size=10, color=COLOR_TEXT)
        cell.alignment = CENTER
        cell.border = THIN
        ws2.column_dimensions[get_column_letter(i)].width = 28
    ws2.row_dimensions[4].height = 40

    max_len = max(len(groups[s]) for s in STREAM_ORDER)
    for row_i in range(max_len):
        r = 5 + row_i
        for col_i, s in enumerate(STREAM_ORDER, 1):
            items = groups[s]
            cell = ws2.cell(r, col_i)
            cell.border = THIN
            cell.alignment = CENTER
            if row_i < len(items):
                cell.value = items[row_i]["name"]
                cell.fill = hex_fill(STREAM_COLORS[s])
                cell.font = Font(name="Calibri", size=11, color=COLOR_TEXT)
            else:
                cell.fill = hex_fill(COLOR_WHITE)
        ws2.row_dimensions[r].height = 22

    # summary counts
    tip = 5 + max_len + 2
    ws2.cell(tip, 1, "Số đơn vị / luồng:")
    ws2.cell(tip, 1).font = Font(bold=True, size=11)
    for col_i, s in enumerate(STREAM_ORDER, 1):
        cell = ws2.cell(tip + 1, col_i, len(groups[s]))
        cell.fill = hex_fill(STREAM_COLORS[s])
        cell.font = Font(bold=True, size=14, color=COLOR_TEXT)
        cell.alignment = CENTER
        cell.border = THIN

    wb.save(OUT)
    total = sum(len(groups[s]) for s in STREAM_ORDER)
    print(f"Saved: {OUT}")
    for s in STREAM_ORDER:
        print(f"  {s}: {len(groups[s])} — {[x['name'] for x in groups[s]]}")
    print(f"Total units: {total}")


if __name__ == "__main__":
    main()
