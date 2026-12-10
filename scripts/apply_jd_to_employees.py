# -*- coding: utf-8 -*-
"""Gán mô tả công việc từ JD/ vào employees.json.

Ưu tiên: JD riêng theo người > JD theo node/phòng ban.
Mỗi nhân sự có thể có node_jds[node_name] để UI hiện đúng JD theo node đang xem.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import openpyxl
from docx import Document

ROOT = Path(r"c:\Users\Admin\Desktop\IQ Diagram")
JD_DIR = ROOT / "JD"
LUONG4_DIR = ROOT / "LUỒNG 4"
TAILIEU_DIR = ROOT / "tài liệu"
EMP_PATH = ROOT / "client" / "public" / "data" / "employees.json"

# Fallback ngắn khi chưa có file JD chi tiết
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
        "• Giờ làm theo quy định nhà trường (T2–T6 + sáng T7 khi được phân)."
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
    "Quản lý CTV": (
        "• Quản lý cộng tác viên hỗ trợ tuyển sinh/sự kiện.\n"
        "• Phân công, theo dõi hiệu quả CTV và báo cáo cấp quản lý."
    ),
    "Bảo vệ": (
        "• Kiểm soát cổng, khách ra vào, xe PH; hỗ trợ HS lên–xuống xe đưa đón.\n"
        "• Trực ca ngày/đêm theo khung giờ; tuần tra an ninh, báo cáo bất thường."
    ),
    "Vệ sinh": (
        "• Vệ sinh lớp học, hành lang, WC, sân theo checklist hàng ngày.\n"
        "• Giám sát chấm công tổ VS; order hóa chất; đảm bảo 5S toàn trường."
    ),
    "Khác": (
        "• Các vị trí/công việc phát sinh ngoài các phòng ban chính.\n"
        "• Thực hiện theo điều phối của Luồng 4 / BGH."
    ),
    "Kế toán": (
        "• Học phí & công nợ: tính/theo dõi HP, đốc thúc công nợ, thu phí.\n"
        "• Chi phí–NCC–quỹ: đối chiếu thanh toán, thủ quỹ, giao dịch ngân hàng.\n"
        "• Lương–BHXH–thuế theo phân công; báo cáo BLĐ."
    ),
}

# JD riêng theo phân công 04 NV vệ sinh (Excel)
VE_SINH_PERSON_JDS: dict[str, tuple[str, str]] = {
    "Bùi Thị Xuyên": (
        "Vệ sinh — NV1 (Tầng 1 + tầng hầm sáng)",
        "• Vai trò: Phụ trách khu vực — tầng hầm, WC tầng 1, vệ sinh lớp học tầng 4; quét sân ngoài.\n"
        "• Buổi sáng: Vệ sinh 02 WC tầng 1 → xuống tầng hầm vệ sinh khu vực ăn sáng.\n"
        "• 11h15–13h30: Duy trì tầng 1 và 02 WC; xử lý phát sinh.\n"
        "• Đầu giờ chiều: Duy trì tầng 1, sảnh, hành lang, WC.\n"
        "• Cuối ngày: Thu rác tầng 1; kiểm tra sảnh / WC.\n"
        "• Ghi chú: Không xuống tầng hầm đầu ca; chỉ xuống sau khi xong 02 WC tầng 1.",
    ),
    "Nguyễn Thị Ngân": (
        "Vệ sinh — NV2 (Tầng 2)",
        "• Vai trò: Phụ trách khu vực — tầng 2 + lớp học; vệ sinh cầu thang 2 lần/ngày (sáng sớm và 15h trước đón phụ huynh).\n"
        "• Buổi sáng: Vệ sinh tầng 2: lớp học, hành lang, WC, khu vực chung.\n"
        "• 11h15–13h30: Duy trì tầng 2; xử lý phát sinh.\n"
        "• Đầu giờ chiều: Duy trì / hỗ trợ theo lịch tổ.\n"
        "• Cuối ngày: 16:00 vệ sinh thức ăn thừa, lau bàn, WC, sàn.\n"
        "• Ghi chú: Cầu thang thoát hiểm tầng 2 — duy trì quét 1 lần/tuần.",
    ),
    "Trần Thị Hồng": (
        "Vệ sinh — NV3 (Tầng 3 + tầng hầm trưa)",
        "• Vai trò: Phụ trách khu vực — sảnh tầng 1, 3, 4, 5; khu ăn Dumbo và lớp tầng 3; lau cửa kính các tầng; vệ sinh thang máy trong–ngoài; thứ 7 vệ sinh tổng / giặt thảm; giám sát công việc các tầng.\n"
        "• Buổi sáng: Sảnh và lớp tầng 3, khu vực chung và sảnh các tầng.\n"
        "• 11h15–13h30: 11:30 trực tầng hầm giờ ăn trưa; xử lý đồ ăn / nước đổ, khu rửa tay và phát sinh.\n"
        "• Đầu giờ chiều: 13:00 vệ sinh khu ăn trưa, chuẩn bị ăn xế 14:00.\n"
        "• Cuối ngày: Kiểm tra lại tất cả sảnh và thang máy.\n"
        "• Ghi chú: Đầu mối chính tầng hầm trong giờ ăn trưa.",
    ),
    "Trần Thị Hà": (
        "Vệ sinh — NV4 (Tầng 4–5)",
        "• Vai trò: Phụ trách khu vực — vệ sinh WC tầng 3, 4, 5; vệ sinh phòng thầy James hàng ngày; quét cầu thang thoát hiểm 1 lần/tuần.\n"
        "• Buổi sáng: Vệ sinh WC tầng 3, 4, 5; khu thoát hiểm (quét 1 lần/tuần).\n"
        "• 11h15–13h30: Duy trì tầng 4–5; xử lý phát sinh.\n"
        "• Đầu giờ chiều: Kiểm tra lại WC, lớp học, hành lang tầng 3, 4, 5.\n"
        "• Cuối ngày: Thu rác tầng 3–4–5; kiểm tra cuối ngày.\n"
        "• Ghi chú: Việc chung / định kỳ xoay theo lịch tổ.",
    ),
}

# Map department_names (HR) → node/role key
DEPT_NAME_TO_ROLE = {
    "bep": "Bếp",
    "y te": "Y tế",
    "tuyen sinh": "tư vấn tuyển sinh",
    "it": "IT",
    "giao vien tin hoc": "IT",
    "phap che": "Pháp chế",
    "marketing": "Marketing",
    "lao cong": "Vệ sinh",
    "bao tri": "Bảo trì",
    "bao ve": "Bảo vệ",
    "cong doan": "Công đoàn",
    "content": "Content",
    "ke toan": "Kế toán",
    "xe dua don": "Đưa đón",
}


def fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


BEP_TRUONG_KEY = fold("Mai Văn Hợp")
BEP_CHINH_KEY = fold("Nguyễn Văn Hậu")


def compact(text: str, max_len: int = 160) -> str:
    """Rút gọn câu nhưng không bỏ đầu việc — chỉ rút phần chữ thừa."""
    t = re.sub(r"\s+", " ", (text or "").strip())
    t = t.replace("；", ";").replace("–", "–")
    # bỏ cụm dư thừa phổ biến
    for pat, rep in (
        (r"theo quy định( nhà trường| được phê duyệt| được duyệt)?", ""),
        (r"theo phân công( của[^.;,]*)?", ""),
        (r"nếu có\b", ""),
        (r"\s{2,}", " "),
    ):
        t = re.sub(pat, rep, t, flags=re.I)
    t = t.strip(" ;,.")
    if len(t) <= max_len:
        return t
    # cắt tại dấu câu gần nhất, vẫn giữ ý chính của đầu việc
    cut = t[: max_len - 1]
    for sep in ("; ", ". ", ", ", " – ", " — ", " / "):
        idx = cut.rfind(sep)
        if idx >= max_len // 2:
            return cut[:idx].rstrip(" ;,.") + "."
    return cut.rstrip() + "…"


def bullet(label: str, detail: str = "", max_detail: int = 160) -> str:
    label = re.sub(r"\s+", " ", (label or "").strip())
    detail = compact(detail, max_detail) if detail else ""
    if detail:
        return f"• {label}: {detail}"
    return f"• {label}"


def clean_bullets(parts: list[str]) -> str:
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
        "căn cứ:",
        "khung đề xuất",
        "tiêu chuẩn đề xuất",
    )
    for raw in parts:
        t = re.sub(r"\s+", " ", (raw or "").strip())
        if not t:
            continue
        low = t.lower()
        if any(low.startswith(p) for p in skip_prefixes):
            continue
        if "........" in t or t.count(".") >= 20:
            continue
        if re.fullmatch(r"[\d\W_]+", t):
            continue
        if not t.startswith("•"):
            t = "• " + t
        out.append(t)
    # giữ toàn bộ đầu việc — không cắt theo số lượng / max_chars
    return "\n".join(out).strip()


def sheet_rows(ws, max_row: int = 120, max_col: int = 8) -> list[list[str]]:
    rows: list[list[str]] = []
    for r in ws.iter_rows(
        max_row=min(max_row, ws.max_row or 1),
        max_col=min(max_col, ws.max_column or 1),
        values_only=True,
    ):
        cells = [str(v).strip() for v in r if v is not None and str(v).strip()]
        if cells:
            rows.append(cells)
    return rows


def is_section_break(low: str, cells: list[str]) -> bool:
    """Chỉ dừng ở tiêu đề section (checklist/báo cáo…), không dừng vì nội dung đầu việc."""
    head = (cells[0] if cells else "").lower().strip()
    if re.match(r"^\d+\s*\|?\s*(checklist|báo cáo|tieu chuan|tiêu chuẩn)", head):
        return True
    if head.startswith("02") or head.startswith("03") or head.startswith("04"):
        if any(k in head for k in ("checklist", "báo cáo", "tiêu chuẩn", "tieu chuan")):
            return True
    if low.startswith("ii.") or low.startswith("iii."):
        return True
    if "checklist" in head and len(cells) <= 2:
        return True
    if head.startswith("báo cáo") and "tuần" in head:
        return True
    if "tiêu chuẩn hoàn thành" in low and len(cells) <= 2:
        return True
    return False


def extract_stt_group_content(rows: list[list[str]]) -> tuple[str | None, str]:
    """STT | Nhóm công việc | Nội dung — đủ mọi dòng, rút gọn chữ."""
    title = None
    bullets: list[str] = []
    for cells in rows:
        joined = " | ".join(cells)
        low = joined.lower()
        if title is None and ("jd" in low or "mô tả công việc" in low or "nhân viên" in low):
            if len(cells[0]) < 140:
                title = (
                    cells[0]
                    .replace("IQ SCHOOL | ", "")
                    .replace("MÔ TẢ CÔNG VIỆC – ", "")
                    .strip()
                )
        if low.startswith("stt") or (
            "nhóm công việc" in low and "nội dung" in low
        ):
            continue
        if bullets and is_section_break(low, cells):
            break
        # 1 | Group | Content
        if len(cells) >= 3 and re.fullmatch(r"\d+", str(cells[0])):
            bullets.append(bullet(cells[1], cells[2]))
        elif len(cells) >= 2 and re.fullmatch(r"\d+", str(cells[0])):
            bullets.append(bullet(cells[1]))
    return title, clean_bullets(bullets)


def extract_time_task_result(rows: list[list[str]]) -> tuple[str | None, str]:
    """Khung giờ | Công việc | Kết quả — đủ mọi đầu việc trước checklist."""
    title = None
    bullets: list[str] = []
    started = False
    for cells in rows:
        joined = " | ".join(cells)
        low = joined.lower()
        if "mô tả công việc" in low:
            started = True
            continue
        if not started and len(cells) == 1 and len(cells[0]) < 120:
            if any(
                k in low
                for k in (
                    "giáo viên",
                    "nhân viên",
                    "bảo trì",
                    "pháp chế",
                    "y tế",
                    "hiệu trưởng",
                    "ceo",
                )
            ):
                title = cells[0]
            continue
        if not started:
            continue
        if bullets and (
            is_section_break(low, cells)
            or low.startswith("ngày áp dụng")
            or (low.startswith("yêu cầu") and len(cells) == 1)
            or (low.startswith("kpi") and len(cells) == 1)
            or (low.startswith("nguyên tắc") and len(cells) == 1)
        ):
            break
        if "khung giờ" in low or ("thời điểm" in low and "công việc" in low):
            continue
        if len(cells) >= 2:
            detail = cells[1]
            if len(cells) >= 3 and cells[2] and cells[2].lower() not in detail.lower():
                detail = f"{cells[1]} — {cells[2]}"
            bullets.append(bullet(cells[0], detail, max_detail=180))
        elif len(cells) == 1 and cells[0] and not cells[0].lower().startswith("ca làm"):
            if any(k in low for k in ("định kỳ", "5s", "phối hợp", "nhiệm vụ")):
                bullets.append(bullet(cells[0], max_detail=200))
    return title, clean_bullets(bullets)


def extract_luong_sheet(rows: list[list[str]]) -> tuple[str | None, str]:
    """Sheet Luồng 2/3: STT | Nhóm | Mô tả | Kết quả..."""
    title = None
    bullets: list[str] = []
    in_jd = False
    for cells in rows:
        joined = " | ".join(cells)
        low = joined.lower()
        if title is None and "iq school" in low and len(cells[0]) < 120:
            title = cells[0].replace("IQ SCHOOL | ", "").strip()
        if "mô tả công việc" in low or (low.startswith("i.") and "jd" in low):
            in_jd = True
            continue
        if in_jd and bullets and (is_section_break(low, cells) or low.startswith("ii.")):
            break
        if not in_jd:
            continue
        if "nhóm nhiệm vụ" in low or low.startswith("stt"):
            continue
        if len(cells) >= 3 and re.fullmatch(r"\d+", str(cells[0])):
            detail = cells[2]
            if len(cells) >= 4 and cells[3]:
                detail = f"{cells[2]} — {cells[3]}"
            bullets.append(bullet(cells[1], detail, max_detail=170))
        elif len(cells) >= 2 and re.fullmatch(r"\d+", str(cells[0])):
            bullets.append(bullet(cells[1], "", max_detail=170))
    return title, clean_bullets(bullets)


def extract_cong_doan(rows: list[list[str]]) -> tuple[str | None, str]:
    title = "Công đoàn cơ sở"
    bullets: list[str] = []
    for cells in rows:
        joined = " | ".join(cells)
        low = joined.lower()
        if bullets and is_section_break(low, cells):
            break
        if low.startswith("stt") or ("nhóm công việc" in low and "mô tả" in low):
            continue
        if len(cells) >= 3 and re.fullmatch(r"\d+", str(cells[0])):
            bullets.append(bullet(cells[1], cells[2], max_detail=170))
    return title, clean_bullets(bullets)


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

    bullets: list[str] = []
    for cells in table_rows:
        joined = " | ".join(cells).lower()
        if "checklist" in joined or "bm01" in joined:
            break
        if len(cells) >= 3:
            bullets.append(bullet(f"{cells[0]} / {cells[1]}", cells[2], max_detail=170))
        elif len(cells) >= 2:
            bullets.append(bullet(cells[0], cells[1], max_detail=170))
    if bullets:
        return title, clean_bullets(bullets)

    body: list[str] = []
    started = False
    for p in paras:
        low = p.lower()
        if "trách nhiệm" in low or "nhóm nhiệm vụ" in low:
            started = True
        if "checklist" in low or "bm01" in low:
            break
        if started:
            body.append(p if p.startswith("•") else f"• {compact(p, 200)}")
    if not body:
        body = [f"• {compact(p, 200)}" for p in paras[2:20]]
    return title, clean_bullets(body)


def _seed_missing_person_jds_from_employees(by_person: dict) -> None:
    """Giữ JD riêng (CEO/HT) khi file .docx không còn — lấy từ employees.json hoặc git."""
    import subprocess

    keep_sources = (
        "JD_CEO_Nguyen_Ba_Hung_IQ.docx",
        "JD_Hieu_truong_Mam_non_Le_Nguyet_IQ.docx",
    )
    payloads: list[dict] = []
    if EMP_PATH.exists():
        try:
            payloads.append(json.loads(EMP_PATH.read_text(encoding="utf-8")))
        except Exception:
            pass
    try:
        raw = subprocess.check_output(
            ["git", "show", "5c90934:client/public/data/employees.json"],
            cwd=str(ROOT),
            stderr=subprocess.DEVNULL,
        )
        payloads.append(json.loads(raw.decode("utf-8")))
    except Exception:
        pass

    for data in payloads:
        for e in data.get("employees") or []:
            src = e.get("jd_source") or ""
            if src not in keep_sources:
                continue
            key = fold(e.get("name") or "")
            if not key or key in by_person:
                continue
            text = (e.get("job_description") or "").strip()
            if not text or text.count("•") < 5:
                continue
            by_person[key] = make_jd(
                e.get("job_title"),
                text,
                src,
                shared=False,
            )


def make_jd(
    title: str | None,
    text: str,
    source: str,
    shared: bool = True,
    status: str | None = None,
) -> dict:
    out = {
        "job_title": title,
        "job_description": text,
        "jd_source": source,
        "jd_shared": shared,
    }
    if status:
        out["jd_status"] = status
    return out


def load_jd_catalog() -> dict:
    by_person: dict[str, dict] = {}
    by_role: dict[str, dict] = {}

    def put_person(name: str, jd: dict):
        if jd.get("job_description"):
            by_person[fold(name)] = jd

    def put_role(role: str, jd: dict):
        if jd.get("job_description"):
            by_role[role] = jd

    # --- Teaching roles (JD/) ---
    mn = JD_DIR / "IQ_JD_Giao_vien_Mam_non và trợ giảng TA MN.xlsx"
    if mn.exists():
        wb = openpyxl.load_workbook(str(mn), data_only=True)
        for sheet, role in (("GV Mầm non", "GV Mầm non"), ("GV trợ giảng TA MN", "VET Mầm non")):
            if sheet in wb.sheetnames:
                title, text = extract_time_task_result(sheet_rows(wb[sheet]))
                put_role(role, make_jd(title or role, text, mn.name))

    th = JD_DIR / "IQ_JD_Giao_vien_Tieu_hoc ( toán -tv) và GVTA TIỂU HỌC.xlsx"
    if th.exists():
        wb = openpyxl.load_workbook(str(th), data_only=True)
        for sheet, role in (("GV Tiếng Anh", "GV Tiếng Anh"), ("GV Tiếng Việt", "GV Tiếng Việt")):
            if sheet in wb.sheetnames:
                title, text = extract_time_task_result(sheet_rows(wb[sheet]))
                put_role(role, make_jd(title or role, text, th.name))

    trung = JD_DIR / "JD_Giao_vien_Tieng_Trung_IQ.xlsx"
    if trung.exists():
        wb = openpyxl.load_workbook(str(trung), data_only=True)
        if "01 JD" in wb.sheetnames:
            rows = sheet_rows(wb["01 JD"])
            title, text = extract_stt_group_content(rows)
            if not text or text.count("\n") < 3:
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
                        bullets.append(bullet(cells[0], cells[1]))
                take = False
                for cells in rows:
                    joined = " | ".join(cells).lower()
                    if "hỗ trợ lớp và bán trú" in joined or joined.startswith("v. hỗ trợ"):
                        take = True
                        continue
                    if take and (joined.startswith("nguyên tắc") or joined.startswith("vi.")):
                        break
                    if take and len(cells) >= 2:
                        bullets.append(bullet(cells[0], cells[1]))
                text = clean_bullets(bullets)
                title = title or "Giáo viên Tiếng Trung"
            put_role("GV Tiếng Trung", make_jd(title or "Giáo viên Tiếng Trung", text, trung.name))

    fet = JD_DIR / "JD_GVNN_FET_IQ.xlsx"
    if fet.exists():
        wb = openpyxl.load_workbook(str(fet), data_only=True)
        if "GVNN - FET" in wb.sheetnames:
            rows = sheet_rows(wb["GVNN - FET"])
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
                    bullets.append(bullet(f"{cells[0]} / {cells[1]}", cells[2], max_detail=180))
                elif len(cells) >= 2:
                    bullets.append(bullet(cells[0], cells[1]))
            put_role(
                "GVNN",
                make_jd(
                    "Foreign English Teacher (FET) – Giáo viên nước ngoài",
                    clean_bullets(bullets),
                    fet.name,
                ),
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
            rows = sheet_rows(wb[sheet])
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
                    bullets.append(bullet(f"{cells[0]} / {cells[1]}", cells[2], max_detail=170))
            put_role(role, make_jd(title or role, clean_bullets(bullets), f"{nk.name} / {sheet}"))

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
            rows = sheet_rows(wb[sheet])
            title, text = extract_time_task_result(rows)
            for cells in rows[:20]:
                joined = " | ".join(cells)
                if "•" in joined and full_name.split()[-1] in joined:
                    title = joined.replace("•", "—").strip()
                    break
            put_person(
                full_name,
                make_jd(title or full_name, text, f"{hdt.name} / {sheet}", shared=False),
            )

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
            "Nguyệt": "Đinh Thị Nguyệt",
        }
        for sheet, full_name in kt_map.items():
            if sheet not in wb.sheetnames:
                continue
            rows = sheet_rows(wb[sheet])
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
                    bullets.append(bullet(cells[1], cells[2]))
            text = clean_bullets(bullets)
            if scope and title:
                title = f"{title} — {scope}"
            elif scope:
                title = scope
            put_person(
                full_name,
                make_jd(title or f"Kế toán — {sheet}", text, f"{kt.name} / {sheet}", shared=False),
            )

    ceo = JD_DIR / "JD_CEO_Nguyen_Ba_Hung_IQ.docx"
    if ceo.exists():
        title, text = extract_docx_jd(ceo)
        put_person(
            "Nguyễn Bá Hùng",
            make_jd(
                title or "Giám đốc điều hành (CEO) – Nguyễn Bá Hùng",
                text,
                ceo.name,
                shared=False,
            ),
        )

    ht_mn = JD_DIR / "JD_Hieu_truong_Mam_non_Le_Nguyet_IQ.docx"
    if ht_mn.exists():
        title, text = extract_docx_jd(ht_mn)
        jd = make_jd(
            title or "Hiệu trưởng Mầm non IQ Hà Đông – Lê Nguyệt",
            text,
            ht_mn.name,
            shared=False,
        )
        put_person("Lê Thị Hồng Nguyệt", jd)
        put_person("Lê Nguyệt", jd)

    # Khôi phục JD riêng từ bản employees đã có nếu file nguồn (.docx) không còn
    _seed_missing_person_jds_from_employees(by_person)

    # Phân công 04 NV vệ sinh (Excel) — JD riêng theo người
    for vs_name, (vs_title, vs_text) in VE_SINH_PERSON_JDS.items():
        put_person(
            vs_name,
            make_jd(vs_title, vs_text, "excel/Phân công 04 NS vệ sinh", shared=False),
        )

    # --- LUỒNG 4 ---
    mapping_l4 = [
        ("JD_Bep_truong_IQ.xlsx", "01. JD", "Bếp trưởng"),
        ("JD_Bep_chinh_IQ.xlsx", "01. JD", "Bếp chính"),
        ("JD_Phu_bep_IQ.xlsx", "01. JD", "Phụ bếp"),
        ("JD_Tap_vu_IQ.xlsx", "01. JD", "Tạp vụ"),
        ("JD_IT_Truong_hoc_IQ.xlsx", "01 JD", "IT"),
        ("JD_Marketing_IQ.xlsx", "01 JD", "Marketing"),
        ("JD_Nhan_vien_Tuyen_sinh_IQ.xlsx", "01 JD", "tư vấn tuyển sinh"),
    ]
    for fname, sheet, role in mapping_l4:
        path = LUONG4_DIR / fname
        if not path.exists():
            continue
        wb = openpyxl.load_workbook(str(path), data_only=True)
        if sheet not in wb.sheetnames:
            continue
        title, text = extract_stt_group_content(sheet_rows(wb[sheet]))
        put_role(role, make_jd(title or role, text, f"LUỒNG 4/{fname}"))

    # Bảo trì (chú Khuyên) — time/task format
    baotri = LUONG4_DIR / "IQ_JD_Bao_tri_Chu_Khuyen.xlsx"
    if baotri.exists():
        wb = openpyxl.load_workbook(str(baotri), data_only=True)
        sn = wb.sheetnames[0]
        title, text = extract_time_task_result(sheet_rows(wb[sn]))
        put_role("Bảo trì", make_jd(title or "Nhân viên Bảo trì", text, f"LUỒNG 4/{baotri.name}"))
        put_person(
            "Nguyễn Viết Khuyên",
            make_jd(title or "Nhân viên Bảo trì – Chú Khuyên", text, f"LUỒNG 4/{baotri.name}", shared=False),
        )
        put_person(
            "Nguyễn Viết Khuyên",
            make_jd(title or "Nhân viên Bảo trì – Chú Khuyên", text, f"LUỒNG 4/{baotri.name}", shared=False),
        )

    phapche = LUONG4_DIR / "Thảo bsung_IQ_JD_Phap_che.xlsx"
    if phapche.exists():
        wb = openpyxl.load_workbook(str(phapche), data_only=True)
        sn = "Pháp chế" if "Pháp chế" in wb.sheetnames else wb.sheetnames[0]
        title, text = extract_time_task_result(sheet_rows(wb[sn]))
        put_role("Pháp chế", make_jd(title or "Nhân viên Pháp chế", text, f"LUỒNG 4/{phapche.name}"))

    congdoan = LUONG4_DIR / "JD_Cong_doan_IQ_1_sheet.xlsx"
    if congdoan.exists():
        wb = openpyxl.load_workbook(str(congdoan), data_only=True)
        sn = wb.sheetnames[0]
        title, text = extract_cong_doan(sheet_rows(wb[sn]))
        put_role("Công đoàn", make_jd(title, text, f"LUỒNG 4/{congdoan.name}"))

    # --- tài liệu: Luồng 2 + 3 + Y tế ---
    l2 = TAILIEU_DIR / "IQ_JD_5_vi_tri_Luong_2.xlsx"
    if l2.exists():
        wb = openpyxl.load_workbook(str(l2), data_only=True)
        for sn in wb.sheetnames:
            title, text = extract_luong_sheet(sheet_rows(wb[sn]))
            put_role(sn, make_jd(title or sn, text, f"tài liệu/{l2.name} / {sn}"))

    l3 = TAILIEU_DIR / "IQ_JD_6_vi_tri_Luong_3.xlsx"
    if l3.exists():
        wb = openpyxl.load_workbook(str(l3), data_only=True)
        sheet_to_role = {
            "Quan hệ khách hàng": "Quan hệ khách hàng",
            "Tư vấn tuyển sinh": "tư vấn tuyển sinh",
            "Content": "Content",
            "Hội thảo": "Hội thảo",
            "Quản lý CTV": "Quản lý CTV",
            # Marketing: ưu tiên file LUỒNG 4 — bỏ qua sheet này nếu đã có
        }
        for sn, role in sheet_to_role.items():
            if sn not in wb.sheetnames:
                continue
            if role == "tư vấn tuyển sinh" and role in by_role:
                # đã có JD tuyển sinh chi tiết từ LUỒNG 4
                continue
            title, text = extract_luong_sheet(sheet_rows(wb[sn]))
            put_role(role, make_jd(title or role, text, f"tài liệu/{l3.name} / {sn}"))

    yte = TAILIEU_DIR / "IQ_JD_Y_te_truong_hoc - LUỒNG 2.xlsx"
    if yte.exists():
        wb = openpyxl.load_workbook(str(yte), data_only=True)
        sn = wb.sheetnames[0]
        title, text = extract_time_task_result(sheet_rows(wb[sn]))
        put_role("Y tế", make_jd(title or "Nhân viên Y tế trường học", text, f"tài liệu/{yte.name}"))

    # Fallback dept texts còn lại
    for role, text in JD_BY_DEPT.items():
        if role not in by_role:
            put_role(role, make_jd(role, text, f"fallback/{role}"))

    # Alias Bếp chung = phụ bếp (chỉ dùng khi biết rõ; pending thì không)
    if "Phụ bếp" in by_role and "Bếp" not in by_role:
        # không gán mặc định — bếp pending xử lý riêng
        pass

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
    if "my thuat" in blob:
        return "GV Mỹ thuật"
    if any(k in blob for k in ("the duc", "the chat", "bong")):
        return "GV Thể dục"
    if any(k in blob for k in ("am nhac", "dan", "nhay", "piano", "mua")):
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
    fold("Lê Nguyệt"): fold("Lê Thị Hồng Nguyệt"),
}

KT_PERSON_KEYS = {
    fold("Nguyễn Thị Hiền"),
    fold("Phạm Thị Luyên"),
    fold("Đặng Việt Anh"),
    fold("Nguyễn Thị Hòa"),
    fold("Nguyễn Thị Hằng"),
    fold("Đinh Thị Nguyệt"),
}

# Node name → catalog role key(s)
NODE_TO_ROLE = {
    "Tiếng anh": None,  # special
    "Tiếng việt": None,
    "Tiếng trung": "GV Tiếng Trung",
    "GVNN": "GVNN",
    "Năng Khiếu": None,
    "Toán": "Toán",
    "Kế toán": "Kế toán",
    "IT": "IT",
    "Y tế": "Y tế",
    "Pháp chế": "Pháp chế",
    "Bếp": "Bếp",  # special per-person
    "Bảo vệ": "Bảo vệ",
    "Bảo trì": "Bảo trì",
    "Vệ sinh": "Vệ sinh",
    "Content": "Content",
    "Marketing": "Marketing",
    "tư vấn tuyển sinh": "tư vấn tuyển sinh",
    "Quan hệ khách hàng": "Quan hệ khách hàng",
    "CLB": "CLB",
    "Đưa đón": "Đưa đón",
    "Trông muộn": "Trông muộn",
    "Sự kiện dã ngoại": "Sự kiện dã ngoại",
    "Dự án": "Dự án",
    "Hội thảo": "Hội thảo",
    "Công đoàn": "Công đoàn",
    "Hỗ trợ/đợi lớp": "Hỗ trợ/đợi lớp",
    "Quản lý CTV": "Quản lý CTV",
    "HĐQT": "HĐQT",
    "Hội đồng trường": "Hội đồng trường",
    "CEO": "CEO",
    "Luồng 1": "Luồng 1",
    "Luồng 2": "Luồng 2",
    "Luồng 3": "Luồng 3",
    "Luồng 4": "Luồng 4",
    "Khác": "Khác",
}


def role_jd_for_node(emp: dict, node_name: str, by_role: dict) -> dict | None:
    if node_name == "Tiếng anh":
        if is_mam_non(emp):
            return by_role.get("VET Mầm non") or by_role.get("GV Tiếng Anh")
        return by_role.get("GV Tiếng Anh")
    if node_name == "Tiếng việt":
        if is_mam_non(emp):
            return by_role.get("GV Mầm non") or by_role.get("GV Tiếng Việt")
        return by_role.get("GV Tiếng Việt")
    if node_name == "Năng Khiếu":
        return by_role.get(pick_nang_khieu_role(emp))
    if node_name == "Bếp":
        key = fold(emp.get("name") or "")
        if key == BEP_TRUONG_KEY:
            return by_role.get("Bếp trưởng")
        if key == BEP_CHINH_KEY:
            return by_role.get("Bếp chính")
        return make_jd(
            "Bếp (chờ phân vai)",
            "• Chưa phân rõ Phụ bếp / Tạp vụ — cần bổ sung thông tin trước khi gán JD chi tiết.",
            "pending/Bếp",
            shared=True,
            status="pending",
        )
    role = NODE_TO_ROLE.get(node_name)
    if role:
        return by_role.get(role)
    return by_role.get(node_name)


def resolve_person_jd(emp: dict, by_person: dict) -> dict | None:
    name = emp.get("name") or ""
    key = PERSON_ALIASES.get(fold(name), fold(name))
    nodes = [n.get("name") for n in (emp.get("nodes") or [])]

    if key in by_person:
        if key in KT_PERSON_KEYS and "Kế toán" not in nodes:
            # trùng tên: chỉ áp JD kế toán khi thuộc node Kế toán
            pass
        else:
            return by_person[key]

    if "Kế toán" in nodes:
        kt_needles = [
            (fold("Nguyễn Thị Hiền"), "hien"),
            (fold("Phạm Thị Luyên"), "luyen"),
            (fold("Đặng Việt Anh"), "viet anh"),
            (fold("Nguyễn Thị Hòa"), "hoa"),
            (fold("Nguyễn Thị Hằng"), "hang"),
            (fold("Đinh Thị Nguyệt"), "nguyet"),
        ]
        for full_key, needle in kt_needles:
            if needle in key and full_key in by_person:
                return by_person[full_key]
    return None


def person_jd_nodes(emp: dict, person_jd: dict) -> set[str]:
    """Node nào nên hiện JD riêng của người đó (các node khác dùng JD phòng ban)."""
    src = (person_jd.get("jd_source") or "").lower()
    title = (person_jd.get("job_title") or "").lower()
    name = emp.get("name") or ""
    nodes = {n.get("name") for n in (emp.get("nodes") or [])}
    out: set[str] = set()
    if "ceo" in src or fold(name) == fold("Nguyễn Bá Hùng"):
        out.update(n for n in nodes if n in {"CEO", "HĐQT", "Hội đồng trường"})
    elif "hieu_truong" in src or "hiệu trưởng" in title:
        out.update(n for n in nodes if n in {"Hội đồng trường"})
    elif "hoi_dong_truong" in src or "hội đồng" in src:
        out.add("Hội đồng trường")
    elif "kế toán" in src or "ke toan" in fold(src):
        out.add("Kế toán")
    elif "bao_tri" in src or "bảo trì" in src:
        out.add("Bảo trì")
    elif "vệ sinh" in src or "ve sinh" in fold(src) or fold(name) in {
        fold(n) for n in VE_SINH_PERSON_JDS
    }:
        out.add("Vệ sinh")
    elif nodes:
        pri = primary_node_name(emp)
        if pri:
            out.add(pri)
    return out & nodes if nodes else out


def dept_roles_from_names(emp: dict) -> list[str]:
    roles = []
    for d in emp.get("department_names") or []:
        key = fold(d)
        # exact-ish
        mapped = None
        for needle, role in DEPT_NAME_TO_ROLE.items():
            if needle in key:
                mapped = role
                break
        if mapped:
            roles.append(mapped)
        elif d in NODE_TO_ROLE or d in JD_BY_DEPT:
            roles.append(d)
    return roles


def build_node_jds(emp: dict, catalog: dict) -> dict[str, dict]:
    by_person = catalog["by_person"]
    by_role = catalog["by_role"]
    node_jds: dict[str, dict] = {}
    nodes = [n.get("name") for n in (emp.get("nodes") or []) if n.get("name")]

    person_jd = resolve_person_jd(emp, by_person)
    person_nodes = person_jd_nodes(emp, person_jd) if person_jd else set()

    if emp.get("role_code") == "EMP_FET" and "GVNN" not in nodes:
        # FET không nằm node vẫn có thể có JD GVNN ở default
        pass

    for nm in nodes:
        if person_jd and nm in person_nodes:
            node_jds[nm] = dict(person_jd)
            continue
        # Bếp special before generic
        if nm == "Bếp":
            key = fold(emp.get("name") or "")
            if key == BEP_TRUONG_KEY and by_role.get("Bếp trưởng"):
                node_jds[nm] = dict(by_role["Bếp trưởng"])
                continue
            if key == BEP_CHINH_KEY and by_role.get("Bếp chính"):
                node_jds[nm] = dict(by_role["Bếp chính"])
                continue
            node_jds[nm] = make_jd(
                "Bếp (chờ phân vai)",
                "• Chưa phân rõ Phụ bếp / Tạp vụ — cần bổ sung thông tin trước khi gán JD chi tiết.",
                "pending/Bếp",
                shared=True,
                status="pending",
            )
            continue
        hit = role_jd_for_node(emp, nm, by_role)
        if hit:
            node_jds[nm] = dict(hit)

    # FET role code
    if emp.get("role_code") == "EMP_FET" and by_role.get("GVNN"):
        if "GVNN" in nodes:
            if "GVNN" not in person_nodes:
                node_jds["GVNN"] = dict(by_role["GVNN"])
        elif not nodes:
            node_jds["_default"] = dict(by_role["GVNN"])

    return node_jds


SPECIALTY_DEFAULT_ORDER = [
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
    "CEO",
    "HĐQT",
    "Hội đồng trường",
]


def pick_default_jd(emp: dict, node_jds: dict[str, dict], catalog: dict) -> dict | None:
    """JD mặc định khi xem không theo node: ưu tiên JD riêng, rồi chuyên môn, rồi primary."""
    person = resolve_person_jd(emp, catalog["by_person"])
    if person:
        return person
    if emp.get("role_code") == "EMP_FET" and catalog["by_role"].get("GVNN"):
        return catalog["by_role"]["GVNN"]

    for nm in SPECIALTY_DEFAULT_ORDER:
        if nm in node_jds and node_jds[nm].get("jd_status") != "pending":
            return node_jds[nm]
    for nm in SPECIALTY_DEFAULT_ORDER:
        if nm in node_jds:
            return node_jds[nm]

    pri = primary_node_name(emp)
    if pri and pri in node_jds:
        return node_jds[pri]
    if node_jds:
        for k, v in node_jds.items():
            if k != "_default":
                return v
        return next(iter(node_jds.values()))

    # chưa gắn node: theo department_names
    for role in dept_roles_from_names(emp):
        if role == "Bếp":
            key = fold(emp.get("name") or "")
            if key == BEP_TRUONG_KEY:
                return catalog["by_role"].get("Bếp trưởng")
            if key == BEP_CHINH_KEY:
                return catalog["by_role"].get("Bếp chính")
            return make_jd(
                "Bếp (chờ phân vai)",
                "• Chưa phân rõ Phụ bếp / Tạp vụ — cần bổ sung thông tin trước khi gán JD chi tiết.",
                "pending/Bếp",
                shared=True,
                status="pending",
            )
        if role in catalog["by_role"]:
            return catalog["by_role"][role]
        mapped = role_jd_for_node(emp, role, catalog["by_role"])
        if mapped:
            return mapped
    return None


def main():
    catalog = load_jd_catalog()
    data = json.loads(EMP_PATH.read_text(encoding="utf-8"))
    emps = data["employees"]

    matched = 0
    pending = 0
    unmatched = 0

    for e in emps:
        for k in (
            "job_title",
            "job_description",
            "jd_source",
            "jd_shared",
            "jd_status",
            "node_jds",
        ):
            e.pop(k, None)

        node_jds = build_node_jds(e, catalog)
        # không lưu key nội bộ
        public_node_jds = {k: v for k, v in node_jds.items() if k != "_default"}
        if public_node_jds:
            e["node_jds"] = public_node_jds

        default = pick_default_jd(e, node_jds, catalog)
        if not default and "_default" in node_jds:
            default = node_jds["_default"]

        if not default:
            if e.get("nodes"):
                unmatched += 1
                e["job_title"] = primary_node_name(e)
                e["job_description"] = "Chưa có mô tả công việc tương ứng — cần bổ sung."
                e["jd_shared"] = True
            continue

        e["job_title"] = default.get("job_title")
        e["job_description"] = default.get("job_description")
        e["jd_shared"] = bool(default.get("jd_shared"))
        e["jd_source"] = default.get("jd_source")
        if default.get("jd_status"):
            e["jd_status"] = default["jd_status"]
            pending += 1
        matched += 1

    EMP_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    with_jd = sum(1 for e in emps if e.get("job_description"))
    with_nodes = sum(1 for e in emps if e.get("nodes"))
    multi = sum(1 for e in emps if len(e.get("node_jds") or {}) >= 2)
    print(f"On chart: {with_nodes}")
    print(f"With JD text: {with_jd}")
    print(f"Matched: {matched} | Pending: {pending} | Unmatched on-chart: {unmatched}")
    print(f"Multi-node JD maps: {multi}")
    print("Roles loaded:", ", ".join(sorted(catalog["by_role"])))
    for sample in (
        "Mai Văn Hợp",
        "Nguyễn Văn Hậu",
        "Nguyễn Bích Liên",
        "Trần Trường Sơn",
        "Nguyễn Thị Thu Thảo",
        "Lã Thị Yến",
        "Chu Thị Thanh",
        "Nguyễn Bá Hùng",
        "Bùi Thị Xuyên",
        "Nguyễn Thị Ngân",
        "Trần Thị Hồng",
        "Trần Thị Hà",
    ):
        for e in emps:
            if e.get("name") == sample:
                print("---", sample)
                print(" default:", e.get("jd_source"), "| status:", e.get("jd_status"))
                print(" nodes:", list((e.get("node_jds") or {}).keys()))
                for nk, nj in (e.get("node_jds") or {}).items():
                    print(f"  [{nk}] {nj.get('jd_source')} bullets={nj.get('job_description','').count('•')}")
                print((e.get("job_description") or "")[:220].replace("\n", " | "))
                break


if __name__ == "__main__":
    main()
