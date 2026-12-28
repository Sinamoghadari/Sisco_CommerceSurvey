import io
import re
from typing import Any, List, Optional
import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

router = APIRouter()

_financial_reports_store: List[dict] = []

REQUIRED_FINANCIAL_COLUMNS = [
    "شماره قرارداد",
    "وضعیت قرارداد",
    "مبلغ پیش پرداخت",
    "آخرین مبلغ پرداخت شده",
    "تاریخ آخرین مبلغ پرداخت شده",
    "مبلغ پرداخت شده تجمعی تاکنون",
    "مبلغ مستهلک شده پیش پرداخت",
    "آخرین صورت وضعیت تایید شده",
    "مبلغ ناخالص تجمعی ثبت شده در آخرین صورت وضعیت تایید شده",
    "وضعیت مالی پروژه نسبت به آخرین صورت وضعیت‌ تایید شده\n←(مبلغ صورت وضعیت - مبلغ مستهلک شده پیش پرداخت - مبلغ پرداخت شده تجمعی)",
    "وضعیت",
    "درصد پیشرفت کار مطابق آخرین صورت وضعیت تایید شده",
    "توضیحات",
]

REQUIRED_NOT_NULL_STRINGS = [
    "شماره قرارداد",
    "وضعیت قرارداد",
    "مبلغ پیش پرداخت",
    "آخرین مبلغ پرداخت شده",
    "مبلغ پرداخت شده تجمعی تاکنون",
    "مبلغ مستهلک شده پیش پرداخت",
    "آخرین صورت وضعیت تایید شده",
    "مبلغ ناخالص تجمعی ثبت شده در آخرین صورت وضعیت تایید شده",
    "وضعیت مالی پروژه نسبت به آخرین صورت وضعیت‌ تایید شده\n←(مبلغ صورت وضعیت - مبلغ مستهلک شده پیش پرداخت - مبلغ پرداخت شده تجمعی)",
]

DATE_COL = "تاریخ آخرین مبلغ پرداخت شده"
FLOAT_COL = "درصد پیشرفت کار مطابق آخرین صورت وضعیت تایید شده"
DATE_RE = re.compile(r"^\d{4}/\d{2}/\d{2}$")


def _is_empty(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and pd.isna(val):
        return True
    if isinstance(val, str) and not val.strip():
        return True
    return False


<<<<<<< HEAD
=======
def _normalize_text(text: Any) -> str:
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    s = str(text)
    s = (
        s.replace("ي", "ی")
        .replace("ك", "ک")
        .replace("\u200c", " ")
        .replace("ـ", "")
    )
    s = re.sub(r"[\r\n\t]+", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _find_header_row_and_load(raw: bytes, engine: str) -> pd.DataFrame:
    excel_file = pd.ExcelFile(io.BytesIO(raw), engine=engine)
    anchor_keywords = ["شماره قرارداد", "تاریخ گزارش", "وضعیت قرارداد"]

    for sheet_name in excel_file.sheet_names:
        df_raw = excel_file.parse(sheet_name=sheet_name, header=None, nrows=10)
        if df_raw.empty:
            continue
        for idx, row in df_raw.iterrows():
            row_values = [_normalize_text(val) for val in row.values if pd.notna(val)]
            matched = sum(any(anchor in val for val in row_values) for anchor in anchor_keywords)
            if matched >= 2:
                return excel_file.parse(sheet_name=sheet_name, header=int(idx), dtype=object)

    return excel_file.parse(sheet_name=excel_file.sheet_names[0], header=0, dtype=object)


>>>>>>> cff6bcb151a52ddadc104849b300d1a18110ee4b
async def _parse_and_validate_financial_excel(file: UploadFile) -> List[dict]:
    filename = (file.filename or "").lower()
    if not (filename.endswith(".xlsx") or filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="فایل آپلودشده باید با فرمت اکسل باشد.")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="فایل اکسل خالی است.")

    engine = "openpyxl" if filename.endswith(".xlsx") else "xlrd"
    try:
<<<<<<< HEAD
        df = pd.read_excel(io.BytesIO(raw), engine=engine, dtype=object)
    except Exception:
        raise HTTPException(status_code=400, detail="فایل آپلودشده باید با فرمت اکسل باشد.")

    def _norm_ws(s: str) -> str:
        return re.sub(r"\s+", " ", s.strip())

    actual_raw = [str(c) for c in df.columns.tolist()]
    norm_to_actual = {_norm_ws(c): c for c in actual_raw}
    missing_columns = [c for c in REQUIRED_FINANCIAL_COLUMNS if _norm_ws(c) not in norm_to_actual]
    if missing_columns:
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"ستون‌های اجباری زیر در فایل اکسل یافت نشدند: {'، '.join(missing_columns)}",
                "missing_columns": missing_columns,
            },
        )
    # Rename matched normalized headers to exact REQUIRED_FINANCIAL_COLUMNS and drop extra columns
    rename_map = {norm_to_actual[_norm_ws(c)]: c for c in REQUIRED_FINANCIAL_COLUMNS}
    df = df.rename(columns=rename_map)[REQUIRED_FINANCIAL_COLUMNS]
