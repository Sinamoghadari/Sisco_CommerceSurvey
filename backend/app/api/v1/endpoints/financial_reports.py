from __future__ import annotations

import io
import logging
import math
import re
from collections import defaultdict
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple
import polars as pl
import xlsxwriter
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

logger = logging.getLogger(__name__)

# Polars is the only spreadsheet engine used for reading/validating imports.

router = APIRouter()

_financial_reports_store: List[dict] = []

REPORT_DATE_COL = "تاریخ گزارش"
DATE_COL = "تاریخ آخرین مبلغ پرداخت شده"
FLOAT_COL = "درصد پیشرفت کار مطابق آخرین صورت وضعیت تایید شده"
FINANCIAL_STATUS_COL = (
    "وضعیت مالی پروژه نسبت به آخرین صورت وضعیت‌ تایید شده "
    "←(مبلغ صورت وضعیت - مبلغ مستهلک شده پیش پرداخت - مبلغ پرداخت شده تجمعی)"
)

REQUIRED_FINANCIAL_COLUMNS = [
    REPORT_DATE_COL,
    "وضعیت مالی پروژه نسبت به آخرین صورت وضعیت‌ تایید شده = "
    "(مبلغ صورت وضعیت - مبلغ پرداخت شده تجمعی)"
)

REQUIRED_FINANCIAL_COLUMNS = [
    "شماره قرارداد",
    "وضعیت قرارداد",
    "مبلغ پیش پرداخت",
    "آخرین مبلغ پرداخت شده",
    DATE_COL,
    "مبلغ پرداخت شده تجمعی تاکنون",
    "مبلغ مستهلک شده پیش پرداخت",
    "آخرین صورت وضعیت تایید شده",
    "مبلغ ناخالص تجمعی ثبت شده در آخرین صورت وضعیت تایید شده",
    FINANCIAL_STATUS_COL,
    "وضعیت",
    FLOAT_COL,
    "توضیحات",
]

# Required non-null fields (and therefore required headers).
REQUIRED_NOT_NULL_STRINGS = [
    REPORT_DATE_COL,
    "شماره قرارداد",
    "وضعیت قرارداد",
    "مبلغ پیش پرداخت",
    "آخرین مبلغ پرداخت شده",
    "مبلغ پرداخت شده تجمعی تاکنون",
    "مبلغ مستهلک شده پیش پرداخت",
    "آخرین صورت وضعیت تایید شده",
    "مبلغ ناخالص تجمعی ثبت شده در آخرین صورت وضعیت تایید شده",
    FINANCIAL_STATUS_COL,
]

NULLABLE_FINANCIAL_COLUMNS = {
    DATE_COL,
    "وضعیت",
    FLOAT_COL,
    "توضیحات",
}

# Fuzzy header matching is only used after normalized exact/alias matching.
# A minimum normalized similarity of 0.88 catches typo/formatting variants while
# avoiding collisions between similar but distinct financial columns.
FUZZY_MATCH_THRESHOLD = 0.88

DATE_PATTERN = r"^\d{4}/\d{2}/\d{2}$"

# Explicit aliases are normalized and compared exactly before fuzzy matching.
CANONICAL_HEADER_ALIASES: Dict[str, Tuple[str, ...]] = {
    FINANCIAL_STATUS_COL: (
        "وضعیت مالی پروژه نسبت به آخرین صورت وضعیت تایید شده",
        "وضعیت مالی پروژه نسبت به آخرین صورت وضعیت‌ تایید شده",
    ),
}


