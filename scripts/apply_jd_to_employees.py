# -*- coding: utf-8 -*-
"""Gán mô tả công việc từ thư mục JD vào employees.json."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from docx import Document
import openpyxl

ROOT = Path(r"c:\Users\Admin\Desktop\IQ Diagram")
JD_DIR = ROOT / "JD"
EMP_PATH = ROOT / "client" / "public" / "data" / "employees.json"

# Fallback tóm tắt theo phòng ban (khi chưa có file JD mới trong /JD)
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
    "Toán": (
        "• Giảng dạy Toán theo chương trình IQ; soạn giáo án, đề kiểm tra, chấm chữa.\n"
        "• Phối hợp tổ chuyên môn báo cáo điểm, dự giờ, nâng chất lượng.\n"
        "• Hỗ trợ chủ nhiệm / hoạt động ngoại khóa theo phân công.\n"
        "Giờ làm theo quy định nhà trường (T2–T6 + sáng T7 khi được phân)."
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
        "• Tổ chức và giảng dạy câu lạc bộ theo phân công.\n"
        "• Quản lý danh sách HS CLB, điểm danh, an toàn; báo cáo kết quả buổi học.\n"
        "• Phối hợp sự kiện trưng bày / biểu diễn sản phẩm CLB."
    ),
    "Đưa đón": (
        "• Đón/trả học sinh trên xe đưa đón; điểm danh, ký nhận với bảo vệ/PH.\n"
        "• Đảm bảo an toàn lên–xuống xe; báo cáo sự cố kịp thời."
    ),
    "Trông muộn": (
        "• Chăm sóc học sinh ngoài giờ chính khóa đến khi PH đón.\n"
        "• Điểm danh, đảm bảo an toàn, báo PH khi cần."
    ),
    "Sự kiện dã ngoại": (
        "• Lên kế hoạch, phân công, giám sát sự kiện / dã ngoại / tiệc PH.\n"
        "• Set-up, service, an toàn học sinh; phối hợp y tế–bảo vệ–bếp."
    ),
    "Dự án": (
        "• Điều phối các dự án học tập / dự án nhà trường theo kế hoạch năm.\n"
        "• Phối hợp tổ chuyên môn và sự kiện để triển khai, báo cáo tiến độ."
    ),
    "Y tế": (
        "• Sơ cấp cứu, theo dõi sức khỏe HS; tư vấn/phối hợp PH khi ốm.\n"
        "• Hồ sơ–báo cáo y tế; kiểm soát vệ sinh–ATTP; quản lý tủ thuốc.\n"
        "• Khám SK định kỳ; hỗ trợ y tế dã ngoại/sự kiện."
    ),
    "Quan hệ khách hàng": (
        "• Tiếp nhận ý kiến/phản hồi PH (face, zalo, điện thoại, email).\n"
        "• Phối hợp bộ phận chuyên môn trả lời; theo dõi trải nghiệm khách hàng."
    ),
    "tư vấn tuyển sinh": (
        "• Tư vấn chương trình, học phí, ưu đãi; chăm page/zalo/điện thoại; cập nhật CRM.\n"
        "• Dẫn tham quan, test đầu vào, xếp lớp, làm hồ sơ nhập học, thu phí.\n"
        "• Theo dõi PH 1–3 tháng đầu; chịu trách nhiệm chuyển đổi data → nhập học."
    ),
    "Marketing": (
        "• Lên chiến dịch truyền thông theo quý/năm; tìm kiếm KH tiềm năng.\n"
        "• Tổ chức sự kiện/hội thảo giáo dục; phối hợp Content đăng bài/video."
    ),
    "Content": (
        "• Lên ý tưởng, viết bài, biên tập ảnh/video cho fanpage/zalo/kênh trường.\n"
        "• Phối hợp sự kiện–tuyển sinh lấy tư liệu; lịch đăng bài theo phân công."
    ),
    "Hội thảo": (
        "• Lên kế hoạch, kịch bản Open Day / hội thảo / ngày trải nghiệm.\n"
        "• Điều phối nhân sự, nội dung diễn giả, đón tiếp PH."
    ),
    "Quản lý CTV": (
        "• Quản lý cộng tác viên hỗ trợ tuyển sinh/sự kiện.\n"
        "• Phân công, theo dõi hiệu quả CTV và báo cáo cấp quản lý."
    ),
    "Pháp chế": (
        "• Đảm bảo tuân thủ pháp luật; tư vấn BLĐ.\n"
        "• Soạn/thẩm định hợp đồng, giấy ủy quyền, văn bản nội bộ, quy chế.\n"
        "• Thủ tục pháp lý DN/dự án; giấy phép LĐ người nước ngoài."
    ),
    "Kế toán": (
        "• Học phí & công nợ: tính/theo dõi HP, đốc thúc công nợ, thu phí.\n"
        "• Chi phí–NCC–quỹ: đối chiếu thanh toán, thủ quỹ, giao dịch ngân hàng.\n"
        "• Lương–BHXH–thuế theo phân công; báo cáo BLĐ."
    ),
    "IT": (
        "• Số hóa / biên soạn nội dung giảng dạy; chuẩn hóa format theo guideline.\n"
        "• Quản lý kho nội dung học thuật; hỗ trợ phần mềm nhà trường, tài khoản, thiết bị."
    ),
    "Bảo vệ": (
        "• Kiểm soát cổng, khách ra vào, xe PH; hỗ trợ HS lên–xuống xe đưa đón.\n"
        "• Trực ca ngày/đêm theo khung giờ; tuần tra an ninh, báo cáo bất thường."
    ),
    "Bảo trì": (
        "• Kiểm tra/sửa điện, nước, quạt, ĐH, khóa, bàn ghế, thiết bị học tập.\n"
        "• Xử lý sự cố CSVC; kiểm tra an toàn; hỗ trợ set-up lớp/sự kiện."
    ),
    "Vệ sinh": (
        "• Vệ sinh lớp học, hành lang, WC, sân theo checklist hàng ngày.\n"
        "• Giám sát chấm công tổ VS; order hóa chất; đảm bảo 5S toàn trường."
    ),
    "Công đoàn": (
        "• Đại diện người lao động; phối hợp chế độ, phúc lợi, hoạt động đoàn thể.\n"
        "• Tổ chức hoạt động gắn kết, hỗ trợ NS khi có phát sinh chế độ."
    ),
    "Bếp": (
        "• Quản lý nguyên liệu, chất lượng món, ATTP; xây dựng thực đơn & cost.\n"
        "• Phân công nhân sự bếp; kiểm soát quy trình chế biến trước khi phục vụ HS."
    ),
    "Khác": (
        "• Các vị trí/công việc phát sinh ngoài các phòng ban chính.\n"
        "• Thực hiện theo điều phối của Luồng 4 / BGH."
    ),
}


def fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


def clean_lines(parts: list[str], max_chars: int = 2200) -> str:
    out: list[str] = []
    skip_prefixes = (
        "nguồn:",
        "ngày áp dụng",
        "người phê duyệt",
        "người nhận nhiệm vụ",
        "người báo cáo",
        "người lập",
        "quản lý nhận xét",
        "đề xuất hỗ trợ",
        "ht =",
        "ht:",
        "căn cứ:",
    )
    skip_exact = {
        "01 | mô tả công việc",
        "01 | mô tả công việc chi tiết",
        "02 | checklist hàng ngày",
        "03 | báo cáo tuần",
        "02 | quy trình một ngày làm việc",
        "03 | checklist hàng ngày – theo tuần",
        "04 | báo cáo tuần – gửi quản lý trực tiếp",
        "05 | việc tồn – kế hoạch tuần sau",
        "06 | căn cứ & nội dung cần xác nhận",
        "tồn đọng và kế hoạch tuần tới",
        "iq school | quản trị nhân sự | 2026–2027",
    }
    for raw in parts:
        t = re.sub(r"\s+", " ", (raw or "").strip())
        if not t:
            continue
        low = t.lower()
        if low in skip_exact:
            continue
        if any(low.startswith(p) for p in skip_prefixes):
            continue
        if low.startswith("## sheet:"):
            continue
        if "........" in t or t.count(".") >= 20:
            continue
        if re.fullmatch(r"[\d\W_]+", t):
            continue
        out.append(t)
    text = "\n".join(out)
    if len(text) > max_chars:
        cut = text[:max_chars]
        last_nl = cut.rfind("\n")
        text = (cut[:last_nl] if last_nl > max_chars // 2 else cut).rstrip() + "…"
    return text.strip()


def bullets_from_table_rows(rows: list[list[str]], max_items: int = 14) -> list[str]:
    bullets: list[str] = []
    for cells in rows:
        cells = [c.strip() for c in cells if c and str(c).strip()]
        if len(cells) < 2:
            continue
        # skip header-ish
        joined = " | ".join(cells).lower()
        if any(
            h in joined
            for h in (
                "nhóm nhiệm vụ",
                "khung giờ",
                "stt |",
                "nội dung kiểm tra",
                "trạng thái",
                "kế hoạch | thực tế",
                "chỉ tiêu",
            )
        ):
            if "nhóm nhiệm vụ" in joined or "khung giờ" in joined or joined.startswith("stt"):
                continue
        head, *rest = cells
        body = " — ".join(rest[:2])
        line = f"• {head}: {body}" if body else f"• {head}"
        if len(line) > 220:
            line = line[:217] + "…"
        bullets.append(line)
        if len(bullets) >= max_items:
            break
    return bullets


def sheet_matrix(ws) -> list[list[str]]:
    rows = []
    for r in ws.iter_rows(max_row=min(80, ws.max_row or 1), max_col=min(8, ws.max_column or 1), values_only=True):
        cells = [str(v).strip() for v in r if v is not None and str(v).strip()]
        if cells:
            rows.append(cells)
    return rows


def extract_section_01(rows: list[list[str]]) -> tuple[str | None, str]:
    """Lấy title + phần mô tả trước checklist/báo cáo."""
    title = None
    body_rows: list[list[str]] = []
    started = False
    for cells in rows:
        joined = " | ".join(cells)
        low = joined.lower()
        if "mô tả công việc" in low and not started:
            started = True
            continue
        if started and (
            "checklist" in low
            or "báo cáo tuần" in low
            or low.startswith("02 |")
            or low.startswith("03 |")
        ):
            break
        if not started:
            # title candidates before section 01
            if len(cells) == 1 and len(cells[0]) < 120 and "iq school" not in low:
                if any(
                    k in low
                    for k in (
                        "giáo viên",
                        "hiệu trưởng",
                        "ceo",
                        "giám đốc",
                        "kế toán",
                        "hr",
                        "quản lý",
                        "foreign",
                        "fet",
                    )
                ):
                    title = cells[0]
            continue
        # after start
        if len(cells) == 1:
            t = cells[0]
            lowt = t.lower()
            if "ngày áp dụng" in lowt or "người phê duyệt" in lowt:
                continue
            if not title and len(t) < 140 and not t.startswith("Ca làm việc"):
                if any(
                    k in lowt
                    for k in (
                        "giáo viên",
                        "hiệu trưởng",
                        "ceo",
                        "giám đốc",
                        "kế toán",
                        "quản lý",
                        "foreign",
                        "fet",
                        "•",
                    )
                ):
                    title = t.split("•")[0].strip() if "•" in t else t
                    # keep role line as content too if has bullet role
                    if "•" in t:
                        body_rows.append([t])
                    continue
            body_rows.append(cells)
        else:
            body_rows.append(cells)

    bullets = bullets_from_table_rows(body_rows)
    if not bullets:
        # flatten prose lines
        prose = []
        for cells in body_rows:
            line = " — ".join(cells)
            if line:
                prose.append("• " + line if not line.startswith("•") else line)
        text = clean_lines(prose)
    else:
        text = clean_lines(bullets)
    return title, text


def extract_docx_jd(path: Path) -> tuple[str | None, str]:
    d = Document(str(path))
    paras = [p.text.strip() for p in d.paragraphs if p.text.strip()]
    table_rows: list[list[str]] = []
    for table in d.tables:
        for row in table.rows:
            cells = []
            seen = set()
            for c in row.cells:
                t = c.text.strip()
                if t and t not in seen:
                    seen.add(t)
                    cells.append(t)
            if cells:
                table_rows.append(cells)

    title = None
    for p in paras[:8]:
        low = p.lower()
        if any(k in low for k in ("ceo", "giám đốc", "hiệu trưởng", "mô tả công việc")):
            if "mô tả công việc" not in low or len(p) > 30:
                title = p
                break
    # Prefer responsibility table
    bullets = bullets_from_table_rows(table_rows, max_items=16)
    if bullets:
        return title, clean_lines(bullets, max_chars=2400)

    # Fallback: paragraphs between intro and checklist
    body: list[str] = []
    started = False
    for p in paras:
        low = p.lower()
        if "trách nhiệm" in low or "nhóm nhiệm vụ" in low:
            started = True
        if "checklist" in low or "bm01" in low:
            break
        if started:
            body.append(p if p.startswith("•") else f"• {p}")
    if not body:
        body = [f"• {p}" for p in paras[2:18]]
    return title, clean_lines(body, max_chars=2400)


def load_jd_catalog() -> dict:
    """Trả về catalog JD: person map + role/dept map."""
    by_person: dict[str, dict] = {}
    by_role: dict[str, dict] = {}

    def put_person(name_key: str, title: str | None, text: str, source: str, shared: bool = False):
        if not text:
            return
        by_person[fold(name_key)] = {
            "job_title": title,
            "job_description": text,
            "jd_source": source,
            "jd_shared": shared,
        }

    def put_role(role_key: str, title: str | None, text: str, source: str):
        if not text:
            return
        by_role[role_key] = {
            "job_title": title,
            "job_description": text,
            "jd_source": source,
            "jd_shared": True,
        }

    # --- Shared role JDs ---
    mn = JD_DIR / "IQ_JD_Giao_vien_Mam_non và trợ giảng TA MN.xlsx"
    if mn.exists():
        wb = openpyxl.load_workbook(str(mn), data_only=True)
        for sheet, role in (("GV Mầm non", "GV Mầm non"), ("GV trợ giảng TA MN", "VET Mầm non")):
            if sheet in wb.sheetnames:
                title, text = extract_section_01(sheet_matrix(wb[sheet]))
                put_role(role, title or role, text, mn.name)

    th = JD_DIR / "IQ_JD_Giao_vien_Tieu_hoc ( toán -tv) và GVTA TIỂU HỌC.xlsx"
    if th.exists():
        wb = openpyxl.load_workbook(str(th), data_only=True)
        for sheet, role in (("GV Tiếng Anh", "GV Tiếng Anh"), ("GV Tiếng Việt", "GV Tiếng Việt")):
            if sheet in wb.sheetnames:
                title, text = extract_section_01(sheet_matrix(wb[sheet]))
                put_role(role, title or role, text, th.name)

    trung = JD_DIR / "JD_Giao_vien_Tieng_Trung_IQ.xlsx"
    if trung.exists():
        wb = openpyxl.load_workbook(str(trung), data_only=True)
        if "01 JD" in wb.sheetnames:
            rows = sheet_matrix(wb["01 JD"])
            title, text = extract_section_01(rows)
            if not text or len(text) < 80:
                # File không có mục "01 | MÔ TẢ…" — lấy bảng nhiệm vụ
                bullets = []
                started = False
                for cells in rows:
                    joined = " | ".join(cells)
                    low = joined.lower()
                    if "nhiệm vụ chuyên môn" in low or "nhóm công việc" in low:
                        started = True
                        continue
                    if started and ("phối hợp và trách nhiệm" in low or low.startswith("iii.")):
                        break
                    if started and len(cells) >= 2:
                        bullets.append(f"• {cells[0]}: {cells[1]}")
                # thêm hỗ trợ lớp
                for cells in rows:
                    joined = " | ".join(cells).lower()
                    if "hỗ trợ lớp" in joined or "bán trú" in joined:
                        break
                support = []
                take = False
                for cells in rows:
                    joined = " | ".join(cells).lower()
                    if "hỗ trợ lớp và bán trú" in joined or joined.startswith("v. hỗ trợ"):
                        take = True
                        continue
                    if take and (joined.startswith("nguyên tắc") or joined.startswith("vi.")):
                        break
                    if take and len(cells) >= 2:
                        support.append(f"• {cells[0]}: {cells[1]}")
                text = clean_lines(bullets + support[:6], max_chars=2400)
                title = title or "Giáo viên Tiếng Trung"
            put_role("GV Tiếng Trung", title or "Giáo viên Tiếng Trung", text, trung.name)

    fet = JD_DIR / "JD_GVNN_FET_IQ.xlsx"
    if fet.exists():
        wb = openpyxl.load_workbook(str(fet), data_only=True)
        if "GVNN - FET" in wb.sheetnames:
            rows = sheet_matrix(wb["GVNN - FET"])
            bullets = []
            started = False
            for cells in rows:
                joined = " | ".join(cells)
                low = joined.lower()
                if "job description" in low or "mô tả công việc" in low:
                    started = True
                    continue
                if started and ("daily checklist" in low or "checklist" in low or low.startswith("ii.")):
                    break
                if not started:
                    continue
                if "nhóm / area" in low or "đầu việc / task" in low:
                    continue
                if len(cells) >= 3:
                    area, task, detail = cells[0], cells[1], cells[2]
                    bullets.append(f"• {area} / {task}: {detail}")
                elif len(cells) >= 2:
                    bullets.append(f"• {cells[0]}: {cells[1]}")
            text = clean_lines(bullets, max_chars=2400)
            put_role(
                "GVNN",
                "Foreign English Teacher (FET) – Giáo viên nước ngoài",
                text,
                fet.name,
            )

    nk = JD_DIR / "JD_Nang_khieu_IQ_3.xlsx"
    if nk.exists():
        wb = openpyxl.load_workbook(str(nk), data_only=True)
        for sheet, role in (
            ("Mỹ thuật", "GV Mỹ thuật"),
            ("Thể dục", "GV Thể dục"),
            ("Âm nhạc", "GV Âm nhạc"),
        ):
            if sheet not in wb.sheetnames:
                continue
            rows = sheet_matrix(wb[sheet])
            title = None
            for cells in rows[:3]:
                joined = " | ".join(cells)
                if "JD" in joined.upper() or "GIÁO VIÊN" in joined.upper():
                    title = joined.replace("IQ SCHOOL | ", "").strip()
                    break
            bullets = []
            for cells in rows:
                joined = " | ".join(cells).lower()
                if "checklist" in joined or "báo cáo tuần" in joined:
                    break
                if len(cells) >= 3 and cells[0] not in ("Nhóm nhiệm vụ",):
                    bullets.append(f"• {cells[0]} / {cells[1]}: {cells[2]}")
            text = clean_lines(bullets, max_chars=2400)
            put_role(role, title or role, text, f"{nk.name} / {sheet}")

    # --- Person-specific: Hội đồng trường ---
    hdt = JD_DIR / "IQ_JD_Hoi_dong_truong.xlsx"
    if hdt.exists():
        wb = openpyxl.load_workbook(str(hdt), data_only=True)
        person_sheets = {
            "Huệ - HR": "Ngô Thị Huệ",
            "Hải Yến": "Nguyễn Thị Hải Yến",
            "Trang Nhung": "Đỗ Thị Trang Nhung",
            "Tuyết Mai": "Lưu Thị Tuyết Mai",
            "Thị Tươi": "Nguyễn Thị Tươi",
            "Thị Kiều": "Nguyễn Thị Kiều",
        }
        for sheet, full_name in person_sheets.items():
            if sheet not in wb.sheetnames:
                continue
            rows = sheet_matrix(wb[sheet])
            title, text = extract_section_01(rows)
            # Prefer explicit title line with name
            for cells in rows[:20]:
                joined = " | ".join(cells)
                if "•" in joined and full_name.split()[-1] in joined:
                    title = joined.replace("•", "—").strip()
                    break
            put_person(full_name, title or full_name, text, f"{hdt.name} / {sheet}")

    # --- Person-specific: Kế toán ---
    kt = JD_DIR / "JD kế toán 12.2026.xlsx"
    if kt.exists():
        wb = openpyxl.load_workbook(str(kt), data_only=True)
        kt_map = {
            "Hiền": "Nguyễn Thị Hiền",
            "Luyên": "Phạm Thị Luyên",
            "Việt Anh": "Đặng Việt Anh",
            "Hoà": "Nguyễn Thị Hòa",
            "Hằng": "Nguyễn Thị Hằng",
            "Nguyệt": "Đinh Thị Nguyệt",  # nếu có trên sơ đồ; không có thì bỏ qua khi match
        }
        for sheet, full_name in kt_map.items():
            if sheet not in wb.sheetnames:
                continue
            rows = sheet_matrix(wb[sheet])
            title = None
            scope = None
            for cells in rows[:10]:
                joined = " | ".join(cells)
                up = joined.upper()
                if "KT0" in up and "KẾ TOÁN" in up:
                    title = joined
                if joined.lower().startswith("nhân sự:"):
                    scope = joined
            bullets = []
            in_desc = False
            for cells in rows:
                joined = " | ".join(cells)
                low = joined.lower()
                if "mô tả công việc" in low:
                    in_desc = True
                    continue
                if in_desc and ("quy trình một ngày" in low or low.startswith("02")):
                    break
                if not in_desc:
                    continue
                if cells and cells[0].isdigit() and len(cells) >= 3:
                    bullets.append(f"• {cells[1]}: {cells[2]}")
            text = clean_lines(bullets, max_chars=2400)
            if scope and title:
                title = f"{title} — {scope}"
            elif scope:
                title = scope
            put_person(full_name, title or f"Kế toán — {sheet}", text, f"{kt.name} / {sheet}")

    # --- Person-specific docx ---
    ceo = JD_DIR / "JD_CEO_Nguyen_Ba_Hung_IQ.docx"
    if ceo.exists():
        title, text = extract_docx_jd(ceo)
        put_person(
            "Nguyễn Bá Hùng",
            title or "Giám đốc điều hành (CEO) – Nguyễn Bá Hùng",
            text,
            ceo.name,
        )

    ht_mn = JD_DIR / "JD_Hieu_truong_Mam_non_Le_Nguyet_IQ.docx"
    if ht_mn.exists():
        title, text = extract_docx_jd(ht_mn)
        put_person(
            "Lê Thị Hồng Nguyệt",
            title or "Hiệu trưởng Mầm non IQ Hà Đông – Lê Nguyệt",
            text,
            ht_mn.name,
        )
        # alias short name
        put_person("Lê Nguyệt", title or "Hiệu trưởng Mầm non IQ Hà Đông – Lê Nguyệt", text, ht_mn.name)

    return {"by_person": by_person, "by_role": by_role}


def is_mam_non(emp: dict) -> bool:
    classes = " ".join(
        [emp.get("main_class") or "", *(emp.get("class_names") or [])]
    ).lower()
    keys = (
        "donald",
        "dumbo",
        "panda",
        "bambi",
        "mầm",
        "mam non",
        "kindergarten",
        "pp ",
        "pp1",
        "pp2",
        "pp3",
        "pp4",
        "pp5",
    )
    # PP alone is pre-primary; Donald/Dumbo/Panda/Bambi are MN brands at IQ
    return any(k in classes for k in keys) and not re.search(r"\b[1-5]a\d", classes)


def primary_node_name(emp: dict) -> str | None:
    nodes = emp.get("nodes") or []
    if not nodes:
        return None
    for n in nodes:
        if n.get("is_primary"):
            return n.get("name")
    return nodes[0].get("name")


def pick_nang_khieu_role(emp: dict) -> str:
    blob = fold(
        " ".join(
            [
                emp.get("name") or "",
                emp.get("main_class") or "",
                *(emp.get("class_names") or []),
            ]
        )
    )
    if "my thuat" in blob or "mỹ thuật" in (emp.get("name") or "").lower():
        return "GV Mỹ thuật"
    if any(k in blob for k in ("the duc", "the chat", "bong", "the dục")):
        return "GV Thể dục"
    if any(k in blob for k in ("am nhac", "dan", "nhay", "piano", "mua", "âm nhạc")):
        return "GV Âm nhạc"
    name = emp.get("name") or ""
    if "Mỹ thuật" in name:
        return "GV Mỹ thuật"
    if "Cường Quốc" in name:
        return "GV Thể dục"
    if "Thanh Hải" in name:
        return "GV Âm nhạc"
    return "GV Mỹ thuật"


PERSON_ALIASES = {
    # short JD name → full employee name(s)
    fold("Lê Nguyệt"): fold("Lê Thị Hồng Nguyệt"),
}


# JD kế toán chỉ áp cho đúng người trong node Kế toán
KT_PERSON_KEYS = {
    fold("Nguyễn Thị Hiền"),
    fold("Phạm Thị Luyên"),
    fold("Đặng Việt Anh"),
    fold("Nguyễn Thị Hòa"),
    fold("Nguyễn Thị Hằng"),
    fold("Đinh Thị Nguyệt"),
}


def resolve_person(emp: dict, by_person: dict) -> dict | None:
    """Chỉ match theo họ tên đầy đủ (tránh nhầm Hằng/Huệ/Hòa)."""
    name = emp.get("name") or ""
    key = fold(name)
    key = PERSON_ALIASES.get(key, key)
    nodes = [n.get("name") for n in (emp.get("nodes") or [])]

    if key in by_person:
        # Trùng tên Hằng (GV vs Kế toán): JD kế toán chỉ khi thuộc node Kế toán
        if key in KT_PERSON_KEYS and "Kế toán" not in nodes:
            pass
        else:
            return by_person[key]

    # Kế toán: map theo họ tên gần đúng + bắt buộc thuộc node Kế toán
    if "Kế toán" in nodes:
        kt_needles = [
            (fold("Nguyễn Thị Hiền"), "hien"),
            (fold("Phạm Thị Luyên"), "luyen"),
            (fold("Đặng Việt Anh"), "viet anh"),
            (fold("Nguyễn Thị Hòa"), "hoa"),
            (fold("Nguyễn Thị Hằng"), "hang"),
        ]
        for full_key, needle in kt_needles:
            if needle in key and full_key in by_person:
                return by_person[full_key]
    return None


def resolve_jd(emp: dict, catalog: dict) -> dict | None:
    by_person = catalog["by_person"]
    by_role = catalog["by_role"]

    person_hit = resolve_person(emp, by_person)
    if person_hit:
        return person_hit

    # Role / department shared JD — ưu tiên primary, rồi node chuyên môn
    primary = primary_node_name(emp)
    role_code = emp.get("role_code")
    node_names = [n.get("name") for n in (emp.get("nodes") or [])]

    def from_dept(nm: str | None) -> dict | None:
        if not nm:
            return None
        if nm == "Tiếng anh":
            if is_mam_non(emp):
                return by_role.get("VET Mầm non") or by_role.get("GV Tiếng Anh")
            return by_role.get("GV Tiếng Anh")
        if nm == "Tiếng việt":
            if is_mam_non(emp):
                return by_role.get("GV Mầm non") or by_role.get("GV Tiếng Việt")
            return by_role.get("GV Tiếng Việt")
        if nm == "Tiếng trung":
            return by_role.get("GV Tiếng Trung")
        if nm == "GVNN":
            return by_role.get("GVNN")
        if nm == "Năng Khiếu":
            return by_role.get(pick_nang_khieu_role(emp))
        if nm == "Toán":
            return {
                "job_title": "Giáo viên Toán",
                "job_description": JD_BY_DEPT["Toán"],
                "jd_source": "fallback/Toán",
                "jd_shared": True,
            }
        if nm in JD_BY_DEPT:
            return {
                "job_title": nm,
                "job_description": JD_BY_DEPT[nm],
                "jd_source": f"fallback/{nm}",
                "jd_shared": True,
            }
        return None

    if role_code == "EMP_FET":
        hit = by_role.get("GVNN")
        if hit:
            return hit

    # Ưu tiên các node chuyên môn trước leadership / kiêm nhiệm phụ
    specialty_order = [
        "Năng Khiếu",
        "Tiếng anh",
        "Tiếng việt",
        "Tiếng trung",
        "Toán",
        "GVNN",
        "Kế toán",
        "IT",
        "Y tế",
        "Pháp chế",
        "Bếp",
        "Bảo vệ",
        "Bảo trì",
        "Vệ sinh",
        "Content",
        "Marketing",
        "tư vấn tuyển sinh",
        "Quan hệ khách hàng",
        "CLB",
        "Đưa đón",
        "Trông muộn",
        "Sự kiện dã ngoại",
        "Dự án",
        "Hội thảo",
        "Công đoàn",
        "Hỗ trợ/đợi lớp",
    ]
    for nm in specialty_order:
        if nm in node_names:
            hit = from_dept(nm)
            if hit:
                return hit

    hit = from_dept(primary)
    if hit:
        return hit

    leadership = {"HĐQT", "Hội đồng trường", "CEO", "Luồng 1", "Luồng 2", "Luồng 3", "Luồng 4"}
    for nm in node_names:
        if nm in leadership:
            hit = from_dept(nm)
            if hit:
                return hit
    return None


def main():
    catalog = load_jd_catalog()
    data = json.loads(EMP_PATH.read_text(encoding="utf-8"))
    emps = data["employees"]

    matched_person = 0
    matched_shared = 0
    unmatched = 0

    for e in emps:
        # clear previous
        e.pop("job_title", None)
        e.pop("job_description", None)
        e.pop("jd_source", None)
        e.pop("jd_shared", None)

        if not (e.get("nodes") or []):
            continue

        jd = resolve_jd(e, catalog)
        if not jd:
            unmatched += 1
            e["job_title"] = primary_node_name(e)
            e["job_description"] = "Chưa có mô tả công việc tương ứng — cần bổ sung."
            e["jd_shared"] = True
            continue

        e["job_title"] = jd.get("job_title")
        e["job_description"] = jd.get("job_description")
        e["jd_shared"] = bool(jd.get("jd_shared"))
        # keep source for maintainers; UI can ignore
        e["jd_source"] = jd.get("jd_source")
        if jd.get("jd_shared"):
            matched_shared += 1
        else:
            matched_person += 1

    EMP_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assigned = sum(1 for e in emps if e.get("nodes"))
    with_jd = sum(1 for e in emps if e.get("job_description"))
    print(f"Assigned on chart: {assigned}")
    print(f"With JD text: {with_jd}")
    print(f"Person-specific: {matched_person}")
    print(f"Shared/role: {matched_shared}")
    print(f"Unmatched fallback empty: {unmatched}")
    # sample
    for sample in ("Nguyễn Bá Hùng", "Ngô Thị Huệ", "Nguyễn Thị Hiền", "James"):
        for e in emps:
            if e.get("name") == sample:
                print("---", sample)
                print("title:", e.get("job_title"))
                print("shared:", e.get("jd_shared"), "source:", e.get("jd_source"))
                print((e.get("job_description") or "")[:280].replace("\n", " | "))
                break


if __name__ == "__main__":
    main()
