/**
 * انواع، مقادیر ثابت و دسترسی به ذخیره‌ساز /mock قراردادها.
 *
 * معماری داده: موجودیت ریشه «قرارداد» است و الحاقیه‌ها و replanها
 * به‌صورت آرایه‌ی تو در تو در همان شیء نگهداری می‌شوند
 * (مقدار پیش‌فرض در تب «مشاهده قراردادها» قابل بازبینی است).
 * تاریخ‌ها در JSON به‌صورت رشته‌ی شمسی «YYYY/MM/DD» ذخیره می‌شوند؛
 * فرم‌ها همچنان با Date میلادی کار می‌کنند.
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
  contractName: string
  companyName: string
  initialDurationMonths: number | null
  initialDurationDays: number | null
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

/**
 * الحاقیه‌ی تو در تو داخل قرارداد.
 * `details` مقادیر وابسته به نوع الحاقیه را نگه می‌دارد.
 */
export interface NestedAddendum {
  addendumNumber: number
  addendumCode: string
  addendumType: AddendumType
  details: {
    newAmountIRR: number | null
    newAmountForeign: number | null
    currencyUnit: CurrencyUnit | null
    /** تاریخ شمسی «YYYY/MM/DD» */
    newContractDate: string | null
  }
}

/** replan تو در تو داخل قرارداد */
export interface NestedReplan {
  isRelatedToAddendum: boolean
  relatedAddendumNumber: number | null
  /** تاریخ شمسی «YYYY/MM/DD» */
  replanDate: string | null
  details: {
    hasReplan: 'بله'
    relatedToAddendum: 'بله' | 'خیر'
  }
}

/**
 * موجودیت یکپارچه‌ی قرارداد که در فایل contract.json ذخیره می‌شود.
 * هر قرارداد می‌تواند چند الحاقیه و چند replan داشته باشد.
 */
export interface ContractEntity {
  contractNumber: string
  contractName: string
  companyName: string
  initialDurationMonths: number | null
  initialDurationDays: number | null
  initialAmountIRR: number | null
  foreignCurrency: number | null
  currencyUnit: CurrencyUnit | null
  /** تاریخ شمسی «YYYY/MM/DD» */
  startDate: string | null
  /** تاریخ شمسی «YYYY/MM/DD» */
  endDate: string | null
  /** تاریخ شمسی «YYYY/MM/DD» */
  siteHandoverDate: string | null
  addenda: NestedAddendum[]
  replans: NestedReplan[]
  createdAt?: string
  updatedAt?: string
}

/** رکورد ذخیره‌شده در فایل JSON (با فضاهایی که سرور اضافه می‌کند) */
export type StoredRecord<T> = T & {
  /** شناسه‌ی کلاینت برای ردیابی ویرایش یک رکورد */
  id?: string
  /** زمان ثبت در سرور */
  submittedAt?: string
}

/** تبدیل تاریخ به رشته‌ی ISO بدون ساعت (برای نگهداری در state فرم‌ها) */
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

/** تبدیل ارقام لاتین به فارسی (برای نمایش تاریخ‌های شمسی ذخیره‌شده) */
export function toPersianDigits(value: string | null | undefined): string {
  return String(value ?? '').replace(/[0-9]/g, char => String.fromCharCode(0x06F0 + Number(char)))
}

/** نمایش تاریخ شمسی ذخیره‌شده («YYYY/MM/DD») با ارقام فارسی */
export function formatJalaliText(value: string | null | undefined): string {
  return value ? toPersianDigits(value) : '—'
}

/* ------------------------------------------------------------------ *
 * تبدیل تقویم شمسی ↔ میلادی (الگوریتم jalaali-js)
 * تاریخ‌ها در JSON شمسی ذخیره می‌شوند و فرم‌ها با Date میلادی کار می‌کنند.
 * ------------------------------------------------------------------ */

function div(a: number, b: number): number {
  return ~~(a / b)
}

function mod(a: number, b: number): number {
  return a - ~~(a / b) * b
}

const JALAALI_BREAKS = [
  -61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210,
  1635, 2060, 2097, 2192, 2262, 2324, 2394, 2456, 3178,
]

interface JalCalResult {
  leap: number
  gy: number
  march: number
}