class FastPersianNormalizer:
    """Fast, deterministic Persian header/text normalizer."""

    _TRANSLATION_TABLE = str.maketrans(
        {
            "ك": "ک",
            "ي": "ی",
            "ى": "ی",
            "ۀ": "ه‌ی",
            "ة": "ت",
            "۰": "0",
            "۱": "1",
            "۲": "2",
            "۳": "3",
            "۴": "4",
            "۵": "5",
            "۶": "6",
            "۷": "7",
            "۸": "8",
            "۹": "9",
            "٠": "0",
            "١": "1",
            "٢": "2",
            "٣": "3",
            "٤": "4",
            "٥": "5",
            "٦": "6",
            "٧": "7",
            "٨": "8",
            "٩": "9",
        }
    )
    _WHITESPACE_TRANSLATION = str.maketrans(
        {
            "\r": " ",
            "\n": " ",
            "\t": " ",
            "\v": " ",
            "\f": " ",
            "\u00a0": " ",
            "\u1680": " ",
            "\u2000": " ",
            "\u2001": " ",
            "\u2002": " ",
            "\u2003": " ",
            "\u2004": " ",
            "\u2005": " ",
            "\u2006": " ",
            "\u2007": " ",
            "\u2008": " ",
            "\u2009": " ",
            "\u200a": " ",
            "\u2028": " ",
            "\u2029": " ",
            "\u202f": " ",
            "\u205f": " ",
            "\u3000": " ",
        }
    )
    # Remove C0/C1 controls and invisible directional/zero-width characters
    # except ZWNJ (U+200C), which is preserved for Persian orthography.
    _CONTROL_CHARS_RE = re.compile(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f"
        r"\u200b\u200d\u200e\u200f\u202a-\u202e\u2060\ufeff]"
    )
    _ZWNJ_RUN_RE = re.compile(r"\u200c+")
    _ARROW_RE = re.compile(r"\s*←\s*")
    _SPACE_RUN_RE = re.compile(r"\s+")

    @staticmethod
    def normalize(value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, float) and math.isnan(value):
            return ""

        text = str(value)
        text = text.translate(FastPersianNormalizer._TRANSLATION_TABLE)
        text = text.translate(FastPersianNormalizer._WHITESPACE_TRANSLATION)
        text = FastPersianNormalizer._CONTROL_CHARS_RE.sub("", text)
        text = text.replace("\u0640", "")
        text = FastPersianNormalizer._ZWNJ_RUN_RE.sub("\u200c", text)
        text = FastPersianNormalizer._ARROW_RE.sub(" ← ", text)
        text = FastPersianNormalizer._SPACE_RUN_RE.sub(" ", text)
        return text.strip()


_normalizer = FastPersianNormalizer()


def _find_header_row_index(raw_df: pl.DataFrame, normalizer: FastPersianNormalizer) -> int:
    anchor_keywords = [
        normalizer.normalize("شماره قرارداد"),
        normalizer.normalize(REPORT_DATE_COL),
        normalizer.normalize("وضعیت قرارداد"),
    ]

    for row_idx in range(min(10, raw_df.height)):
        row_values = raw_df.row(row_idx)
        normalized_values = [
            normalizer.normalize(value)
            for value in row_values
            if value is not None and normalizer.normalize(value)
        ]
        matched = sum(
            any(anchor in value for value in normalized_values)
            for anchor in anchor_keywords
        )
        if matched >= 2:
            return row_idx

    return 0


def _read_header_entries(
    raw_headers: List[str],
    raw_columns: List[str],
    normalizer: FastPersianNormalizer,
) -> List[dict]:
    entries: List[dict] = []
    for idx, raw_header in enumerate(raw_headers):
        norm_header = normalizer.normalize(raw_header)
        if norm_header:
            entries.append(
                {
                    "column": raw_columns[idx],
                    "raw": raw_header,
                    "norm": norm_header,
                }
            )
    return entries


