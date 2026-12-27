/**
 * منطق مشترک اعتبارسنجی فایل‌های گزارش‌های پروژه
 * فقط سمت کلاینت؛ فایل‌ها هرگز بارگذاری یا به سرور ارسال نمی‌شوند.
 */

/** نوع گزارش */
export type ReportKind = 'financial' | 'progress'

/** پسوندهای مجاز برای گزارش مالی (Excel) */
export const FINANCIAL_REPORT_EXTENSIONS = ['xls', 'xlsx'] as const

/** پسوندهای مجاز برای گزارش پیشرفت پروژه (Microsoft Project) */
export const PROGRESS_REPORT_EXTENSIONS = ['mpp'] as const

/**
 * MIME type ها فقط به‌عنوان راستی‌آزمایی ثانویه استفاده می‌شوند.
 * تشخیص MIME در مرورگرها برای همین فرمت‌ها ناپایدار است،
 * بنابراین پسوند فایل معیار اصلی اعتبارسنجی است.
 */
export const FINANCIAL_REPORT_MIME_TYPES = [
  'application/vnd.ms-excel',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  'application/x-excel',
  'application/x-msexcel',
  'application/cdf-v2',
] as const

export const PROGRESS_REPORT_MIME_TYPES = [
  'application/vnd.ms-project',
  'application/x-ms-project',
  'application/x-msproject',
] as const

function allowedExtensionsFor(kind: ReportKind): readonly string[] {
  return kind === 'financial'
    ? FINANCIAL_REPORT_EXTENSIONS
    : PROGRESS_REPORT_EXTENSIONS
}

function allowedMimeTypesFor(kind: ReportKind): readonly string[] {
  return kind === 'financial'
    ? FINANCIAL_REPORT_MIME_TYPES
    : PROGRESS_REPORT_MIME_TYPES
}

/** رشته‌ی ویژگی accept برای input فایل */
export function acceptForReport(kind: ReportKind): string {
  const extensions = allowedExtensionsFor(kind)
  return [
    ...extensions.map(extension => `.${extension}`),
    ...allowedMimeTypesFor(kind),
  ].join(',')
}

function extensionOf(fileName: string): string {
  const name = String(fileName ?? '').trim()
  if (!name.includes('.')) {
    return ''
  }
  return name.split('.').pop()!.toLowerCase()
}

export const REQUIRED_DATE_MESSAGE = 'تاریخ گزارش الزامی است.'
export const REQUIRED_FILE_MESSAGE = 'انتخاب فایل الزامی است.'
export const MULTIPLE_FILES_MESSAGE = 'تنها یک فایل می‌توانید انتخاب کنید.'

/**
 * اعتبارسنجی فایل بر اساس پسوند و به‌صورت ثانویه MIME type.
 * در صورت معتبر بودن null و در غیر این صورت پیام خطا برمی‌گردد.
 */
export function validateReportFile(file: File, kind: ReportKind): string | null {
  const extension = extensionOf(file?.name)
  const allowedExtensions = allowedExtensionsFor(kind)

  if (!allowedExtensions.includes(extension)) {
    return kind === 'financial'
      ? 'فرمت فایل مجاز نیست؛ تنها فایل‌های Excel با پسوند .xls یا .xlsx پذیرفته می‌شوند.'
      : 'فرمت فایل مجاز نیست؛ تنها فایل‌های Microsoft Project با پسوند .mpp پذیرفته می‌شوند.'
  }

  const mimeType = String(file?.type ?? '').toLowerCase()

  // بعضی مرورگرها برای این فرمت‌ها MIME خالی یا application/octet-stream برمی‌گردانند
  // که نباید موجب رد شدن فایل معتبر شود.
  if (
    mimeType
    && mimeType !== 'application/octet-stream'
    && !allowedMimeTypesFor(kind).includes(mimeType)
  ) {
    return 'نوع فایل انتخاب‌شده با فرمت مورد نیاز هم‌خوانی ندارد.'
  }

  return null
}
