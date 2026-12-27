/**
 * ابزارهای قالب‌بندی مقادیر پولی (فقط سمت کلاینت).
 * نمایش با جداکننده هزارگان، اما state و JSON همیشه عدد خام بدون جداکننده نگهداری می‌شود.
 */

/** ارقام فارسی و عربی را به ارقام لاتین تبدیل می‌کند */
export function toLatinDigits(value: string | number | null | undefined): string {
  return String(value ?? '')
    .replace(/[۰-۹]/g, char => String(char.charCodeAt(0) - 0x06F0))
    .replace(/[٠-٩]/g, char => String(char.charCodeAt(0) - 0x0660))
}

/** رشته‌ی عددی را بدون جداکننده و فقط با ارقام لاتین برمی‌گرداند */
export function digitsOnly(value: string | number | null | undefined): string {
  return toLatinDigits(value).replace(/\D/g, '')
}

/** نمایش عدد با جداکننده هزارگان (مثلاً 114,115) */
export function formatThousands(value: string | number | null | undefined): string {
  const digits = digitsOnly(value)
  if (!digits) {
    return ''
  }
  return Number(digits).toLocaleString('en-US')
}

/** تبدیل مقدار نمایشی (با جداکننده) به عدد صحیح خام؛ در صورت خالی بودن null */
export function toRawInteger(value: string | number | null | undefined): number | null {
  const digits = digitsOnly(value)
  if (!digits) {
    return null
  }
  const parsed = Number.parseInt(digits, 10)
  return Number.isNaN(parsed) ? null : parsed
}

/** آیا مقدار نمایشی معتبر و بیشتر از صفر است؟ */
export function isPositiveAmount(value: string | number | null | undefined): boolean {
  const raw = toRawInteger(value)
  return raw !== null && raw > 0
}
