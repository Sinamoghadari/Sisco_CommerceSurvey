import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

/**
 * حذف موقت (mock) یک قرارداد تو در تو از contract.json.
 * شماره قرارداد در بدنه‌ی درخواست (contractNumber) خوانده می‌شود؛
 * الحاقیه‌ها و replanهای تو در تو به‌طور خودکار با کل رکورد حذف می‌شوند.
 *
 * این بخش فقط برای توسعه‌ی فرانت‌اند است و بخشی از معماری بک‌اند نیست.
 */

const DATA_DIR = join(process.cwd(), 'server', 'api', 'Sisco_Projects')
const FILE = join(DATA_DIR, 'contract.json')

export default defineEventHandler(async (event) => {
  const body = await readBody(event)
  const contractNumber = body && typeof body === 'object' && typeof (body as Record<string, unknown>).contractNumber === 'string'
    ? String((body as Record<string, unknown>).contractNumber).trim()
    : ''

  if (!contractNumber) {
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'شماره قرارداد الزامی است.',
    })
  }

  if (!existsSync(FILE)) {
    return { ok: true, deleted: false }
  }

  let contracts: Array<Record<string, unknown>> = []
  try {
    const parsed = JSON.parse(readFileSync(FILE, 'utf8'))
    if (Array.isArray(parsed)) {
      contracts = parsed.filter(item => Boolean(item) && typeof item === 'object')
    }
  }
  catch {
    contracts = []
  }

  const remaining = contracts.filter(item => item.contractNumber !== contractNumber)
  const deleted = remaining.length !== contracts.length

  mkdirSync(DATA_DIR, { recursive: true })
  writeFileSync(FILE, JSON.stringify(remaining, null, 2), 'utf8')

  return { ok: true, deleted }
})
