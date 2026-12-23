/**
 * انواع، مقادیر ثابت و دسترسی به ذخیره‌ساز /mock قراردادها.
 * داده‌ها به‌صورت آرایه در فایل‌های JSON مربوط به هر نوع نگهداری می‌شوند.
 */

/** انواع رکورد قرارداد */
export type ContractRecordType = 'initial_contract' | 'addendum' | 'replan'

/** واحدهای ارز مجاز */
export const CURRENCY_UNITS = ['یورو', 'دلار', 'یوان'] as const
export type CurrencyUnit = typeof CURRENCY_UNITS[number]

/** انواع الحاقیه */
export const ADDENDUM_TYPES = ['ریالی', 'زمانی', 'ریالی-زمانی'] as const
export type AddendumType = typeof ADDENDUM_TYPES[number]

/** شماره‌های مجاز الحاقیه */
export const ADDENDUM_NUMBERS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15] as const

/** آیا الحاقیه دارد؟ */
export const HAS_ADDENDUM_OPTIONS = ['دارد', 'ندارد'] as const

/** بله / خیر */
export const YES_NO_OPTIONS = ['بله', 'خیر'] as const

/** پیش‌نویس «قرارداد اولیه» که فقط در حافظه‌ی کلاینت نگهداری می‌شود */
export interface InitialContractPayload {
  contractNumber: string
  amountIRR: number | null
  amountForeign: number | null
  currencyUnit: CurrencyUnit | null
  startDate: string | null
  endDate: string | null
  handoverDate: string | null
}

/** پیش‌نویس «الحاقیه» */
export interface AddendumPayload {
  hasAddendum: 'دارد' | 'ندارد'
  addendumIndex: number | null
  addendumCode: string
  addendumType: AddendumType | null
  newAmountIRR: number | null
  newAmountForeign: number | null
  currencyUnit: CurrencyUnit | null
  newContractDate: string | null
}

/** پیش‌نویس «replan» */
export interface ReplanPayload {
  hasReplan: 'بله' | 'خیر'
  relatedToAddendum: 'بله' | 'خیر' | null
  relatedAddendumNumber: number | null
  replanDate: string | null
}

/** رکورد ذخیره‌شده در فایل JSON (با فضاهایی که سرور اضافه می‌کند) */
export type StoredRecord<T> = T & {
  /** شناسه‌ی کلاینت برای ردیابی ویرایش یک رکورد */
  id?: string
  /** زمان ثبت در سرور */
  submittedAt?: string
}

/** تبدیل تاریخ به رشته‌ی ISO بدون ساعت (برای نگهداری در JSON) */
export function toIsoDate(date: Date | null | undefined): string | null {
  if (!date) {
    return null
  }
  const value = date instanceof Date ? date : new Date(date)
  if (Number.isNaN(value.getTime())) {
    return null
  }
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

/** تبدیل رشته‌ی ISO به Date (برای پرکردن مجدد فرم‌ها) */
export function isoToDate(value: string | null | undefined): Date | null {
  if (!value) {
    return null
  }
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? null : date
}

/** نمایش تاریخ به تقویم شمسی برای جدول خلاصه */
export function formatJalaliDate(value: string | Date | null | undefined): string {
  if (!value) {
    return '-'
  }
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) {
    return '-'
  }
  try {
    return new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    }).format(date)
  }
  catch {
    return '-'
  }
}

/** ذخیره‌ساز /mock قراردادها */
export function useContractStore() {
  /** افزودن رکورد به فایل JSON مربوطه */
  async function save(type: ContractRecordType, payload: unknown) {
    return await $fetch<{ ok: boolean }>(`/api/Sisco_Projects/${type}`, {
      method: 'POST',
      body: payload,
    })
  }

  /** خواندن رکوردهای ذخیره‌شده */
  async function list<T = unknown>(type: ContractRecordType): Promise<T[]> {
    const data = await $fetch<T[] | null>(`/api/Sisco_Projects/${type}`)
    return Array.isArray(data) ? data : []
  }

  /**
   * ثبت نهایی: داده‌ی کامل سه بخش به‌صورت مجزا در فایل‌های JSON مربوطه ذخیره می‌شود.
   * از همان مکانیزم mock موجود (بدون ایجاد بک‌اند جدید) استفاده می‌کند.
   */
  async function saveCombined(payload: {
    initial_contract: InitialContractPayload | null
    addendum: AddendumPayload | null
    replan: ReplanPayload | null
  }) {
    await Promise.all([
      save('initial_contract', payload.initial_contract),
      save('addendum', payload.addendum),
      save('replan', payload.replan),
    ])
  }

  return { save, list, saveCombined }
}
