# -*- coding: utf-8 -*-
"""Xuất Excel tổng hợp phòng ban + nhân sự từ biểu đồ IQ + JD."""
from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(r"c:\Users\Admin\Desktop\IQ Diagram")
OUT = ROOT / "Tong_hop_Nhan_su_Phong_ban_IQ.xlsx"
OUT_FALLBACK = ROOT / "Tong_hop_Nhan_su_Phong_ban_IQ_v3.xlsx"

# Màu trung tính, dễ đọc (không quá đậm / không quá neon)
STREAM_COLORS = {
    "Cấp lãnh đạo": "81D4FA",  # Cyan nhạt
    "Luồng 1": "90CAF9",  # Xanh dương nhạt
    "Luồng 2": "A5D6A7",  # Xanh lá nhạt
    "Luồng 3": "FFCC80",  # Cam nhạt
    "Luồng 4": "CE93D8",  # Tím nhạt
    "Khác": "B0BEC5",
}
COLOR_MULTI = "F8BBD0"  # Hồng nhạt — đánh dấu tên kiêm nhiệm
COLOR_PRIMARY = "C8E6C9"  # Xanh mint — PB chính
COLOR_EMPTY = "ECEFF1"  # Xám nhạt — trống
COLOR_JD = "FFF8E1"  # Kem — mô tả CV
COLOR_WHITE = "FFFFFF"
COLOR_HEADER = "455A64"
COLOR_TEXT = "212121"
COLOR_MARK = "37474F"  # chữ ★/● trên ô ma trận