def _resolve_header_mapping(
    raw_headers: List[str],
    raw_columns: List[str],
    normalizer: FastPersianNormalizer,
) -> Dict[str, str]:
    """Map expected canonical headers to raw workbook column names.

    Exact normalized matches (including explicit aliases) take priority.
    Remaining columns are matched by similarity >= FUZZY_MATCH_THRESHOLD.
    Ambiguous matches are rejected instead of guessed.
    """
    logger.info("Financial report raw headers: %s", raw_headers)

    entries = _read_header_entries(raw_headers, raw_columns, normalizer)
    expected_norms = {
        canonical: normalizer.normalize(canonical)
        for canonical in REQUIRED_FINANCIAL_COLUMNS
    }
    accepted_norms: Dict[str, set[str]] = {}
    for canonical in REQUIRED_FINANCIAL_COLUMNS:
        accepted = {expected_norms[canonical]}
        for alias in CANONICAL_HEADER_ALIASES.get(canonical, ()):
            accepted.add(normalizer.normalize(alias))
        accepted_norms[canonical] = accepted

    resolved: Dict[str, str] = {}
    used_columns: set[str] = set()

    exact_assignments: Dict[str, List[dict]] = defaultdict(list)
    for entry in entries:
        matched_canonicals = [
            canonical
            for canonical in REQUIRED_FINANCIAL_COLUMNS
            if entry["norm"] in accepted_norms[canonical]
        ]
        if len(matched_canonicals) > 1:
            targets = "، ".join(f"«{canonical}»" for canonical in matched_canonicals)
            raise HTTPException(
                status_code=400,
                detail={
                    "message": (
                        f"ستون «{entry['raw']}» به‌طور مبهم با چند فیلد مورد انتظار "
                        f"مطابقت دارد: {targets}. لطفاً نام ستون را دقیق‌تر وارد کنید."
                    ),
                    "ambiguous_headers": [entry["raw"]],
                    "possible_targets": matched_canonicals,
                },
            )
        if len(matched_canonicals) == 1:
            exact_assignments[matched_canonicals[0]].append(entry)

    for canonical, matches in exact_assignments.items():
        if len(matches) > 1:
            uploaded_names = "، ".join(f"«{match['raw']}»" for match in matches)
            raise HTTPException(
                status_code=400,
                detail={
                    "message": (
                        f"ستون‌های {uploaded_names} در فایل اکسل به یک فیلد مورد انتظار "
                        f"«{canonical}» نگاشت می‌شوند. هر ستون فقط می‌تواند به یک فیلد "
                        "نگاشت شود؛ لطفاً نام ستون‌ها را یکتا کنید."
                    ),
                    "ambiguous_headers": [match["raw"] for match in matches],
                    "possible_targets": [canonical],
                },
            )
        resolved[canonical] = matches[0]["column"]
        used_columns.add(matches[0]["column"])

    remaining_canonicals = [
        canonical
        for canonical in REQUIRED_FINANCIAL_COLUMNS
        if canonical not in resolved
    ]
    remaining_entries = [
        entry for entry in entries if entry["column"] not in used_columns
    ]

    candidates: List[Tuple[str, dict, float]] = []
    for canonical in remaining_canonicals:
        expected = expected_norms[canonical]
        for entry in remaining_entries:
<<<<<<< HEAD
            score = SequenceMatcher(None, expected, entry["norm"]).ratio()
            if score >= FUZZY_MATCH_THRESHOLD:
                candidates.append((canonical, entry, score))
=======
            # Exact normalized matching only (fuzzy matching disabled)
            if False:
                candidates.append((canonical, entry, 1.0))
>>>>>>> 7dc5d444dd4e2f781c501760ed3b494b09c7ea09

    by_entry_column: Dict[str, List[Tuple[str, float]]] = defaultdict(list)
    by_canonical: Dict[str, List[Tuple[dict, float]]] = defaultdict(list)
    for canonical, entry, score in candidates:
        by_entry_column[entry["column"]].append((canonical, score))
        by_canonical[canonical].append((entry, score))

    entry_by_column = {entry["column"]: entry for entry in entries}
    for column_name, matches in by_entry_column.items():
        target_canonicals = sorted(
            {canonical for canonical, _ in matches},
            key=lambda canonical: (
                -max(score for target, score in matches if target == canonical),
                REQUIRED_FINANCIAL_COLUMNS.index(canonical),
            ),
        )
        if len(target_canonicals) > 1:
            entry = entry_by_column[column_name]
            targets = "، ".join(f"«{canonical}»" for canonical in target_canonicals)
            raise HTTPException(
                status_code=400,
                detail={
                    "message": (
                        f"ستون «{entry['raw']}» به‌طور مبهم با چند فیلد مورد انتظار "
                        f"مطابقت دارد: {targets}. حداقل شباهت مجاز "
                        f"{FUZZY_MATCH_THRESHOLD:.2f} است؛ لطفاً نام ستون را دقیق‌تر وارد کنید."
                    ),
                    "ambiguous_headers": [entry["raw"]],
                    "possible_targets": target_canonicals,
                },
            )

    for canonical, matches in by_canonical.items():
        unique_columns = {entry["column"] for entry, _ in matches}
        if len(unique_columns) > 1:
            ranked_matches = sorted(
                matches,
                key=lambda item: (-item[1], item[0]["raw"]),
            )
            uploaded_names = "، ".join(
                f"«{entry['raw']}»" for entry, _ in ranked_matches
            )
            raise HTTPException(
                status_code=400,
                detail={
                    "message": (
                        f"چند ستون در فایل اکسل به‌طور مبهم با فیلد مورد انتظار "
                        f"«{canonical}» مطابقت دارند: {uploaded_names}. لطفاً نام "
                        "ستون‌ها را دقیق‌تر وارد کنید."
                    ),
                    "ambiguous_headers": [
                        entry["raw"] for entry, _ in ranked_matches
                    ],
                    "possible_targets": [canonical],
                },
            )

    for canonical, matches in by_canonical.items():
        entry = matches[0][0]
        resolved[canonical] = entry["column"]
        used_columns.add(entry["column"])

    raw_header_by_column = {
        raw_columns[idx]: raw_headers[idx] for idx in range(len(raw_columns))
    }
    resolved_mapping_for_log = {
        canonical: raw_header_by_column.get(column, column)
        for canonical, column in resolved.items()
    }
    unmatched_headers = [
        raw_headers[idx]
        for idx, column in enumerate(raw_columns)
        if column not in used_columns
    ]
    logger.info(
        "Financial report resolved header mapping=%s unmatched_headers=%s",
        resolved_mapping_for_log,
        unmatched_headers,
    )

    missing_required = [
        canonical
        for canonical in REQUIRED_NOT_NULL_STRINGS
        if canonical not in resolved
    ]
    if missing_required:
        raise HTTPException(
            status_code=400,
            detail={
                "message": (
                    "ستون‌های اجباری زیر در فایل اکسل یافت نشدند: "
                    f"{'، '.join(missing_required)}"
                ),
                "missing_columns": missing_required,
            },
        )

    return resolved


