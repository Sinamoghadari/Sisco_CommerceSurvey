import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

/** خواندن رکوردهای ذخیره‌شده در فایل JSON مربوط به هر نوع */

const DATA_DIR = join(process.cwd(), 'server', 'api', 'Sisco_Projects')
const ALLOWED_TYPES = new Set(['initial_contract', 'addendum', 'replan', 'contract'])

export default defineEventHandler((event) => {
  const type = getRouterParam(event, 'type')

  if (!type || !ALLOWED_TYPES.has(type)) {
    throw createError({
      statusCode: 400,
      statusMessage: 'Bad Request',
      message: 'نوع درخواست نامعتبر است.',
    })
  }

  const file = join(DATA_DIR, `${type}.json`)
  if (!existsSync(file)) {
    return []
  }

  try {
    const parsed = JSON.parse(readFileSync(file, 'utf8'))
    return Array.isArray(parsed) ? parsed : []
  }
  catch {
    return []
  }
})
