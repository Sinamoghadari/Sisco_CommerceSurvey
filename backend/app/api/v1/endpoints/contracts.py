import io
import re
from datetime import datetime, timezone
from typing import Any, List, Optional
import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from schemas.contract import ContractEntity, ExcelImportResponse

router = APIRouter()

# In-memory store for contracts (keyed by unique contractNumber)
_contracts_store: List[dict] = []

REQUIRED_COLUMNS = [
    "نام شرکت",
    "نام پروژه",
    "شماره قرارداد",
    "تاریخ شروع",
    "تاریخ پایان",
    "مدت زمان(روز)",
    "مبلغ قرارداد(ریالی)",
    "مبلغ قرارداد(دلاری)",
    "مبلغ قرارداد(یورویی)",
    "مبلغ قرارداد(یوان)",
]

AMOUNT_COLUMNS = [
    "مبلغ قرارداد(ریالی)",
    "مبلغ قرارداد(دلاری)",
    "مبلغ قرارداد(یورویی)",
    "مبلغ قرارداد(یوان)",
]

DATE_RE = re.compile(r"^\d{4}/\d{2}/\d{2}$")


def _contract_exists(contract_number: str, exclude_contract_number: Optional[str] = None) -> bool:
    normalized = contract_number.strip()
    return any(
        item.get("contractNumber") == normalized
        and (exclude_contract_number is None or item.get("contractNumber") != exclude_contract_number)
        for item in _contracts_store
    )


def _validate_addenda_uniqueness(payload: ContractEntity, exclude_contract_number: Optional[str] = None) -> None:
    seen_seq: set[int] = set()
    seen_codes: set[str] = set()

    for item in payload.addenda:
        if item.addendumNumber in seen_seq:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"شماره الحاقیه تکراری است: الحاقیه شماره {item.addendumNumber} "
                    "قبلاً در این قرارداد ثبت شده است."
                ),
            )
        seen_seq.add(item.addendumNumber)

        code = item.addendumCode.strip()
        if code:
            if code in seen_codes:
                raise HTTPException(
                    status_code=409,
                    detail=f'شماره الحاقیه تکراری است: کد "{code}" قبلاً در این قرارداد ثبت شده است.',
                )
            seen_codes.add(code)

            for existing in _contracts_store:
                existing_num = existing.get("contractNumber")
                if exclude_contract_number and existing_num == exclude_contract_number:
                    continue
                for ex_add in existing.get("addenda", []):
                    if str(ex_add.get("addendumCode", "")).strip() == code:
                        raise HTTPException(
                            status_code=409,
                            detail=(
                                f'شماره الحاقیه تکراری است: کد "{code}" '
                                f'قبلاً در قرارداد "{existing_num}" ثبت شده است.'
                            ),
                        )


def _insert_unique_contract(payload: ContractEntity) -> dict:
    if _contract_exists(payload.contractNumber):
        raise HTTPException(
            status_code=409,
            detail="این شماره قرارداد قبلا ثبت شده است",
        )
    _validate_addenda_uniqueness(payload)
    now = datetime.now(timezone.utc).isoformat()
    data = payload.model_dump()
    data["createdAt"] = data.get("createdAt") or now
    data["updatedAt"] = now
    _contracts_store.append(data)
    return data