# --- JD (không ghi nguồn) ---
JD_BY_DEPT = {
    "HĐQT": (
        "• Định hướng chiến lược, giám sát hoạt động hệ thống IQ School.\n"
        "• Phê duyệt chính sách lớn: học phí, nhân sự cấp cao, đầu tư, pháp lý.\n"
        "• Chỉ đạo Ban Giám hiệu / CEO thực thi kế hoạch năm."
    ),
    "Hội đồng trường": (
        "• Quyết định các vấn đề chuyên môn – vận hành cấp trường.\n"
        "• Phối hợp CEO điều phối 4 luồng công việc.\n"
        "• Giám sát chất lượng giáo dục, an toàn học sinh và hình ảnh nhà trường."
    ),
    "CEO": (
        "• Điều hành toàn bộ hoạt động nhà trường theo chiến lược HĐQT.\n"
        "• Phân quyền/giám sát 4 luồng; quyết định nhân sự và ngân sách.\n"
        "• Đại diện nhà trường với phụ huynh, đối tác, cơ quan quản lý."
    ),
    "Luồng 1": (
        "• Phụ trách khối chuyên môn giảng dạy (TV, TA, Toán, Trung, Năng khiếu, GVNN, hỗ trợ lớp).\n"
        "• Điều phối leader các tổ, đảm bảo chất lượng dạy–học và chủ nhiệm."
    ),
    "Luồng 2": (
        "• Phụ trách dịch vụ & chăm sóc học sinh: CLB, đưa đón, trông muộn, sự kiện, dự án, y tế."
    ),
    "Luồng 3": (
        "• Phụ trách tuyển sinh & phát triển: CSKH, tư vấn tuyển sinh, Marketing, Content, Hội thảo, CTV."
    ),
    "Luồng 4": (
        "• Phụ trách quản trị & vận hành: HR/chế độ, pháp chế, kế toán, IT, bảo vệ, bảo trì, vệ sinh, bếp, công đoàn.\n"
        "• Tuyển dụng, lương thưởng, giám sát vận hành cơ sở vật chất."
    ),
    "Tiếng việt": (
        "1) Chuyên môn: soạn giáo án/PPT, chấm chữa bài, soạn đề/phiếu BT; dự giờ; sổ sách; nhập điểm CSDL.\n"
        "2) Chủ nhiệm: chăm sóc HS, tương tác PH, sổ chủ nhiệm, học bạ.\n"
        "3) Hoạt động chung: ngoại khóa, văn nghệ, FB lớp, 5S.\n"
        "4) Leader (nếu có): công văn PGD, họp chuyên môn, kiểm soát đề thi, cuộc thi Trạng Nguyên.\n"
        "Giờ làm: T2–T6 (7h15/7h30–17h15/17h30) + 2 sáng T7."
    ),
    "Tiếng anh": (
        "• Giảng dạy TA / Toán TA / Khoa học TA theo chương trình nhà trường; dùng TA trong lớp.\n"
        "• Trợ giảng / dạy thay FET; chuẩn bị Assembly, project cùng FET/VET.\n"
        "• Chủ nhiệm (nếu GVCN): nề nếp, bán trú, tương tác PH; phối hợp PCN.\n"
        "• Chấm BTVN/test, báo cáo học tập; dự giờ, coi thi, họp chuyên môn.\n"
        "Giờ làm: T2–T6 ~7h30–17h15 + 2 sáng T7."
    ),
    "Toán": (
        "• Giảng dạy Toán theo chương trình IQ; soạn giáo án, đề kiểm tra, chấm chữa.\n"
        "• Phối hợp tổ chuyên môn báo cáo điểm, dự giờ, nâng chất lượng.\n"
        "• Hỗ trợ chủ nhiệm / hoạt động ngoại khóa theo phân công.\n"
        "Giờ làm theo quy định nhà trường (T2–T6 + sáng T7 khi được phân)."
    ),
    "Tiếng trung": (
        "• Giảng dạy tiếng Trung theo chương trình làm quen (Hán ngữ bính âm).\n"
        "• Mục tiêu: học sinh đọc Pinyin và giao tiếp đơn giản.\n"
        "• Chuẩn bị giáo án, tài liệu; phối hợp CLB Tiếng Trung khi được phân công."
    ),
    "Năng Khiếu": (
        "• Giảng dạy các môn năng khiếu (Mỹ thuật, Âm nhạc, Thể chất… theo phân công).\n"
        "• Tổ chức sản phẩm học sinh, biểu diễn, hỗ trợ sự kiện/CLB liên quan.\n"
        "• Đảm bảo an toàn dụng cụ/sân bãi; phối hợp GVCN khi cần."
    ),
    "GVNN": (
        "• Giáo viên nước ngoài đứng lớp theo chương trình TA của nhà trường.\n"
        "• Phối hợp VET trợ giảng, assembly, project; tuân thủ lịch và KPI chuyên môn.\n"
        "• HR hỗ trợ giấy tờ làm việc, phân lớp, thay thế khi nghỉ/out."
    ),
    "Hỗ trợ/đợi lớp": (
        "• Hỗ trợ quản lý lớp khi GV dạy tiết / đợi lớp; chăm sóc HS khoảng giao ca.\n"
        "• Hỗ trợ bán trú, đưa đón trong khung giờ được phân.\n"
        "• Phối hợp GVCN đảm bảo an toàn và nề nếp học sinh."
    ),
    "Học sinh": (
        "• Đầu mối chăm sóc/điều phối thông tin học sinh toàn trường.\n"
        "• Phối hợp các bộ phận dịch vụ để theo dõi chuyên cần, phản hồi PH."
    ),
    "CLB": (
        "• Tổ chức và giảng dạy câu lạc bộ (Mỹ thuật, Piano–Múa, Cờ vua, Tiếng Trung…).\n"
        "• Quản lý danh sách HS CLB, điểm danh, an toàn; báo cáo kết quả buổi học.\n"
        "• Phối hợp sự kiện trưng bày / biểu diễn sản phẩm CLB."
    ),
    "Đưa đón": (
        "• Đón/trả học sinh trên xe đưa đón; điểm danh, ký nhận với bảo vệ/PH.\n"
        "• Đảm bảo an toàn lên–xuống xe; báo cáo sự cố kịp thời.\n"
        "• Phối hợp kế toán theo dõi danh sách xe / suất đưa đón."
    ),
    "Trông muộn": (
        "• Chăm sóc học sinh ngoài giờ chính khóa đến khi PH đón.\n"
        "• Điểm danh, đảm bảo an toàn, báo PH khi cần.\n"
        "• Phối hợp y tế / bảo vệ khi có tình huống phát sinh."
    ),
    "Sự kiện dã ngoại": (
        "• Lên kế hoạch, phân công, giám sát sự kiện / dã ngoại / tiệc PH.\n"
        "• Set-up, service, an toàn học sinh; phối hợp y tế–bảo vệ–bếp.\n"
        "• Thu thập hình ảnh/nội dung gửi Content–tuyển sinh khi cần."
    ),
    "Dự án": (
        "• Điều phối các dự án học tập / dự án nhà trường theo kế hoạch năm.\n"
        "• Phối hợp tổ chuyên môn và sự kiện để triển khai, báo cáo tiến độ."
    ),
    "Y tế": (
        "• Sơ cấp cứu, theo dõi sức khỏe HS; tư vấn/phối hợp PH khi ốm.\n"
        "• Hồ sơ–báo cáo y tế (PGD, Sở Y tế): ATTP, dịch bệnh, tai nạn, BH.\n"
        "• Kiểm soát vệ sinh–ATTP bếp, nguồn nước; quản lý tủ thuốc.\n"
        "• Khám SK định kỳ; hỗ trợ y tế dã ngoại/sự kiện; tiếp đoàn kiểm tra.\n"
        "Giờ: T2–T6 hành chính + 2 sáng T7/tháng."
    ),
    "Quan hệ khách hàng": (
        "• Tiếp nhận ý kiến/phản hồi PH (face, zalo, điện thoại, email).\n"
        "• Phối hợp bộ phận chuyên môn trả lời; theo dõi trải nghiệm khách hàng.\n"
        "• Hỗ trợ giữ chân học sinh và cải thiện dịch vụ."
    ),
    "tư vấn tuyển sinh": (
        "• Tư vấn chương trình, học phí, ưu đãi; chăm page/zalo/điện thoại; cập nhật CRM.\n"
        "• Dẫn tham quan, test đầu vào, xếp lớp, làm hồ sơ nhập học, thu phí.\n"
        "• Theo dõi PH 1–3 tháng đầu; chịu trách nhiệm chuyển đổi data → nhập học.\n"
        "• Phối hợp MKT tổ chức hội thảo/Open Day; CSKH sau tuyển sinh."
    ),
    "Marketing": (
        "• Lên chiến dịch truyền thông theo quý/năm; tìm kiếm KH tiềm năng.\n"
        "• Tổ chức sự kiện/hội thảo giáo dục; phối hợp Content đăng bài/video.\n"
        "• Hỗ trợ kế hoạch tuyển sinh và chỉ tiêu chuyển đổi."
    ),
    "Content": (
        "• Lên ý tưởng, viết bài, biên tập ảnh/video cho fanpage/zalo/kênh trường.\n"
        "• Phối hợp sự kiện–tuyển sinh lấy tư liệu; lịch đăng bài theo phân công.\n"
        "• Tương tác comment/inbox cơ bản; báo cáo hiệu quả nội dung."
    ),
    "Hội thảo": (
        "• Lên kế hoạch, kịch bản Open Day / hội thảo / ngày trải nghiệm.\n"
        "• Điều phối nhân sự, nội dung diễn giả, đón tiếp PH.\n"
        "• Phối hợp MKT–Content truyền thông trước/sau sự kiện."
    ),
    "Quản lý CTV": (
        "• Quản lý cộng tác viên hỗ trợ tuyển sinh/sự kiện.\n"
        "• Phân công, theo dõi hiệu quả CTV và báo cáo cấp quản lý."
    ),
    "Pháp chế": (
        "• Đảm bảo tuân thủ pháp luật (DN, LĐ, Giáo dục, Đầu tư…); tư vấn BLĐ.\n"
        "• Soạn/thẩm định hợp đồng, giấy ủy quyền, văn bản nội bộ, quy chế.\n"
        "• Thủ tục pháp lý DN/dự án; giấy phép LĐ người nước ngoài.\n"
        "• Phối hợp xử lý khiếu nại/tranh chấp; giao dịch với cơ quan nhà nước theo phân công."
    ),
    "Kế toán": (
        "• Học phí & công nợ: tính/theo dõi HP, đốc thúc công nợ, thu phí.\n"
        "• Chi phí–NCC–quỹ: đối chiếu thanh toán, thủ quỹ, giao dịch ngân hàng.\n"
        "• Lương–BHXH: bảng lương, tăng giảm BHXH, thủ tục ốm đau/thai sản.\n"
        "• Thuế: kê khai GTGT/TNDN/TNCN, hóa đơn, chứng từ MISA, báo cáo BLĐ.\n"
        "• Phát sinh: CLB, xe đưa đón, thi cử, báo cáo theo yêu cầu."
    ),
    "IT": (
        "• Số hóa / biên soạn nội dung giảng dạy; chuẩn hóa format theo guideline.\n"
        "• Quản lý kho nội dung học thuật trên hệ thống CNTT; hỗ trợ truyền thông học thuật.\n"
        "• Hỗ trợ vận hành phần mềm nhà trường, tài khoản, thiết bị CNTT theo phân công.\n"
        "• Đề xuất cải tiến quy trình số hóa, ứng dụng AI/công nghệ."
    ),
    "Bảo vệ": (
        "• Kiểm soát cổng, khách ra vào, xe PH; hỗ trợ HS lên–xuống xe đưa đón.\n"
        "• Trực ca ngày/đêm theo khung giờ; giao ca ký nhận; không bỏ chốt.\n"
        "• Vệ sinh sân khu vực phân công buổi sáng; tuần tra an ninh, báo cáo bất thường."
    ),
    "Bảo trì": (
        "• Kiểm tra/sửa điện, nước, quạt, ĐH, khóa, bàn ghế, thiết bị học tập.\n"
        "• Xử lý sự cố CSVC trong ngày; kiểm tra an toàn (điện, PCCC, lan can, sân chơi).\n"
        "• Hỗ trợ set-up lớp/sự kiện; đề xuất vật tư; phối hợp đơn vị ngoài khi bảo trì lớn.\n"
        "• Hỗ trợ 5S, trực trường theo điều phối BGH."
    ),
    "Vệ sinh": (
        "• Vệ sinh lớp học, hành lang, WC, sân theo checklist hàng ngày.\n"
        "• Giám sát chấm công tổ VS; order hóa chất; phân công khi có người nghỉ.\n"
        "• Phối hợp y tế kiểm tra vệ sinh; đảm bảo 5S toàn trường."
    ),
    "Công đoàn": (
        "• Đại diện người lao động; phối hợp chế độ, phúc lợi, hoạt động đoàn thể.\n"
        "• Tổ chức hoạt động gắn kết, hỗ trợ NS khi có phát sinh chế độ."
    ),
    "Bếp": (
        "• Quản lý nguyên liệu, chất lượng món, ATTP; xây dựng thực đơn & cost.\n"
        "• Phân công nhân sự bếp; kiểm soát quy trình chế biến trước khi phục vụ HS.\n"
        "• Quản lý tài sản/máy móc bếp; vệ sinh dụng cụ theo quy trình.\n"
        "• Phối hợp các bộ phận xử lý phản ánh liên quan bữa ăn."
    ),
    "Khác": (
        "• Các vị trí/công việc phát sinh ngoài các phòng ban chính.\n"
        "• Thực hiện theo điều phối của Luồng 4 / BGH."
    ),
}