def _validate_and_build_rows(mapped_df: pl.DataFrame) -> List[dict]:
    work_df = mapped_df.with_columns(
        [
            pl.col(canonical)
            .cast(pl.Utf8, strict=False)
            .str.strip_chars()
            .alias(f"__trim_{canonical}")
            for canonical in REQUIRED_FINANCIAL_COLUMNS
        ]
    ).with_columns(
        pl.col(f"__trim_{FLOAT_COL}")
        .cast(pl.Float64, strict=False)
        .alias("__parsed_progress")
    )

    def non_empty_expr(canonical: str) -> pl.Expr:
        trimmed = pl.col(f"__trim_{canonical}")
        return (trimmed.is_not_null() & (trimmed != "")).fill_null(False)

    def valid_date_expr(canonical: str) -> pl.Expr:
        value = pl.col(f"__trim_{canonical}")
        month = value.str.slice(5, 2).cast(pl.Int32, strict=False)
        day = value.str.slice(8, 2).cast(pl.Int32, strict=False)
        return (
            non_empty_expr(canonical)
            & value.str.contains(DATE_PATTERN).fill_null(False)
            & month.is_between(1, 12).fill_null(False)
            & (
                ((month <= 6) & day.is_between(1, 31))
                | ((month >= 7) & day.is_between(1, 30))
            ).fill_null(False)
        )

    errors: List[dict] = []

    def append_errors(
        mask: pl.Expr,
        canonical: str,
        message: str,
        *,
        include_value: bool = False,
        value_column: Optional[str] = None,
    ) -> None:
        select_exprs = [pl.col("__excel_row")]
        if include_value and value_column is not None:
            select_exprs.append(pl.col(value_column).alias("__error_value"))
        bad_rows = work_df.filter(mask.fill_null(False)).select(select_exprs)
        for row in bad_rows.iter_rows(named=True):
            error: dict[str, Any] = {
                "row": int(row["__excel_row"]),
                "column": canonical,
                "message": message,
            }
            if include_value and value_column is not None:
                value = row.get("__error_value")
                error["value"] = None if value is None else str(value)
            errors.append(error)

    for canonical in REQUIRED_NOT_NULL_STRINGS:
        if canonical == REPORT_DATE_COL:
            continue
        append_errors(
            ~non_empty_expr(canonical),
            canonical,
            f"ستون «{canonical}» الزامی است و نمی‌تواند خالی باشد.",
        )

    append_errors(
        ~non_empty_expr(REPORT_DATE_COL),

        REPORT_DATE_COL,
        f"ستون «{REPORT_DATE_COL}» الزامی است و نمی‌تواند خالی باشد.",
    )
    append_errors(
        non_empty_expr(REPORT_DATE_COL) & ~valid_date_expr(REPORT_DATE_COL),
        REPORT_DATE_COL,
        "فرمت تاریخ باید YYYY/MM/DD باشد.",

            f"ستون «{REPORT_DATE_COL}» الزامی است و نمی‌تواند خالی باشد.",
    )
    append_errors(
        non_empty_expr(REPORT_DATE_COL) & ~valid_date_expr(REPORT_DATE_COL),
            "فرمت تاریخ باید YYYY/MM/DD باشد.",

        include_value=True,
        value_column=f"__trim_{REPORT_DATE_COL}",
    )
    append_errors(
        non_empty_expr(DATE_COL) & ~valid_date_expr(DATE_COL),
        DATE_COL,
        "فرمت تاریخ باید YYYY/MM/DD باشد.",
        include_value=True,
        value_column=f"__trim_{DATE_COL}",
    )

    parsed_progress = pl.col("__parsed_progress")
    valid_progress = (
        parsed_progress.is_not_null() & parsed_progress.is_finite().fill_null(False)
    ).fill_null(False)
    append_errors(
        non_empty_expr(FLOAT_COL) & ~valid_progress,
        FLOAT_COL,
        "مقدار درصد پیشرفت باید عدد اعشاری معتبر باشد.",
        include_value=True,
        value_column=f"__trim_{FLOAT_COL}",
    )

    if errors:
        column_order = {
            canonical: idx
            for idx, canonical in enumerate(REQUIRED_FINANCIAL_COLUMNS)
        }
        errors.sort(
            key=lambda item: (
                item["row"],
                column_order.get(item.get("column"), len(column_order)),
            )
        )
        raise HTTPException(
            status_code=400,
            detail={
                "message": "فایل گزارش مالی دارای خطای اعتبارسنجی است.",
                "errors": errors,
            },
        )

    output_exprs: List[pl.Expr] = []
    for canonical in REQUIRED_FINANCIAL_COLUMNS:
        trimmed = pl.col(f"__trim_{canonical}")
        if canonical == FLOAT_COL:
            output_exprs.append(
                pl.when(trimmed.is_null() | (trimmed == ""))
                .then(pl.lit(None, dtype=pl.Float64))
                .otherwise(pl.col("__parsed_progress"))
                .alias(canonical)
            )
        elif canonical in NULLABLE_FINANCIAL_COLUMNS:
            output_exprs.append(
                pl.when(trimmed.is_null() | (trimmed == ""))
                .then(pl.lit(None, dtype=pl.Utf8))
                .otherwise(trimmed)
                .alias(canonical)
            )
        else:
            output_exprs.append(trimmed.alias(canonical))

    return work_df.select(output_exprs).to_dicts()