def _is_empty_cell(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and pd.isna(val):
        return True
    if isinstance(val, str) and not val.strip():
        return True
    return False


def _parse_strict_int(val: Any) -> Optional[int]:
    if _is_empty_cell(val):
        return None
    if isinstance(val, bool):
        raise ValueError("مقدار عددی نامعتبر است.")
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        if pd.isna(val) or not val.is_integer():
            raise ValueError("مقدار باید عدد صحیح باشد.")
        return int(val)
    if isinstance(val, str):
        s = val.strip()
        if not re.fullmatch(r"-?\d+", s):
            raise ValueError("مقدار باید عدد صحیح باشد.")
        return int(s)
    raise ValueError("مقدار باید عدد صحیح باشد.")


@router.get("", summary="دریافت فهرست قراردادها")
async def list_contracts():
    return _contracts_store


@router.post("", summary="ثبت قرارداد جدید")
async def create_contract(payload: ContractEntity):
    saved = _insert_unique_contract(payload)
    return {
        "ok": True,
        "contractNumber": saved["contractNumber"],
        "data": saved,
    }


@router.put("/{contract_number}", summary="ویرایش قرارداد موجود")
async def update_contract(contract_number: str, payload: ContractEntity):
    payload_number = payload.contractNumber.strip()
    if payload_number != contract_number and _contract_exists(payload_number):
        raise HTTPException(
            status_code=409,
            detail="این شماره قرارداد قبلا ثبت شده است",
        )
    _validate_addenda_uniqueness(payload, exclude_contract_number=contract_number)
    now = datetime.now(timezone.utc).isoformat()
    for idx, existing in enumerate(_contracts_store):
        if existing.get("contractNumber") == contract_number:
            data = payload.model_dump()
            data["contractNumber"] = payload_number
            data["createdAt"] = existing.get("createdAt") or now
            data["updatedAt"] = now
            _contracts_store[idx] = data
            return {"ok": True, "contractNumber": data["contractNumber"], "data": data}
    raise HTTPException(status_code=404, detail="قرارداد مورد نظر یافت نشد.")


@router.delete("/{contract_number}", summary="حذف قرارداد")
async def delete_contract(contract_number: str):
    for idx, existing in enumerate(_contracts_store):
        if existing.get("contractNumber") == contract_number:
            _contracts_store.pop(idx)
            return {"ok": True, "deleted": True}
    raise HTTPException(status_code=404, detail="قرارداد مورد نظر یافت نشد.")


@router.post("/submit", summary="ثبت و اعتبارسنجی اولیه فرم قرارداد")
async def submit_contract(payload: ContractEntity):
    saved = _insert_unique_contract(payload)
    return {
        "status": "success",
        "message": "اطلاعات فرم قرارداد با موفقیت دریافت و اعتبارسنجی شد.",
        "data": saved,
    }


@router.get("/import-template", summary="دانلود نمونه فرم اکسل قراردادها")
async def download_import_template():
    df = pd.DataFrame(columns=REQUIRED_COLUMNS)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Contracts")
        ws = writer.sheets["Contracts"]
        ws.views.sheetView[0].rightToLeft = True

        thin_side = Side(style="thin", color="CBD5E1")
        cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        header_font = Font(name="Tahoma", size=11, bold=True, color="0F172A")
        header_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
        header_align = Alignment(horizontal="center", vertical="center")

        for col_idx, col_name in enumerate(REQUIRED_COLUMNS, start=1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_align
            cell.border = cell_border
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = max(len(str(col_name)) * 2.2, 18)

        ws.row_dimensions[1].height = 28

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="sample_contracts.xlsx"'},
    )


@router.post("/preview-excel", summary="پیش‌نمایش و اعتبارسنجی فایل اکسل قراردادها")
async def preview_contracts_excel(file: UploadFile = File(...)):
    res = await import_contracts_excel_parse_only(file)
    rows = [entity.model_dump() for entity in res]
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
        "columns": REQUIRED_COLUMNS,
        "head_rows": head_rows,
        "tail_rows": tail_rows,
        "omitted_count": omitted,
    }