function jalCal(jy: number): JalCalResult {
  const bl = JALAALI_BREAKS.length
  const gy = jy + 621
  let leapJ = -14
  let jp = JALAALI_BREAKS[0]
  let jump = 0
  let jm = 0

  if (jy < jp || jy >= JALAALI_BREAKS[bl - 1]) {
    throw new Error(`Invalid Jalaali year ${jy}`)
  }

  for (let i = 1; i < bl; i += 1) {
    jm = JALAALI_BREAKS[i]
    jump = jm - jp
    if (jy < jm) {
      break
    }
    leapJ = leapJ + div(jump, 33) * 8 + div(mod(jump, 33), 4)
    jp = jm
  }

  let n = jy - jp
  leapJ = leapJ + div(n, 33) * 8 + div(mod(n, 33) + 3, 4)
  if (mod(jump, 33) === 4 && jump - n === 4) {
    leapJ += 1
  }

  const leapG = div(gy, 4) - div((div(gy, 100) + 1) * 3, 4) - 150
  const march = 20 + leapJ - leapG

  if (jump - n < 6) {
    n = n - jump + div(jump + 4, 33) * 33
  }

  let leap = mod(mod(n + 1, 33) - 1, 4)
  if (leap === -1) {
    leap = 4
  }

  return { leap, gy, march }
}

function gregorianToJdn(gy: number, gm: number, gd: number): number {
  let d = div((gy + div(gm - 8, 6) + 100100) * 1461, 4)
    + div(153 * mod(gm + 9, 12) + 2, 5)
    + gd - 34840408
  d = d - div(div(gy + 100100 + div(gm - 8, 6), 100) * 3, 4) + 752
  return d
}

function jdnToGregorian(jdn: number): { gy: number, gm: number, gd: number } {
  let j = 4 * jdn + 139361631
  j = j + div(div(4 * jdn + 183187720, 146097) * 3, 4) * 4 - 3908
  const i = div(mod(j, 1461), 4) * 5 + 308
  const gd = div(mod(i, 153), 5) + 1
  const gm = mod(div(i, 153), 12) + 1
  const gy = div(j, 1461) - 100100 + div(8 - gm, 6)
  return { gy, gm, gd }
}

function jalaliToJdn(jy: number, jm: number, jd: number): number {
  const r = jalCal(jy)
  return gregorianToJdn(r.gy, 3, r.march) + (jm - 1) * 31 - div(jm, 7) * (jm - 7) + jd - 1
}

/** تبدیل تاریخ میلادی (ISO یا Date) به رشته‌ی شمسی «YYYY/MM/DD» با ارقام لاتین */
export function isoToJalali(value: string | Date | null | undefined): string | null {
  if (!value) {
    return null
  }
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) {
    return null
  }
  try {
    const parts = new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      numberingSystem: 'latn',
    }).formatToParts(date)
    const part = (type: string) => parts.find(item => item.type === type)?.value ?? ''
    return `${part('year')}/${part('month')}/${part('day')}`
  }
  catch {
    return null
  }
}

/** تبدیل رشته‌ی شمسی «YYYY/MM/DD» به رشته‌ی میلادی «YYYY-MM-DD» */
export function jalaliToIso(value: string | null | undefined): string | null {
  if (!value) {
    return null
  }
  const match = /^\s*(\d{4})\/(\d{1,2})\/(\d{1,2})\s*$/.exec(String(value))
  if (!match) {
    return null
  }

  const jy = Number(match[1])
  const jm = Number(match[2])
  const jd = Number(match[3])

  if (jm < 1 || jm > 12 || jd < 1 || jd > 31) {
    return null
  }

  try {
    const { gy, gm, gd } = jdnToGregorian(jalaliToJdn(jy, jm, jd))
    if (!gy || !gm || !gd) {
      return null
    }
    return `${String(gy).padStart(4, '0')}-${String(gm).padStart(2, '0')}-${String(gd).padStart(2, '0')}`
  }
  catch {
    return null
  }
}

/* ------------------------------------------------------------------ *
 * نگاشت بین موجودیت تو در تو و پیش‌نویس فرم‌ها
 * ------------------------------------------------------------------ */

/** تبدیل پیش‌نویس الحاقیه به آیتم تو در تو */
export function addendumPayloadToNested(payload: AddendumPayload): NestedAddendum {
  return {
    addendumNumber: payload.addendumIndex ?? 1,
    addendumCode: payload.addendumCode,
    addendumType: payload.addendumType ?? 'ریالی',
    details: {
      newAmountIRR: payload.newAmountIRR,
      newAmountForeign: payload.newAmountForeign,
      currencyUnit: payload.currencyUnit,
      newContractDate: isoToJalali(payload.newContractDate),
    },
  }
}