async def _parse_and_validate_financial_excel(file: UploadFile) -> List[dict]:
    filename = (file.filename or "").lower()
    if not (filename.endswith(".xlsx") or filename.endswith(".xls")):
        raise HTTPException(
            status_code=400,
            detail="فایل آپلودشده باید با فرمت اکسل باشد.",
        )

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="فایل اکسل خالی است.")

    try:
        workbook_frames = pl.read_excel(
            raw,
            sheet_id=0,
            engine="calamine",
            has_header=False,
            infer_schema_length=0,
            drop_empty_rows=False,
            drop_empty_cols=False,
            raise_if_empty=False,
        )
    except Exception:
        logger.exception(
            "Failed to read financial report workbook (filename=%s)", filename
        )
        raise HTTPException(
            status_code=400,
            detail="فایل آپلودشده باید با فرمت اکسل باشد.",
        )

    if not isinstance(workbook_frames, dict) or not workbook_frames:
        raise HTTPException(status_code=400, detail="فایل اکسل خالی است.")

    sheet_names = list(workbook_frames.keys())
    if len(sheet_names) > 1:
        raise HTTPException(
            status_code=400,
            detail=(
                "فایل اکسل گزارش مالی باید دقیقاً یک شیت داشته باشد؛ "
                f"اما {len(sheet_names)} شیت یافت شد: {'، '.join(sheet_names)}"
            ),
        )

    sheet_name = sheet_names[0]
    raw_df = workbook_frames[sheet_name]
    if raw_df.height == 0:
        raise HTTPException(status_code=400, detail="فایل اکسل خالی است.")

    header_row_idx = _find_header_row_index(raw_df, _normalizer)
    raw_header_row = raw_df.row(header_row_idx)
    raw_headers = ["" if value is None else str(value) for value in raw_header_row]
    raw_columns = list(raw_df.columns)

    mapping = _resolve_header_mapping(raw_headers, raw_columns, _normalizer)

    data_df = raw_df.slice(header_row_idx + 1).with_row_index(
        "__excel_row", offset=header_row_idx + 2
    )
    raw_data_columns = [column for column in data_df.columns if column != "__excel_row"]
    if raw_data_columns:
        non_empty_row = pl.any_horizontal(
            [
                pl.col(column)
                .cast(pl.Utf8, strict=False)
                .fill_null("")
                .str.strip_chars()
                != ""
                for column in raw_data_columns
            ]
        )
        data_df = data_df.filter(non_empty_row)

    series_list = [data_df.get_column("__excel_row")]
    for canonical in REQUIRED_FINANCIAL_COLUMNS:
        source_column = mapping.get(canonical)
        if source_column is None:
            series_list.append(
                pl.Series(canonical, [None] * data_df.height, dtype=pl.Utf8)
            )
        else:
            series_list.append(
                data_df.get_column(source_column)
                .cast(pl.Utf8, strict=False)
                .alias(canonical)
            )
    mapped_df = pl.DataFrame(series_list)

    return _validate_and_build_rows(mapped_df)