async def import_contracts_excel_parse_only(file: UploadFile) -> List[ContractEntity]:
    filename = (file.filename or "").lower()
    if not (filename.endswith(".xlsx") or filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="فایل آپلودشده باید با فرمت اکسل باشد.")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="فایل اکسل خالی است.")

    engine = "openpyxl" if filename.endswith(".xlsx") else "xlrd"
    try:
        df = pd.read_excel(io.BytesIO(raw), engine=engine, dtype=object)
    except Exception:
        raise HTTPException(status_code=400, detail="فایل آپلودشده باید با فرمت اکسل باشد.")

    actual_columns = [str(col) for col in df.columns.tolist()]
    missing_columns = [col for col in REQUIRED_COLUMNS if col not in actual_columns]
    unexpected_columns = [col for col in actual_columns if col not in REQUIRED_COLUMNS]

    if missing_columns or unexpected_columns or actual_columns != REQUIRED_COLUMNS:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "ساختار ستون‌های فایل صحیح نیست. لطفاً از فرم نمونه استفاده کنید.",
                "missing_columns": missing_columns,
                "unexpected_columns": unexpected_columns,
            },
        )

    errors: List[dict] = []
    seen_numbers: dict[str, int] = {}
    parsed_entities: List[ContractEntity] = []

    for idx, row in df.iterrows():
        excel_row = int(idx) + 2

        # Required string fields
        str_values: dict[str, str] = {}
        row_has_error = False
        for col in ["نام شرکت", "نام پروژه", "شماره قرارداد", "تاریخ شروع", "تاریخ پایان"]:
            val = row[col]
            if _is_empty_cell(val):
                errors.append({
                    "row": excel_row,
                    "column": col,
                    "message": f"ستون «{col}» الزامی است و نمی‌تواند خالی باشد.",
                })
                row_has_error = True
            else:
                str_values[col] = str(val).strip()

        # Date format validation
        for date_col in ["تاریخ شروع", "تاریخ پایان"]:
            if date_col in str_values and not DATE_RE.fullmatch(str_values[date_col]):
                errors.append({
                    "row": excel_row,
                    "column": date_col,
                    "message": f"فرمت تاریخ در ستون «{date_col}» باید YYYY/MM/DD باشد.",
                    "value": str_values[date_col],
                })
                row_has_error = True

        # Duration validation
        duration_days: Optional[int] = None
        try:
            duration_days = _parse_strict_int(row["مدت زمان(روز)"])
            if duration_days is None or duration_days <= 0:
                errors.append({
                    "row": excel_row,
                    "column": "مدت زمان(روز)",
                    "message": "«مدت زمان(روز)» باید عدد صحیح بزرگ‌تر از صفر باشد.",
                    "value": None if duration_days is None else str(duration_days),
                })
                row_has_error = True
        except ValueError as exc:
            errors.append({
                "row": excel_row,
                "column": "مدت زمان(روز)",
                "message": str(exc),
                "value": str(row["مدت زمان(روز)"]),
            })
            row_has_error = True

        # Amount fields validation
        amounts: dict[str, Optional[int]] = {}
        for amt_col in AMOUNT_COLUMNS:
            try:
                amt = _parse_strict_int(row[amt_col])
                if amt is not None and amt < 0:
                    errors.append({
                        "row": excel_row,
                        "column": amt_col,
                        "message": f"مقدار «{amt_col}» نمی‌تواند منفی باشد.",
                        "value": str(amt),
                    })
                    row_has_error = True
                else:
                    amounts[amt_col] = amt
            except ValueError as exc:
                errors.append({
                    "row": excel_row,
                    "column": amt_col,
                    "message": str(exc),
                    "value": str(row[amt_col]),
                })
                row_has_error = True

        if not row_has_error:
            has_positive_amount = any((amounts.get(c) or 0) > 0 for c in AMOUNT_COLUMNS)
            if not has_positive_amount:
                errors.append({
                    "row": excel_row,
                    "column": "مبلغ قرارداد(ریالی)",
                    "message": f"سطر {excel_row}: حداقل یکی از مبالغ قرارداد باید دارای مقدار عددی بزرگ‌تر از صفر باشد.",
                })
                row_has_error = True

        # Contract number uniqueness (in-file & existing store)
        c_num = str_values.get("شماره قرارداد")
        if c_num:
            if c_num in seen_numbers:
                errors.append({
                    "row": excel_row,
                    "column": "شماره قرارداد",
                    "message": f'شماره قرارداد "{c_num}" در سطر {excel_row} تکراری است.',
                    "value": c_num,
                })
                row_has_error = True
            else:
                seen_numbers[c_num] = excel_row
                if _contract_exists(c_num):
                    errors.append({
                        "row": excel_row,
                        "column": "شماره قرارداد",
                        "message": f'شماره قرارداد "{c_num}" قبلاً در سیستم ثبت شده است.',
                        "value": c_num,
                    })
                    row_has_error = True

        if not row_has_error and duration_days is not None:
            foreign_currency: Optional[float] = None
            currency_unit: Optional[str] = None
            for col_name, unit_name in [
                ("مبلغ قرارداد(دلاری)", "دلار"),
                ("مبلغ قرارداد(یورویی)", "یورو"),
                ("مبلغ قرارداد(یوان)", "یوان"),
            ]:
                val = amounts.get(col_name)
                if val is not None and val > 0:
                    foreign_currency = float(val)
                    currency_unit = unit_name
                    break

            parsed_entities.append(
                ContractEntity(
                    contractNumber=str_values["شماره قرارداد"],
                    contractName=str_values["نام پروژه"],
                    companyName=str_values["نام شرکت"],
                    initialDurationMonths=None,
                    initialDurationDays=duration_days,
                    initialAmountIRR=float(amounts["مبلغ قرارداد(ریالی)"]) if amounts.get("مبلغ قرارداد(ریالی)") is not None else None,
                    foreignCurrency=foreign_currency,
                    currencyUnit=currency_unit,  # type: ignore[arg-type]
                    startDate=str_values["تاریخ شروع"],
                    endDate=str_values["تاریخ پایان"],
                    siteHandoverDate=None,
                    addenda=[],
                    replans=[],
                )
            )

    if errors:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "فایل دارای خطای اعتبارسنجی است.",
                "errors": errors,
            },
        )

    return parsed_entities


@router.post("/import-excel", response_model=ExcelImportResponse, summary="ورود گروهی قراردادها از فایل اکسل")
async def import_contracts_excel(file: UploadFile = File(...)):
    parsed_entities = await import_contracts_excel_parse_only(file)
    inserted = [_insert_unique_contract(entity) for entity in parsed_entities]
    return ExcelImportResponse(
        ok=True,
        imported_count=len(inserted),
        contracts=[{"contractNumber": item["contractNumber"]} for item in inserted],
    )