ROLE_LABEL = {
    "MANAGER": "Quản lý",
    "TEACHER": "Giáo viên",
    "EMPLOYEE": "Nhân viên",
    "EMP_FET": "GVNN (FET)",
    None: "—",
    "": "—",
}

THIN = Border(
    left=Side(style="thin", color="90A4AE"),
    right=Side(style="thin", color="90A4AE"),
    top=Side(style="thin", color="90A4AE"),
    bottom=Side(style="thin", color="90A4AE"),
)

CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
CENTER_TOP = Alignment(horizontal="center", vertical="top", wrap_text=True)


def hex_fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color.lstrip("#").upper())


def clean_jd(text: str) -> str:
    lines = []
    for ln in (text or "").split("\n"):
        if re.match(r"^\s*Nguồn\s*:", ln, flags=re.IGNORECASE):
            continue
        lines.append(ln)
    return "\n".join(lines).strip()


def estimate_wrap_lines(text: str, col_width_chars: float) -> int:
    if not text:
        return 1
    total = 0
    for ln in text.split("\n"):
        total += max(1, math.ceil(max(1, len(ln)) / max(8, col_width_chars * 0.95)))
    return max(1, total)


def load_data():
    nodes = json.loads((ROOT / "client/public/data/nodes.json").read_text(encoding="utf-8"))
    emps = json.loads((ROOT / "client/public/data/employees.json").read_text(encoding="utf-8"))
    return nodes["flat"], nodes["tree"], emps["employees"]