@router.get("", summary="دریافت فهرست گزارش‌های مالی")
async def list_financial_reports():
    return _financial_reports_store


@router.get("/import-template", summary="دانلود نمونه فرم اکسل گزارش مالی")
async def download_financial_template():
    template_df = pl.DataFrame(
        schema={column: pl.Utf8 for column in REQUIRED_FINANCIAL_COLUMNS}
    )
    buf = io.BytesIO()
    workbook = xlsxwriter.Workbook(buf, {"in_memory": True})
    worksheet = workbook.add_worksheet("FinancialReports")
    worksheet.right_to_left()

    try:
        template_df.write_excel(
            workbook=workbook,
            worksheet=worksheet,
            include_header=True,
            autofilter=False,
            table_style="Table Style Light 1",
            header_format={
                "font_name": "Tahoma",
                "font_size": 10,
                "bold": True,
                "font_color": "#0F172A",
                "bg_color": "#E2E8F0",
                "border": 1,
                "border_color": "#CBD5E1",
                "align": "center",
                "valign": "vcenter",
                "text_wrap": True,
            },
            column_widths={
                column: min(
                    max(
                        max((len(line) for line in column.split("\n")), default=10)
                        * 8
                        + 24,
                        110,
                    ),
                    360,
                )
                for column in REQUIRED_FINANCIAL_COLUMNS
            },
            row_heights={0: 42},
        )
    finally:
        workbook.close()

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="financial_reports_template.xlsx"'
        },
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

def _validate_report_date(report_date: str) -> str:
    val = (report_date or "").strip()
    if not val or not re.fullmatch(r"\d{4}/\d{2}/\d{2}", val):
        raise HTTPException(
            status_code=400,
            detail="فرمت تاریخ گزارش نامعتبر است. لطفاً تاریخ را به صورت YYYY/MM/DD وارد کنید.",
        )
    return val


@router.post("/preview-excel", summary="پیش‌نمایش و اعتبارسنجی فایل اکسل گزارش مالی")
async def preview_financial_excel(
    file: UploadFile = File(...),
    report_date: str = Form(...),
):
    validated_date = _validate_report_date(report_date)
    rows = await _parse_and_validate_financial_excel(file)
    injected_rows = [{REPORT_DATE_COL: validated_date, **r} for r in rows]
    total = len(injected_rows)
    if total <= 6:
        head_rows = injected_rows
        tail_rows = []
        omitted = 0
    else:
        head_rows = injected_rows[:3]
        tail_rows = injected_rows[-3:]
        omitted = total - 6

    out_columns = [REPORT_DATE_COL] + [c for c in REQUIRED_FINANCIAL_COLUMNS if c != REPORT_DATE_COL]
    return {
        "ok": True,
        "total_rows": total,
        "columns": out_columns,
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
async def import_financial_excel(
    file: UploadFile = File(...),
    report_date: str = Form(...),
):
    validated_date = _validate_report_date(report_date)
    rows = await _parse_and_validate_financial_excel(file)
    injected_rows = [{REPORT_DATE_COL: validated_date, **r} for r in rows]
    _financial_reports_store.extend(injected_rows)
    return {
        "ok": True,
        "imported_count": len(injected_rows),

    }
