import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

/**
 * ذخیره‌ساز موقت (mock) قراردادها.
 * هر درخواست POST رکورد را به آرایه‌ی فایل JSON مربوطه اضافه می‌کند.
 * این بخش فقط برای توسعه‌ی فرانت‌اند است و بخشی از معماری بک‌اند نیست.
 */

const DATA_DIR = join(process.cwd(), 'server', 'api', 'Sisco_Projects')
const ALLOWED_TYPES = new Set(['initial_contract', 'addendum', 'replan'])

export default defineEventHandler(async (event) => {
  const type = getRouterParam(event, 'type')

  if (!type || !ALLOWED_TYPES.has(type)) {
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'نوع درخواست نامعتبر است.',
    })
  }

  const body = await readBody(event)
  if (!body || typeof body !== 'object') {
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'بدنه درخواست نامعتبر است.',
    })
  }

  mkdirSync(DATA_DIR, { recursive: true })
  const file = join(DATA_DIR, `${type}.json`)

  let records: unknown[] = []
  if (existsSync(file)) {
    try {
      const parsed = JSON.parse(readFileSync(file, 'utf8'))
      if (Array.isArray(parsed)) {
        records = parsed
      }
    }
    catch {
      records = []
    }
  }

  records.push({ ...body, submittedAt: new Date().toISOString() })
  writeFileSync(file, JSON.stringify(records, null, 2), 'utf8')

  return { ok: true }
})