def stream_of(node, by_id):
    cur = node
    while cur:
        if cur.get("node_type") == "stream":
            name = cur["name"]
            return name, STREAM_COLORS.get(name, "546E7A")
        if cur.get("level", 99) <= 2 and cur.get("node_type") == "leadership":
            return "Cấp lãnh đạo", STREAM_COLORS["Cấp lãnh đạo"]
        pid = cur.get("parent_id")
        cur = by_id.get(pid) if pid else None
    return "Khác", STREAM_COLORS["Khác"]


def build_rows(flat_nodes, employees):
    by_id = {n["id"]: n for n in flat_nodes}

    display_nodes = []
    for n in flat_nodes:
        if n["node_type"] == "department":
            display_nodes.append(n)
        elif n["node_type"] in ("leadership", "stream") and n["name"] in (
            "Hội đồng trường",
            "CEO",
            "Luồng 1",
            "Luồng 2",
            "Luồng 3",
            "Luồng 4",
            "HĐQT",
        ):
            display_nodes.append(n)

    stream_order = {
        "Cấp lãnh đạo": 0,
        "Luồng 1": 1,
        "Luồng 2": 2,
        "Luồng 3": 3,
        "Luồng 4": 4,
        "Khác": 9,
    }

    enriched = []
    for n in display_nodes:
        stream, scolor = stream_of(n, by_id)
        enriched.append((stream_order.get(stream, 5), n.get("sort_order", 0), stream, scolor, n))
    enriched.sort(key=lambda x: (x[0], 0 if x[4]["node_type"] != "department" else 1, x[1], x[4]["name"]))

    emp_by_node = defaultdict(list)
    for e in employees:
        nodes = e.get("nodes") or []
        if not nodes:
            continue
        for nd in nodes:
            emp_by_node[nd["id"]].append(e)

    name_to_stream_color = {}
    for n in flat_nodes:
        _sname, sc = stream_of(n, by_id)
        name_to_stream_color[n["name"]] = sc

    # Cột ma trận B: mọi đơn vị trên biểu đồ (theo thứ tự hiển thị)
    matrix_cols = []
    for _, _, stream, scolor, node in enriched:
        matrix_cols.append(
            {
                "id": node["id"],
                "name": node["name"],
                "stream": stream,
                "stream_color": scolor,
            }
        )

    rows = []
    for _, _, stream, scolor, node in enriched:
        members = emp_by_node.get(node["id"], [])
        seen = set()
        uniq = []
        for e in members:
            if e["id"] in seen:
                continue
            seen.add(e["id"])
            uniq.append(e)

        def is_primary(e, nid=node["id"]):
            for n in e.get("nodes") or []:
                if n.get("id") == nid and n.get("is_primary"):
                    return True
            return False

        uniq.sort(key=lambda e: (0 if is_primary(e) else 1, e.get("name") or ""))
        jd = clean_jd(
            JD_BY_DEPT.get(
                node["name"],
                "Chưa có mô tả công việc tương ứng — cần bổ sung.",
            )
        )

        if not uniq:
            rows.append(
                {
                    "stream": stream,
                    "stream_color": scolor,
                    "dept": node["name"],
                    "dept_color": scolor,
                    "stt": 0,
                    "name": "(Chưa phân công trên biểu đồ)",
                    "role": "—",
                    "is_primary": False,
                    "dept_count": 0,
                    "membership": {},
                    "jd": jd,
                    "empty": True,
                    "disabled": False,
                }
            )
            continue

        for i, e in enumerate(uniq, 1):
            membership = {}
            for n in e.get("nodes") or []:
                membership[n["id"]] = bool(n.get("is_primary"))
            rows.append(
                {
                    "stream": stream,
                    "stream_color": scolor,
                    "dept": node["name"],
                    "dept_color": scolor,
                    "stt": i,
                    "name": e.get("name") or "",
                    "role": ROLE_LABEL.get(e.get("role_code"), e.get("role_code") or "—"),
                    "is_primary": is_primary(e),
                    "dept_count": len(e.get("nodes") or []),
                    "membership": membership,
                    "jd": jd,
                    "empty": False,
                    "disabled": bool(e.get("is_disabled")),
                }
            )
    return rows, matrix_cols


def style_header(ws, row, cols, fill_color=COLOR_HEADER):
    fill = hex_fill(fill_color)
    font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    for c in range(1, cols + 1):
        cell = ws.cell(row, c)
        cell.fill = fill
        cell.font = font
        cell.alignment = CENTER
        cell.border = THIN


