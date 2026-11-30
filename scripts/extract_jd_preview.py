# -*- coding: utf-8 -*-
from docx import Document
from pathlib import Path
import openpyxl


def docx_text(p, max_chars=2500):
    try:
        d = Document(str(p))
        parts = []
        for para in d.paragraphs:
            t = para.text.strip()
            if t:
                parts.append(t)
        for table in d.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts)[:max_chars]
    except Exception as e:
        return f"ERR {e}"


def xlsx_text(p, max_chars=2500):
    try:
        wb = openpyxl.load_workbook(str(p), data_only=True)
        parts = []
        for ws in wb.worksheets:
            parts.append(f"## Sheet: {ws.title}")
            max_r = min(80, ws.max_row or 1)
            max_c = min(8, ws.max_column or 1)
            for r in ws.iter_rows(max_row=max_r, max_col=max_c, values_only=True):
                vals = [str(v).strip() for v in r if v is not None and str(v).strip()]
                if vals:
                    parts.append(" | ".join(vals))
        return "\n".join(parts)[:max_chars]
    except Exception as e:
        return f"ERR {e}"


files = [
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\MÔ-TẢ-CÔNG-VIỆC-GIÁO-VIÊN-TIẾNG-VIỆT-TIỂU-HỌC 2026.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\GVTA- TIỂU HỌC.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\JD_GVTA_THCS.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\GV tiếng Trung IQ.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\JD NHÂN VIÊN Y TẾ TRƯỜNG HỌC 2026.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\MÔ TẢ CÔNG VIỆC- BẢO TRÌ IQ NB 6.2026.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\bảo vệ - vệ sinh\Mô tả công việc Bảo vệ HĐ.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\JD QUẢN LÝ BẾP IQ.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\MKT Tuyển sinh -CSKH 2023.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\Tuyển Sinh - CSKH.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\JD GV\360 GP -vị trí nhân viên content - JD.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\JD GV\CÔNG VIỆC GIÁM SÁT TỔ VỆ SINH (6).docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\JD GV\JD vị trí PC IQ.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\JD KẾ TOÁN 2026 THUẾ.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\MTCV JD - HĐQT 2026.xlsx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\JD TUYỂN SINH HM 2026.xlsx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\JD VET TH 2026..xlsx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\Phòng số hóa 2026.xlsx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\Huệ HR 2026.xlsx",
    r"c:\Users\Admin\Desktop\IQ Diagram\TỔNG HỢP JD 2026\MTCV - JD - TỔ KT 2026.xlsx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\JD QUẢN LÝ MN 2025 ( kèm quản lý chuyên môn TA).xlsx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\JD GV\CHECK-LIST-CÔNG-VIỆC-CỦA-LEADER-TIẾNG-VIỆT.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\JD GV\Leader-TA-TH_Miêu-tả-công-việc.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\YTE\CÁC ĐẦU MỤC CÔNG VIỆC CỦA NV Y TẾ.docx",
    r"c:\Users\Admin\Desktop\IQ Diagram\JD các vị trí 2025\Mô tả công việc Bảo vệ 2024.docx",
]

out = Path(r"c:\Users\Admin\Desktop\IQ Diagram\scripts\_jd_extract.txt")
chunks = []
for f in files:
    p = Path(f)
    chunks.append("\n" + "=" * 80 + "\nFILE: " + p.name + "\n")
    if not p.exists():
        chunks.append("MISSING")
        continue
    if p.suffix.lower() == ".docx":
        chunks.append(docx_text(p))
    elif p.suffix.lower() in (".xlsx", ".xlsm"):
        chunks.append(xlsx_text(p))
    else:
        chunks.append("skip")
out.write_text("\n".join(chunks), encoding="utf-8")
print("wrote", out, "chars", out.stat().st_size)
