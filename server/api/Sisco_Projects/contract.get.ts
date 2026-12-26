import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

const FILE = join(process.cwd(), 'server', 'api', 'Sisco_Projects', 'contract.json')

export default defineEventHandler(() => {
  if (!existsSync(FILE)) {
    return []
  }

  try {
    const raw = readFileSync(FILE, 'utf8').trim()
    if (!raw) {
      return []
    }
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  }
  catch {
    return []
  }
})