def write_main_sheet(wb, rows, matrix_cols):
    """Phương án B: ma trận ✓ theo cột phòng ban."""
    ws = wb.active
    ws.title = "Tổng hợp theo phòng ban"
    fixed = 7  # Luồng..Số PB
    matrix_start = fixed + 1
    n_matrix = len(matrix_cols)
    jd_col = fixed + n_matrix + 1
    ncols = jd_col

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    ws["A1"] = "SƠ ĐỒ NHÂN SỰ IQ SCHOOL — TỔNG HỢP PHÒNG BAN & MÔ TẢ CÔNG VIỆC"
    ws["A1"].font = Font(name="Calibri", bold=True, size=16, color=COLOR_TEXT)
    ws["A1"].alignment = CENTER
    ws.row_dimensions[1].height = 28

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    ws["A2"] = "CHÚ THÍCH MÀU — MA TRẬN: ● thuộc phòng ban | ★ là PB chính của người đó"
    ws["A2"].font = Font(name="Calibri", bold=True, size=11, color=COLOR_TEXT)
    ws["A2"].alignment = CENTER
    ws.row_dimensions[2].height = 20

    legends = [
        (COLOR_MULTI, "Tên người kiêm ≥2 PB"),
        (COLOR_PRIMARY, "PB chính (cột)"),
        (STREAM_COLORS["Cấp lãnh đạo"], "Cấp lãnh đạo"),
        (STREAM_COLORS["Luồng 1"], "Luồng 1 – Chuyên môn"),
        (STREAM_COLORS["Luồng 2"], "Luồng 2 – Dịch vụ HS"),
        (STREAM_COLORS["Luồng 3"], "Luồng 3 – Tuyển sinh"),
        (STREAM_COLORS["Luồng 4"], "Luồng 4 – Quản trị"),
        (COLOR_JD, "Ô mô tả công việc"),
        (COLOR_EMPTY, "Chưa phân công"),
    ]
    legend_row = 3
    for col, (color, text) in enumerate(legends, 1):
        cell = ws.cell(legend_row, col, text)
        cell.fill = hex_fill(color)
        cell.font = Font(name="Calibri", bold=True, size=9, color=COLOR_TEXT)
        cell.alignment = CENTER
        cell.border = THIN
    ws.row_dimensions[legend_row].height = 36

    ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=ncols)
    ws["A4"] = (
        "Cách đọc: mỗi cột sau «Số PB» là 1 phòng ban. Ô tô màu + ●/★ = người đó đang thuộc phòng đó. "
        "Nhìn ngang một dòng là thấy đủ các phòng ban đang làm."
    )
    ws["A4"].font = Font(name="Calibri", italic=True, size=10, color="546E7A")
    ws["A4"].alignment = CENTER
    ws.row_dimensions[4].height = 24

    headers = ["Luồng", "Phòng ban", "STT", "Họ và tên", "Vai trò", "PB chính", "Số PB"]
    header_row = 5
    for i, h in enumerate(headers, 1):
        ws.cell(header_row, i, h)
        ws.cell(header_row, i).fill = hex_fill(COLOR_HEADER)
        ws.cell(header_row, i).font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
        ws.cell(header_row, i).alignment = CENTER
        ws.cell(header_row, i).border = THIN

    for j, mc in enumerate(matrix_cols):
        c = matrix_start + j
        cell = ws.cell(header_row, c, mc["name"])
        cell.fill = hex_fill(mc["stream_color"])
        cell.font = Font(name="Calibri", bold=True, size=8, color=COLOR_TEXT)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True, textRotation=90)
        cell.border = THIN

    jd_header = ws.cell(header_row, jd_col, "Mô tả công việc")
    jd_header.fill = hex_fill(COLOR_HEADER)
    jd_header.font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    jd_header.alignment = CENTER
    jd_header.border = THIN

    ws.row_dimensions[header_row].height = 110
    ws.freeze_panes = "E6"

    widths = {1: 14, 2: 16, 3: 5, 4: 26, 5: 12, 6: 10, 7: 8}
    for j in range(n_matrix):
        widths[matrix_start + j] = 4.2
    widths[jd_col] = 48
    for c, w in widths.items():
        ws.column_dimensions[get_column_letter(c)].width = w

    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_view.showGridLines = False

    jd_col_width = widths[jd_col]
    start = 6
    stream_ranges = []
    dept_ranges = []

    r = start
    i = 0
    while i < len(rows):
        stream = rows[i]["stream"]
        stream_start = r
        while i < len(rows) and rows[i]["stream"] == stream:
            dept = rows[i]["dept"]
            dept_start = r
            jd_text = rows[i]["jd"]
            scolor = rows[i]["stream_color"]
            while i < len(rows) and rows[i]["stream"] == stream and rows[i]["dept"] == dept:
                row = rows[i]
                display_name = row["name"]
                if row.get("disabled"):
                    display_name = f"{row['name']} (trên biểu đồ)"

                ws.cell(r, 1, row["stream"])
                ws.cell(r, 2, row["dept"])
                ws.cell(r, 3, "" if row["empty"] else row["stt"])
                ws.cell(r, 4, display_name)
                ws.cell(r, 5, row["role"])
                ws.cell(r, 6, "Có" if row["is_primary"] else ("" if row["empty"] else "—"))
                ws.cell(r, 7, row["dept_count"] if not row["empty"] else "")
                ws.cell(r, jd_col, row["jd"])

                membership = row.get("membership") or {}
                for j, mc in enumerate(matrix_cols):
                    c = matrix_start + j
                    cell = ws.cell(r, c)
                    cell.border = THIN
                    cell.alignment = CENTER
                    if row["empty"]:
                        cell.fill = hex_fill(COLOR_EMPTY)
                        continue
                    if mc["id"] in membership:
                        cell.value = "★" if membership[mc["id"]] else "●"
                        cell.fill = hex_fill(mc["stream_color"])
                        cell.font = Font(name="Calibri", bold=True, size=11, color=COLOR_MARK)
                    else:
                        cell.value = ""
                        cell.fill = hex_fill(COLOR_WHITE)

                for c in range(1, fixed + 1):
                    cell = ws.cell(r, c)
                    cell.border = THIN
                    cell.alignment = CENTER
                    cell.font = Font(name="Calibri", size=10, color=COLOR_TEXT)
                ws.cell(r, jd_col).border = THIN

                for c in (1, 2):
                    ws.cell(r, c).fill = hex_fill(scolor)
                    ws.cell(r, c).font = Font(name="Calibri", bold=True, size=10, color=COLOR_TEXT)

                if row["empty"]:
                    for c in range(3, fixed + 1):
                        ws.cell(r, c).fill = hex_fill(COLOR_EMPTY)
                        ws.cell(r, c).font = Font(name="Calibri", italic=True, color="546E7A", size=10)
                else:
                    for c in (3, 5):
                        ws.cell(r, c).fill = hex_fill(COLOR_WHITE)
                    if row["dept_count"] >= 2:
                        ws.cell(r, 4).fill = hex_fill(COLOR_MULTI)
                        ws.cell(r, 4).font = Font(name="Calibri", bold=True, size=10, color="880E4F")
                        ws.cell(r, 7).fill = hex_fill(COLOR_MULTI)
                        ws.cell(r, 7).font = Font(name="Calibri", bold=True, size=10, color="880E4F")
                    else:
                        ws.cell(r, 4).fill = hex_fill(COLOR_WHITE)
                        ws.cell(r, 7).fill = hex_fill(COLOR_WHITE)
                    if row["is_primary"]:
                        ws.cell(r, 6).fill = hex_fill(COLOR_PRIMARY)
                        ws.cell(r, 6).font = Font(name="Calibri", bold=True, size=11, color="1B5E20")
                    else:
                        ws.cell(r, 6).fill = hex_fill(COLOR_WHITE)

                ws.row_dimensions[r].height = 22
                r += 1
                i += 1
            dept_ranges.append((dept_start, r - 1, jd_text))
        stream_ranges.append((stream_start, r - 1))

    for s, e in stream_ranges:
        if e > s:
            ws.merge_cells(start_row=s, start_column=1, end_row=e, end_column=1)
        ws.cell(s, 1).alignment = CENTER

    for s, e, jd in dept_ranges:
        if e > s:
            ws.merge_cells(start_row=s, start_column=2, end_row=e, end_column=2)
            ws.merge_cells(start_row=s, start_column=jd_col, end_row=e, end_column=jd_col)
        ws.cell(s, 2).alignment = CENTER
        for rr in range(s, e + 1):
            ws.cell(rr, jd_col).fill = hex_fill(COLOR_JD)
            ws.cell(rr, jd_col).alignment = CENTER
            ws.cell(rr, jd_col).font = Font(name="Calibri", size=9, color=COLOR_TEXT)

        n_rows = e - s + 1
        needed_lines = estimate_wrap_lines(jd, jd_col_width)
        needed_h = max(24 * n_rows, 15 * needed_lines + 10)
        per = max(20, math.ceil(needed_h / n_rows))
        per = min(per, 40 if n_rows == 1 else 30)
        if n_rows <= 3 and needed_lines > n_rows * 2:
            per = max(per, math.ceil((15 * needed_lines + 10) / n_rows))
        for rr in range(s, e + 1):
            ws.row_dimensions[rr].height = per

    last_data_row = r - 1
    if last_data_row >= header_row:
        ws.auto_filter.ref = f"A{header_row}:{get_column_letter(ncols)}{last_data_row}"

    return last_data_row