/** تبدیل پیش‌نویس replan به آیتم تو در تو */
export function replanPayloadToNested(payload: ReplanPayload): NestedReplan {
  const isRelated = payload.relatedToAddendum === 'بله'
  return {
    isRelatedToAddendum: isRelated,
    relatedAddendumNumber: isRelated ? payload.relatedAddendumNumber : null,
    replanDate: isoToJalali(payload.replanDate),
    details: {
      hasReplan: 'بله',
      relatedToAddendum: payload.relatedToAddendum ?? 'خیر',
    },
  }
}

/** ساخت موجودیت یکپارچه‌ی قرارداد از داده‌ی سه مرحله‌ی «تعریف قرارداد» */
export function buildContractEntity(
  initial: InitialContractPayload,
  addendum: AddendumPayload | null,
  replan: ReplanPayload | null,
): ContractEntity {
  const addenda: NestedAddendum[] = []
  if (addendum && addendum.hasAddendum === 'دارد') {
    addenda.push(addendumPayloadToNested(addendum))
  }

  const replans: NestedReplan[] = []
  if (replan && replan.hasReplan === 'بله') {
    replans.push(replanPayloadToNested(replan))
  }

  return {
    contractNumber: initial.contractNumber,
    contractName: initial.contractName,
    companyName: initial.companyName,
    initialDurationMonths: initial.initialDurationMonths,
    initialDurationDays: initial.initialDurationDays,
    initialAmountIRR: initial.amountIRR,
    foreignCurrency: initial.amountForeign,
    currencyUnit: initial.currencyUnit,
    startDate: isoToJalali(initial.startDate),
    endDate: isoToJalali(initial.endDate),
    siteHandoverDate: isoToJalali(initial.handoverDate),
    addenda,
    replans,
  }
}

/** تبدیل موجودیت قرارداد به پیش‌نویس «قرارداد اولیه» (برای بازپرکردن فرم) */
export function contractToInitialPayload(contract: ContractEntity): InitialContractPayload {
  return {
    contractNumber: contract.contractNumber,
    contractName: contract.contractName ?? '',
    companyName: contract.companyName ?? '',
    initialDurationMonths: contract.initialDurationMonths ?? null,
    initialDurationDays: contract.initialDurationDays ?? null,
    amountIRR: contract.initialAmountIRR,
    amountForeign: contract.foreignCurrency,
    currencyUnit: contract.currencyUnit,
    startDate: jalaliToIso(contract.startDate),
    endDate: jalaliToIso(contract.endDate),
    handoverDate: jalaliToIso(contract.siteHandoverDate),
  }
}

/** تبدیل آیتم الحاقیه‌ی تو در تو به پیش‌نویس فرم الحاقیه */
export function contractToAddendumPayload(addendum: NestedAddendum): AddendumPayload {
  return {
    hasAddendum: 'دارد',
    addendumIndex: addendum.addendumNumber,
    addendumCode: addendum.addendumCode,
    addendumType: addendum.addendumType,
    newAmountIRR: addendum.details.newAmountIRR,
    newAmountForeign: addendum.details.newAmountForeign,
    currencyUnit: addendum.details.currencyUnit,
    newContractDate: jalaliToIso(addendum.details.newContractDate),
  }
}

/** تبدیل آیتم replan تو در تو به پیش‌نویس فرم replan */
export function contractToReplanPayload(replan: NestedReplan): ReplanPayload {
  const isRelated = replan.isRelatedToAddendum
  return {
    hasReplan: 'بله',
    relatedToAddendum: isRelated ? 'بله' : 'خیر',
    relatedAddendumNumber: isRelated ? replan.relatedAddendumNumber : null,
    replanDate: jalaliToIso(replan.replanDate),
  }
}

