import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

/**
 * ذخیره‌ساز موقت (mock) قراردادهای تو در تو.
 * موجودیت ریشه «قرارداد» است و الحاقیه‌ها و replanها در آرایه‌های addenda و replans
 * داخل همان شیء نگهداری می‌شوند. اگر قراردادی با همان contractNumber موجود باشد،
 * جای آن به‌روزرسانی می‌شود (createdAt حفظ و updatedAt به‌روز می‌شود).
 *
 * این بخش فقط برای توسعه‌ی فرانت‌اند است و بخشی از معماری بک‌اند نیست.
 */

const DATA_DIR = join(process.cwd(), 'server', 'api', 'Sisco_Projects')
const FILE = join(DATA_DIR, 'contract.json')

interface ContractRecord {
  contractNumber?: unknown
  initialAmountIRR?: unknown
  foreignCurrency?: unknown
  currencyUnit?: unknown
  startDate?: unknown
  endDate?: unknown
  siteHandoverDate?: unknown
  addenda?: unknown
  replans?: unknown
  createdAt?: unknown
  updatedAt?: unknown
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value)
}

function readContracts(): ContractRecord[] {
  if (!existsSync(FILE)) {
    return []
  }

  try {
    const parsed = JSON.parse(readFileSync(FILE, 'utf8'))
    return Array.isArray(parsed) ? parsed.filter(isRecord) : []
  }
  catch {
    return []
  }
}

function normalise(body: Record<string, unknown>): ContractRecord {
  const contractNumber = typeof body.contractNumber === 'string'
    ? body.contractNumber.trim()
    : ''
  const contractName = typeof body.contractName === 'string'
    ? body.contractName.trim()
    : ''

  return {
    ...body,
    contractNumber,
    contractName,
    initialAmountIRR: body.initialAmountIRR ?? null,
    foreignCurrency: body.foreignCurrency ?? null,
    currencyUnit: body.currencyUnit ?? null,
    startDate: body.startDate ?? null,
    endDate: body.endDate ?? null,
    siteHandoverDate: body.siteHandoverDate ?? null,
    addenda: Array.isArray(body.addenda) ? body.addenda : [],
    replans: Array.isArray(body.replans) ? body.replans : [],
  }
}

export default defineEventHandler(async (event) => {
  const body = await readBody(event)

  if (!isRecord(body)) {
    console.error('[Sisco_Projects] POST /api/Sisco_Projects/contract — invalid body:', typeof body)
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'بدنه درخواست نامعتبر است.',
    })
  }

  const contractNumber = typeof body.contractNumber === 'string'
    ? body.contractNumber.trim()
    : ''

  if (!contractNumber) {
    console.error('[Sisco_Projects] POST /api/Sisco_Projects/contract — missing contractNumber')
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'شماره قرارداد الزامی است.',
    })
  }

  try {
    mkdirSync(DATA_DIR, { recursive: true })

    const contracts = readContracts()
    const now = new Date().toISOString()
    const index = contracts.findIndex(item => item.contractNumber === contractNumber)
    const existing = index >= 0 ? contracts[index] : null

    const record: ContractRecord = {
      ...(existing ?? {}),
      ...normalise(body),
      createdAt: typeof existing?.createdAt === 'string' ? existing.createdAt : now,
      updatedAt: now,
    }

    if (index >= 0) {
      contracts[index] = record
    }
    else {
      contracts.push(record)
    }

    writeFileSync(FILE, JSON.stringify(contracts, null, 2), 'utf8')
  }
  catch (err) {
    console.error('[Sisco_Projects] POST /api/Sisco_Projects/contract — persistence failed:', err)
    throw createError({
      statusCode: 500,
      statusMessage: 'Internal Server Error',
      message: 'خطا در ذخیره‌سازی اطلاعات قرارداد رخ داد.',
    })
  }

  return { ok: true, contractNumber }
})