def write_matrix_sheet(wb, employees, matrix_cols):
    """Sheet ma trận thuần: mỗi người 1 dòng × mọi phòng ban."""
    ws = wb.create_sheet("Ma trận đa phòng ban")

    people = [e for e in employees if (e.get("nodes") or [])]
    people.sort(key=lambda e: (-len(e.get("nodes") or []), e.get("name") or ""))

    last_col = 2 + len(matrix_cols)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=min(last_col, 12))
    ws["A1"] = "MA TRẬN NHÂN SỰ × PHÒNG BAN (mỗi người 1 dòng)"
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color=COLOR_TEXT)
    ws["A1"].alignment = CENTER

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=min(last_col, 12))
    ws["A2"] = "● = thuộc phòng ban | ★ = PB chính | Tên hồng = đang kiêm ≥2 phòng ban | Màu cột = màu luồng"
    ws["A2"].font = Font(name="Calibri", italic=True, size=10, color="546E7A")
    ws["A2"].alignment = CENTER

    ws.cell(4, 1, "Họ và tên")
    ws.cell(4, 2, "Số PB")
    for c in (1, 2):
        ws.cell(4, c).fill = hex_fill(COLOR_HEADER)
        ws.cell(4, c).font = Font(bold=True, color="FFFFFF", size=11)
        ws.cell(4, c).alignment = CENTER
        ws.cell(4, c).border = THIN

    for j, mc in enumerate(matrix_cols):
        cell = ws.cell(4, 3 + j, mc["name"])
        cell.fill = hex_fill(mc["stream_color"])
        cell.font = Font(bold=True, size=8, color=COLOR_TEXT)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True, textRotation=90)
        cell.border = THIN
    ws.row_dimensions[4].height = 110
    ws.freeze_panes = "C5"

    for i, e in enumerate(people, 5):
        nodes = e.get("nodes") or []
        by = {n["id"]: n for n in nodes}
        multi = len(nodes) >= 2
        ws.cell(i, 1, e.get("name"))
        ws.cell(i, 1).alignment = CENTER
        ws.cell(i, 1).border = THIN
        ws.cell(i, 2, len(nodes))
        ws.cell(i, 2).alignment = CENTER
        ws.cell(i, 2).border = THIN
        if multi:
            ws.cell(i, 1).fill = hex_fill(COLOR_MULTI)
            ws.cell(i, 1).font = Font(bold=True, size=10, color="880E4F")
            ws.cell(i, 2).fill = hex_fill(COLOR_MULTI)
            ws.cell(i, 2).font = Font(bold=True, color="880E4F")
        else:
            ws.cell(i, 1).font = Font(size=10, color=COLOR_TEXT)
            ws.cell(i, 2).font = Font(size=10, color=COLOR_TEXT)

        for j, mc in enumerate(matrix_cols):
            cell = ws.cell(i, 3 + j)
            cell.border = THIN
            cell.alignment = CENTER
            if mc["id"] in by:
                cell.fill = hex_fill(mc["stream_color"])
                cell.value = "★" if by[mc["id"]].get("is_primary") else "●"
                cell.font = Font(bold=True, color=COLOR_MARK, size=11)
            else:
                cell.fill = hex_fill(COLOR_WHITE)

    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 8
    for j in range(len(matrix_cols)):
        ws.column_dimensions[get_column_letter(3 + j)].width = 4.2

    tip = 5 + len(people) + 2
    multi_n = sum(1 for e in people if len(e.get("nodes") or []) >= 2)
    ws.cell(tip, 1, "Tổng NS trên biểu đồ")
    ws.cell(tip, 2, len(people))
    ws.cell(tip, 2).alignment = CENTER
    ws.cell(tip + 1, 1, "Trong đó kiêm ≥2 PB")
    ws.cell(tip + 1, 2, multi_n)
    ws.cell(tip + 1, 2).fill = hex_fill(COLOR_MULTI)
    ws.cell(tip + 1, 2).font = Font(bold=True, color="880E4F")
    ws.cell(tip + 1, 2).alignment = CENTER

    ws.page_setup.orientation = "landscape"
    ws.sheet_view.showGridLines = False