=======
        df = _find_header_row_and_load(raw, engine)
    except Exception:
        raise HTTPException(status_code=400, detail="فایل آپلودشده باید با فرمت اکسل باشد.")

    actual_raw = [str(c) for c in df.columns.tolist()]
    norm_to_actual = {_normalize_text(c): c for c in actual_raw}

    # Fuzzy + normalized header mapping
    complex_col = REQUIRED_NOT_NULL_STRINGS[-1]
    rename_map: dict[str, str] = {}
    for expected in REQUIRED_FINANCIAL_COLUMNS:
        norm_exp = _normalize_text(expected)
        if norm_exp in norm_to_actual:
            rename_map[norm_to_actual[norm_exp]] = expected
        elif expected == complex_col:
            for norm_act, orig_act in norm_to_actual.items():
                if norm_act.startswith("وضعیت مالی پروژه نسبت به آخرین صورت وضعیت") or (
                    "مبلغ مستهلک شده پیش پرداخت" in norm_act and norm_act != "مبلغ مستهلک شده پیش پرداخت"
                ):
                    rename_map[orig_act] = expected
                    break

    matched_targets = set(rename_map.values())
    missing_mandatory = [c for c in REQUIRED_NOT_NULL_STRINGS if c not in matched_targets]
    if missing_mandatory:
        logger.warning(f"Extracted headers: {actual_raw}")
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"ستون‌های اجباری زیر در فایل اکسل یافت نشدند: {'، '.join(missing_mandatory)}",
                "missing_columns": missing_mandatory,
            },
        )

    df = df.rename(columns=rename_map)
    for opt_col in [DATE_COL, "وضعیت", FLOAT_COL, "توضیحات"]:
        if opt_col not in df.columns:
            df[opt_col] = None
    df = df[REQUIRED_FINANCIAL_COLUMNS]
>>>>>>> cff6bcb151a52ddadc104849b300d1a18110ee4b

    errors: List[dict] = []
    parsed_rows: List[dict] = []

    for idx, row in df.iterrows():
        excel_row = int(idx) + 2
        record: dict[str, Any] = {}
        row_ok = True

        for col in REQUIRED_NOT_NULL_STRINGS:
            val = row[col]
            if _is_empty(val):
                errors.append({
                    "row": excel_row,
                    "column": col,
                    "message": f"ستون «{col}» الزامی است و نمی‌تواند خالی باشد.",
                })
                row_ok = False
            else:
                record[col] = str(val).strip()

        # Nullable Shamsi date
        date_val = row[DATE_COL]
        if _is_empty(date_val):
            record[DATE_COL] = None
        else:
            date_str = str(date_val).strip()
            if not DATE_RE.fullmatch(date_str):
                errors.append({
                    "row": excel_row,
                    "column": DATE_COL,
                    "message": "فرمت تاریخ باید YYYY/MM/DD باشد.",
                    "value": date_str,
                })
                row_ok = False
            else:
                record[DATE_COL] = date_str

        # Nullable strings
        for opt_col in ["وضعیت", "توضیحات"]:
            v = row[opt_col]
            record[opt_col] = None if _is_empty(v) else str(v).strip()

        # Nullable float
        flt_val = row[FLOAT_COL]
        if _is_empty(flt_val):
            record[FLOAT_COL] = None
        else:
            try:
                record[FLOAT_COL] = float(str(flt_val).strip())
            except ValueError:
                errors.append({
                    "row": excel_row,
                    "column": FLOAT_COL,
                    "message": "مقدار درصد پیشرفت باید عدد اعشاری معتبر باشد.",
                    "value": str(flt_val),
                })
                row_ok = False

        if row_ok:
            parsed_rows.append(record)

    if errors:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "فایل گزارش مالی دارای خطای اعتبارسنجی است.",
                "errors": errors,
            },
        )

    return parsed_rows


@router.get("", summary="دریافت فهرست گزارش‌های مالی")
async def list_financial_reports():
    return _financial_reports_store


@router.get("/import-template", summary="دانلود نمونه فرم اکسل گزارش مالی")
async def download_financial_template():
    df = pd.DataFrame(columns=REQUIRED_FINANCIAL_COLUMNS)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="FinancialReports")
        ws = writer.sheets["FinancialReports"]
        ws.views.sheetView[0].rightToLeft = True

        thin_side = Side(style="thin", color="CBD5E1")
        cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        header_font = Font(name="Tahoma", size=10, bold=True, color="0F172A")
        header_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
        header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for col_idx, col_name in enumerate(REQUIRED_FINANCIAL_COLUMNS, start=1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_align
            cell.border = cell_border
            col_letter = get_column_letter(col_idx)
            max_line = max((len(line) for line in str(col_name).split("\n")), default=10)
            ws.column_dimensions[col_letter].width = max(max_line * 1.6, 20)

        ws.row_dimensions[1].height = 42

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="financial_reports_template.xlsx"'},
    )


@router.post("/preview-excel", summary="پیش‌نمایش و اعتبارسنجی فایل اکسل گزارش مالی")
async def preview_financial_excel(file: UploadFile = File(...)):
    rows = await _parse_and_validate_financial_excel(file)
    total = len(rows)
    if total <= 6:
        head_rows = rows
        tail_rows = []
        omitted = 0
    else:
        head_rows = rows[:3]
        tail_rows = rows[-3:]
        omitted = total - 6

    return {
        "ok": True,
        "total_rows": total,
        "columns": REQUIRED_FINANCIAL_COLUMNS,
        "head_rows": head_rows,
        "tail_rows": tail_rows,
        "omitted_count": omitted,
    }


@router.post("/import-excel", summary="ثبت نهایی گزارش مالی از فایل اکسل")
async def import_financial_excel(file: UploadFile = File(...)):
    rows = await _parse_and_validate_financial_excel(file)
    _financial_reports_store.extend(rows)
    return {
        "ok": True,
        "imported_count": len(rows),
    }