/** ذخیره‌ساز /mock قراردادها */
/** قالب‌بندی مدت قرارداد به فارسی (مثلاً «۵ ماه و ۲ روز») */
export function formatDurationText(
  months: number | null | undefined,
  days: number | null | undefined,
): string {
  const m = typeof months === 'number' && months > 0 ? months : 0
  const d = typeof days === 'number' && days > 0 ? days : 0
  const parts: string[] = []
  if (m > 0) {
    parts.push(`${m.toLocaleString('fa-IR')} ماه`)
  }
  if (d > 0) {
    parts.push(`${d.toLocaleString('fa-IR')} روز`)
  }
  return parts.length ? parts.join(' و ') : '-'
}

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
   * اعتبارسنجی و نرمال‌سازی ساختار نهایی قرارداد پیش از ارسال به سرور
   * (حذف مقادیر undefined و اطمینان از وجود فیلدهای الزامی و آرایه‌های تو در تو).
   */
  function normalizeContractPayload(contract: ContractEntity): ContractEntity {
    const contractNumber = typeof contract.contractNumber === 'string'
      ? contract.contractNumber.trim()
      : ''

    if (!contractNumber) {
      throw new Error('شماره قرارداد برای ثبت نهایی الزامی است.')
    }

    const contractName = typeof contract.contractName === 'string'
      ? contract.contractName.trim()
      : ''

    if (!contractName) {
      throw new Error('نام قرارداد برای ثبت نهایی الزامی است.')
    }

    const companyName = typeof contract.companyName === 'string'
      ? contract.companyName.trim()
      : ''

    if (!companyName) {
      throw new Error('نام شرکت برای ثبت نهایی الزامی است.')
    }

    const months = typeof contract.initialDurationMonths === 'number' && Number.isInteger(contract.initialDurationMonths) && contract.initialDurationMonths >= 0
      ? contract.initialDurationMonths
      : null
    const days = typeof contract.initialDurationDays === 'number' && Number.isInteger(contract.initialDurationDays) && contract.initialDurationDays >= 0
      ? contract.initialDurationDays
      : null

    if ((months ?? 0) <= 0 && (days ?? 0) <= 0) {
      throw new Error('مدت اولیه قرارداد (ماه یا روز) باید بزرگ‌تر از صفر باشد.')
    }

    const payload: ContractEntity = {
      contractNumber,
      contractName,
      companyName,
      initialDurationMonths: months,
      initialDurationDays: days,
      initialAmountIRR: typeof contract.initialAmountIRR === 'number' && Number.isFinite(contract.initialAmountIRR)
        ? contract.initialAmountIRR
        : 0,
      foreignCurrency: typeof contract.foreignCurrency === 'number' && Number.isFinite(contract.foreignCurrency)
        ? contract.foreignCurrency
        : null,
      currencyUnit: contract.currencyUnit ?? null,
      startDate: contract.startDate ?? '',
      endDate: contract.endDate ?? '',
      siteHandoverDate: contract.siteHandoverDate ?? '',
      addenda: Array.isArray(contract.addenda) ? contract.addenda : [],
      replans: Array.isArray(contract.replans) ? contract.replans : [],
    }

    if (typeof contract.createdAt === 'string' && contract.createdAt) {
      payload.createdAt = contract.createdAt
    }
    if (typeof contract.updatedAt === 'string' && contract.updatedAt) {
      payload.updatedAt = contract.updatedAt
    }

    return payload
  }

  /**
   * ثبت یا به‌روزرسانی قرارداد (تو در تو) از طریق FastAPI.
   */
  async function saveContract(contract: ContractEntity) {
    const body = normalizeContractPayload(contract)
    return await $fetch<{ ok?: boolean, contractNumber: string }>(
      '/api/v1/contracts',
      { method: 'POST', body },
    )
  }

  /**
   * به‌روزرسانی قرارداد موجود از طریق PUT /api/v1/contracts/{contractNumber}
   */
  async function updateContract(contractNumber: string, contract: ContractEntity) {
    const body = normalizeContractPayload(contract)
    return await $fetch<{ ok?: boolean, contractNumber: string }>(
      `/api/v1/contracts/${encodeURIComponent(contractNumber)}`,
      { method: 'PUT', body },
    )
  }

  /** خواندن فهرست قراردادهای تو در تو از FastAPI */
  async function listContracts(): Promise<ContractEntity[]> {
    const data = await $fetch<ContractEntity[] | { items?: ContractEntity[], contracts?: ContractEntity[] } | null>('/api/v1/contracts')
    if (Array.isArray(data)) {
      return data
    }
    if (data && Array.isArray(data.contracts)) {
      return data.contracts
    }
    if (data && Array.isArray(data.items)) {
      return data.items
    }
    return []
  }

  /** حذف یک قرارداد (به‌همراه الحاقیه‌ها و replanهای تو در تو) از طریق FastAPI */
  async function deleteContract(contractNumber: string) {
    return await $fetch<{ ok?: boolean, deleted?: boolean }>(
      `/api/v1/contracts/${encodeURIComponent(contractNumber)}`,
      { method: 'DELETE' },
    )
  }

  /** دریافت فهرست واحدهای ارز از FastAPI */
  async function listCurrencyUnits(): Promise<string[]> {
    try {
      const data = await $fetch<string[] | { items?: string[] } | null>('/api/v1/lookups/currencies')
      if (Array.isArray(data) && data.length) {
        return data
      }
      if (data && !Array.isArray(data) && Array.isArray(data.items) && data.items.length) {
        return data.items
      }
    }
    catch {
      // fallback to default constants if lookup endpoint is unavailable
    }
    return [...CURRENCY_UNITS]
  }

  /** دریافت فهرست انواع الحاقیه از FastAPI */
  async function listAddendumTypes(): Promise<string[]> {
    try {
      const data = await $fetch<string[] | { items?: string[] } | null>('/api/v1/lookups/addendum-types')
      if (Array.isArray(data) && data.length) {
        return data
      }
      if (data && !Array.isArray(data) && Array.isArray(data.items) && data.items.length) {
        return data.items
      }
    }
    catch {
      // fallback to default constants if lookup endpoint is unavailable
    }
    return [...ADDENDUM_TYPES]
  }

  /** دانلود فایل نمونه اکسل قراردادها */
  async function downloadImportTemplate(): Promise<Blob> {
    return await $fetch<Blob>('/api/v1/contracts/import-template', {
      responseType: 'blob',
    })
  }

  /** ورود گروهی قراردادها از طریق فایل اکسل */
  async function importContractsExcel(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    return await $fetch<{
      ok: boolean
      imported_count: number
      contracts: Array<{ contractNumber: string }>
    }>('/api/v1/contracts/import-excel', {
      method: 'POST',
      body: formData,
    })
  }

  /** پیش‌نمایش و اعتبارسنجی فایل اکسل قراردادها */
  async function previewContractsExcel(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    return await $fetch<{
      ok: boolean
      total_rows: number
      columns: string[]
      head_rows: Array<Record<string, unknown>>
      tail_rows: Array<Record<string, unknown>>
      omitted_count: number
    }>('/api/v1/contracts/preview-excel', {
      method: 'POST',
      body: formData,
    })
  }

  /** دانلود فایل نمونه اکسل گزارش مالی */
  async function downloadFinancialTemplate(): Promise<Blob> {
    return await $fetch<Blob>('/api/v1/financial-reports/import-template', {
      responseType: 'blob',
    })
  }

  /** پیش‌نمایش و اعتبارسنجی فایل اکسل گزارش مالی */
  async function previewFinancialExcel(file: File, reportDate: string) {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('report_date', reportDate)
    return await $fetch<{
      ok: boolean
      total_rows: number
      columns: string[]
      head_rows: Array<Record<string, unknown>>
      tail_rows: Array<Record<string, unknown>>
      omitted_count: number
    }>('/api/v1/financial-reports/preview-excel', {
      method: 'POST',
      body: formData,
    })
  }

  /** ثبت نهایی گزارش مالی از فایل اکسل */
  async function importFinancialExcel(file: File, reportDate: string) {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('report_date', reportDate)
    return await $fetch<{ ok: boolean, imported_count: number }>(
      '/api/v1/financial-reports/import-excel',
      { method: 'POST', body: formData },
    )
  }

  /** دریافت فهرست گزارش‌های مالی */
  async function listFinancialReports(): Promise<Array<Record<string, unknown>>> {
    const data = await $fetch<Array<Record<string, unknown>> | null>('/api/v1/financial-reports')
    return Array.isArray(data) ? data : []
  }

  return {
    save,
    list,
    saveContract,
    updateContract,
    listContracts,
    deleteContract,
    listCurrencyUnits,
    listAddendumTypes,
    downloadImportTemplate,
    previewContractsExcel,
    importContractsExcel,
    downloadFinancialTemplate,
    previewFinancialExcel,
    importFinancialExcel,
    listFinancialReports,
  }
}