def write_people_sheet(wb, employees):
    ws = wb.create_sheet("Danh sách nhân sự (1 dòng)")
    ws["A1"] = "DANH SÁCH NHÂN SỰ ĐÃ GẮN VÀO BIỂU ĐỒ (mỗi người 1 dòng)"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A1"].alignment = CENTER
    ws.merge_cells("A1:F1")

    headers = ["STT", "Họ và tên", "Vai trò", "Số PB", "Các phòng ban", "Ghi chú"]
    for i, h in enumerate(headers, 1):
        ws.cell(3, i, h)
    style_header(ws, 3, len(headers))
    ws.freeze_panes = "A4"

    assigned = [e for e in employees if (e.get("nodes") or [])]
    assigned.sort(key=lambda e: (-len(e.get("nodes") or []), e.get("name") or ""))

    for i, e in enumerate(assigned, 1):
        r = 3 + i
        nodes = e.get("nodes") or []
        ws.cell(r, 1, i)
        ws.cell(r, 2, e.get("name"))
        ws.cell(r, 3, ROLE_LABEL.get(e.get("role_code"), e.get("role_code") or "—"))
        ws.cell(r, 4, len(nodes))
        ws.cell(r, 5, " | ".join(n["name"] for n in nodes))
        note = "Kiêm nhiệm" if len(nodes) >= 2 else "1 phòng ban"
        if e.get("is_disabled"):
            note += " · vẫn trên biểu đồ"
        ws.cell(r, 6, note)
        for c in range(1, 7):
            ws.cell(r, c).border = THIN
            ws.cell(r, c).alignment = CENTER
            ws.cell(r, c).font = Font(name="Calibri", size=10)
        if len(nodes) >= 2:
            ws.cell(r, 2).fill = hex_fill(COLOR_MULTI)
            ws.cell(r, 2).font = Font(name="Calibri", bold=True, size=10, color="880E4F")
            ws.cell(r, 4).fill = hex_fill(COLOR_MULTI)
            ws.cell(r, 4).font = Font(name="Calibri", bold=True, size=10, color="880E4F")
            ws.cell(r, 6).fill = hex_fill(COLOR_MULTI)

    for i, w in enumerate([6, 26, 12, 8, 50, 22], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.auto_filter.ref = f"A3:F{3 + len(assigned)}"


def write_jd_index(wb):
    ws = wb.create_sheet("Nguồn JD")
    ws["A1"] = "ÁNH XẠ PHÒNG BAN ↔ FILE JD (tham khảo nội bộ)"
    ws["A1"].font = Font(bold=True, size=12)
    ws["A1"].alignment = CENTER
    ws.merge_cells("A1:C1")
    headers = ["Phòng ban trên biểu đồ", "File JD ưu tiên", "Ghi chú"]
    for i, h in enumerate(headers, 1):
        ws.cell(3, i, h)
    style_header(ws, 3, 3)

    mapping = [
        ("Tiếng việt", "TỔNG HỢP JD 2026/MÔ-TẢ-CÔNG-VIỆC-GIÁO-VIÊN-TIẾNG-VIỆT-TIỂU-HỌC 2026.docx", ""),
        ("Tiếng anh", "TỔNG HỢP JD 2026/JD VET TH 2026..xlsx", ""),
        ("Toán", "(chưa có file JD riêng)", ""),
        ("Tiếng trung", "JD các vị trí 2025/GV tiếng Trung IQ.docx", ""),
        ("Y tế", "TỔNG HỢP JD 2026/JD NHÂN VIÊN Y TẾ TRƯỜNG HỌC 2026.docx", ""),
        ("Bảo trì", "TỔNG HỢP JD 2026/MÔ TẢ CÔNG VIỆC- BẢO TRÌ IQ NB 6.2026.docx", ""),
        ("Bảo vệ", "TỔNG HỢP JD 2026/bảo vệ - vệ sinh/Mô tả công việc Bảo vệ HĐ.docx", ""),
        ("Vệ sinh", "JD các vị trí 2025/JD GV/CÔNG VIỆC GIÁM SÁT TỔ VỆ SINH (6).docx", ""),
        ("Bếp", "JD các vị trí 2025/JD QUẢN LÝ BẾP IQ.docx", ""),
        ("Kế toán", "TỔNG HỢP JD 2026/MTCV - JD - TỔ KT 2026.xlsx", ""),
        ("Pháp chế", "JD các vị trí 2025/JD GV/JD vị trí PC IQ.docx", ""),
        ("IT", "TỔNG HỢP JD 2026/Phòng số hóa 2026.xlsx", ""),
        ("tư vấn tuyển sinh", "TỔNG HỢP JD 2026/JD TUYỂN SINH HM 2026.xlsx", ""),
        ("Marketing", "JD các vị trí 2025/MKT Tuyển sinh -CSKH 2023.docx", ""),
        ("Luồng 4 / HR", "TỔNG HỢP JD 2026/Huệ HR 2026.xlsx", ""),
        ("HĐQT", "TỔNG HỢP JD 2026/MTCV JD - HĐQT 2026.xlsx", ""),
    ]
    for i, (dept, src, note) in enumerate(mapping, 4):
        ws.cell(i, 1, dept)
        ws.cell(i, 2, src)
        ws.cell(i, 3, note)
        for c in range(1, 4):
            ws.cell(i, c).border = THIN
            ws.cell(i, c).alignment = CENTER
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 68
    ws.column_dimensions["C"].width = 20


def write_dept_summary(wb, rows):
    ws = wb.create_sheet("Tóm tắt phòng ban")
    ws["A1"] = "TÓM TẮT SỐ LƯỢNG NHÂN SỰ THEO PHÒNG BAN"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A1"].alignment = CENTER
    ws.merge_cells("A1:D1")
    headers = ["Luồng", "Phòng ban", "Số NS trên biểu đồ", "Số NS kiêm nhiệm"]
    for i, h in enumerate(headers, 1):
        ws.cell(3, i, h)
    style_header(ws, 3, 4)

    agg = {}
    for row in rows:
        key = (row["stream"], row["dept"], row["stream_color"])
        if key not in agg:
            agg[key] = {"count": 0, "multi": 0, "empty": row["empty"]}
        if not row["empty"]:
            agg[key]["count"] += 1
            if row["dept_count"] >= 2:
                agg[key]["multi"] += 1

    r = 4
    for (stream, dept, scolor), v in agg.items():
        ws.cell(r, 1, stream)
        ws.cell(r, 1).fill = hex_fill(scolor)
        ws.cell(r, 1).font = Font(bold=True, color=COLOR_TEXT, size=10)
        ws.cell(r, 2, dept)
        ws.cell(r, 2).fill = hex_fill(scolor)
        ws.cell(r, 2).font = Font(bold=True, color=COLOR_TEXT, size=10)
        ws.cell(r, 3, 0 if v["empty"] else v["count"])
        ws.cell(r, 4, v["multi"])
        if v["multi"]:
            ws.cell(r, 4).fill = hex_fill(COLOR_MULTI)
            ws.cell(r, 4).font = Font(bold=True, color="880E4F")
        for c in range(1, 5):
            ws.cell(r, c).border = THIN
            ws.cell(r, c).alignment = CENTER
        r += 1

    for i, w in enumerate([14, 20, 18, 18], 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def main():
    flat, _tree, employees = load_data()
    rows, matrix_cols = build_rows(flat, employees)

    wb = Workbook()
    write_main_sheet(wb, rows, matrix_cols)
    write_dept_summary(wb, rows)
    write_matrix_sheet(wb, employees, matrix_cols)
    write_people_sheet(wb, employees)
    write_jd_index(wb)

    try:
        wb.save(OUT)
        saved = OUT
    except PermissionError:
        wb.save(OUT_FALLBACK)
        saved = OUT_FALLBACK
        print(f"File gốc đang mở — đã lưu bản mới: {saved}")
    assigned = sum(1 for e in employees if (e.get("nodes") or []))
    multi = sum(1 for e in employees if len(e.get("nodes") or []) >= 2)
    print(f"Saved: {saved}")
    print(f"Assigned: {assigned} | Multi: {multi} | Rows: {len(rows)}")


if __name__ == "__main__":
    main()
