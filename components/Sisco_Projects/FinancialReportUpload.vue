<script setup lang="ts">
import { onMounted, ref } from 'vue'
import JalaliDateInput from '~/components/Sisco_Projects/JalaliDateInput.vue'
import { SECONDARY_BUTTON, YES_BUTTON } from '~/composables/Sisco_Projects/useButtonStyles'
import { isoToJalali, toIsoDate, useContractStore } from '~/composables/Sisco_Projects/useContractStore'

interface RowError {
  row: number
  column?: string | null
  message: string
}

const store = useContractStore()

const fileInputRef = ref<HTMLInputElement | null>(null)
const reportDate = ref<Date | null>(null)
const selectedFile = ref<File | null>(null)
const previewing = ref(false)
const uploading = ref(false)
const downloading = ref(false)

const successMessage = ref('')
const errorMessage = ref('')
const missingColumns = ref<string[]>([])
const rowErrors = ref<RowError[]>([])

const preview = ref<{
  total_rows: number
  columns: string[]
  head_rows: Array<Record<string, unknown>>
  tail_rows: Array<Record<string, unknown>>
  omitted_count: number
} | null>(null)

const reports = ref<Array<Record<string, unknown>>>([])

function clearFeedback() {
  successMessage.value = ''
  errorMessage.value = ''
  missingColumns.value = []
  rowErrors.value = []
  preview.value = null
}

async function loadReports() {
  try {
    reports.value = await store.listFinancialReports()
  }
  catch {
    reports.value = []
  }
}

async function handleDownloadTemplate() {
  clearFeedback()
  downloading.value = true
  try {
    const blob = await store.downloadFinancialTemplate()
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'نمونه_گزارش_مالی_پروژه_ها.xlsx'
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(url)
  }
  catch (err: unknown) {
    const fetchErr = err as { data?: { detail?: string }, message?: string }
    errorMessage.value = fetchErr?.data?.detail ?? fetchErr?.message ?? 'خطا در دانلود فایل نمونه.'
  }
  finally {
    downloading.value = false
  }
}

async function onFileChange(event: Event) {
  clearFeedback()
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  if (!file) {
    selectedFile.value = null
    return
  }
  const lower = file.name.toLowerCase()
  if (!lower.endsWith('.xlsx') && !lower.endsWith('.xls')) {
    errorMessage.value = 'فایل انتخاب‌شده باید با فرمت اکسل (.xlsx یا .xls) باشد.'
    selectedFile.value = null
    input.value = ''
    return
  }
  const reportDateShamsi = isoToJalali(toIsoDate(reportDate.value))
  if (!reportDateShamsi) {
    errorMessage.value = 'لطفاً ابتدا تاریخ گزارش را مشخص کنید.'
    selectedFile.value = null
    input.value = ''
    return
  }

  selectedFile.value = file
  previewing.value = true
  try {
    preview.value = await store.previewFinancialExcel(file, reportDateShamsi)
  }
  catch (err: unknown) {
    const fetchErr = err as {
      data?: {
        detail?: string | {
          message?: string
          missing_columns?: string[]
          errors?: RowError[]
        }
      }
      message?: string
    }
    const detail = fetchErr?.data?.detail
    if (typeof detail === 'string') {
      errorMessage.value = detail
    }
    else if (detail && typeof detail === 'object') {
      errorMessage.value = detail.message ?? 'خطا در اعتبارسنجی فایل اکسل.'
      missingColumns.value = Array.isArray(detail.missing_columns) ? detail.missing_columns : []
      rowErrors.value = Array.isArray(detail.errors) ? detail.errors : []
    }
    else {
      errorMessage.value = fetchErr?.message ?? 'خطا در بررسی فایل اکسل.'
    }
  }
  finally {
    previewing.value = false
  }
}

async function handleSubmit() {
  if (uploading.value || !selectedFile.value || !preview.value) {
    return
  }
  const reportDateShamsi = isoToJalali(toIsoDate(reportDate.value))
  if (!reportDateShamsi) {
    errorMessage.value = 'لطفاً ابتدا تاریخ گزارش را مشخص کنید.'
    return
  }
  uploading.value = true
  errorMessage.value = ''
  try {
    const res = await store.importFinancialExcel(selectedFile.value, reportDateShamsi)
    successMessage.value = `${res.imported_count.toLocaleString('fa-IR')} ردیف گزارش مالی با موفقیت ثبت شد.`
    selectedFile.value = null
    preview.value = null
    reportDate.value = null
    if (fileInputRef.value) {
      fileInputRef.value.value = ''
    }
    await loadReports()
  }
  catch (err: unknown) {
    const fetchErr = err as { data?: { detail?: string | { message?: string } }, message?: string }
    const detail = fetchErr?.data?.detail
    errorMessage.value = typeof detail === 'string'
      ? detail
      : (detail?.message ?? fetchErr?.message ?? 'خطا در ثبت نهایی گزارش مالی.')
  }
  finally {
    uploading.value = false
  }
}

onMounted(() => {
  loadReports()
})
</script>

<template>
  <section aria-labelledby="sisco-financial-upload-title" class="space-y-5">
    <div class="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-2">
          <Icon name="lucide:file-spreadsheet" class="h-5 w-5 text-slate-700 dark:text-slate-300" aria-hidden="true" />
          <h2 id="sisco-financial-upload-title" class="text-base font-bold text-slate-900 dark:text-slate-100">
            بارگذاری اکسل گزارش مالی پروژه‌ها
          </h2>
        </div>

        <button
          type="button"
          :class="SECONDARY_BUTTON"
          :disabled="downloading"
          @click="handleDownloadTemplate"
        >
          <Icon name="lucide:download" class="h-4 w-4" aria-hidden="true" />
          <span>{{ downloading ? 'در حال دانلود...' : 'دانلود نمونه فرم گزارش مالی' }}</span>
        </button>
      </div>

      <div class="mb-4 max-w-xs">
        <JalaliDateInput
          id="sisco-financial-report-date"
          v-model="reportDate"
          label="تاریخ گزارش"
          required
          placeholder="۱۴۰۵/۱۰/۰۸"
        />
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <label class="sr-only" for="sisco-financial-file-input">انتخاب فایل اکسل گزارش مالی</label>
        <input
          id="sisco-financial-file-input"
          ref="fileInputRef"
          type="file"
          accept=".xlsx,.xls"
          class="block w-full max-w-md cursor-pointer rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-700 file:ml-3 file:rounded-md file:border-0 file:bg-slate-800 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
          @change="onFileChange"
        >

        <button
          type="button"
          :class="YES_BUTTON"
          :disabled="uploading || previewing || !preview"
          @click="handleSubmit"
        >
          <Icon v-if="uploading || previewing" name="lucide:loader-2" class="h-4 w-4 animate-spin" aria-hidden="true" />
          <Icon v-else name="lucide:send" class="h-4 w-4" aria-hidden="true" />
          <span>{{ previewing ? 'در حال بررسی...' : uploading ? 'در حال ثبت...' : 'ارسال اطلاعات' }}</span>
        </button>
      </div>

      <div
        v-if="successMessage"
        role="status"
        class="mt-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/30 dark:text-emerald-200"
      >
        <Icon name="lucide:check-circle-2" class="h-4 w-4 flex-shrink-0" aria-hidden="true" />
        <span>{{ successMessage }}</span>
      </div>

      <div
        v-if="errorMessage"
        role="alert"
        class="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-800/60 dark:bg-red-950/30 dark:text-red-200"
      >
        <div class="flex items-center gap-2 font-bold">
          <Icon name="lucide:alert-circle" class="h-4 w-4 flex-shrink-0" aria-hidden="true" />
          <span>{{ errorMessage }}</span>
        </div>
        <div v-if="missingColumns.length" class="mt-2 text-xs">
          <span class="font-semibold">ستون‌های جاافتاده:</span> {{ missingColumns.join('، ') }}
        </div>
        <ul v-if="rowErrors.length" class="mt-2 max-h-56 list-disc space-y-1 overflow-y-auto pr-5 text-xs">
          <li v-for="(item, idx) in rowErrors" :key="idx">
            <span class="font-semibold">سطر {{ item.row }}</span>
            <span v-if="item.column"> (ستون «{{ item.column }}»)</span>:
            {{ item.message }}
          </li>
        </ul>
      </div>

      <!-- جدول پیش‌نمایش ۳ سطر اول و ۳ سطر آخر -->
      <div v-if="preview" class="mt-4 overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700">
        <div class="bg-slate-100 px-3 py-2 text-xs font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-200">
          پیش‌نمایش فایل اکسل (تعداد کل سطرها: {{ preview.total_rows.toLocaleString('fa-IR') }})
        </div>
        <table class="min-w-full divide-y divide-slate-200 text-right text-xs dark:divide-slate-700">
          <thead class="bg-slate-50 dark:bg-slate-800/60">
            <tr>
              <th v-for="col in preview.columns" :key="col" class="whitespace-nowrap px-3 py-2 font-bold text-slate-700 dark:text-slate-300">
                {{ col }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-200 dark:divide-slate-800">
            <tr v-for="(r, i) in preview.head_rows" :key="`fh-${i}`">
              <td v-for="col in preview.columns" :key="col" class="whitespace-nowrap px-3 py-2">
                {{ r[col] ?? '-' }}
              </td>
            </tr>
            <tr v-if="preview.omitted_count > 0" class="bg-slate-50 text-center text-slate-500 dark:bg-slate-800/40">
              <td :colspan="preview.columns.length" class="px-3 py-2 font-medium">
                ... [{{ preview.omitted_count.toLocaleString('fa-IR') }} سطر میانی] ...
              </td>
            </tr>
            <tr v-for="(r, i) in preview.tail_rows" :key="`ft-${i}`">
              <td v-for="col in preview.columns" :key="col" class="whitespace-nowrap px-3 py-2">
                {{ r[col] ?? '-' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- جدول گزارش‌های مالی ثبت‌شده -->
    <div v-if="reports.length" class="overflow-x-auto rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <h3 class="mb-3 text-sm font-bold text-slate-800 dark:text-slate-200">
        گزارش‌های مالی ثبت‌شده ({{ reports.length.toLocaleString('fa-IR') }})
      </h3>
      <table class="min-w-full divide-y divide-slate-200 text-right text-xs dark:divide-slate-700">
        <thead class="bg-slate-50 dark:bg-slate-800/60">
          <tr>
            <th class="px-3 py-2 font-bold">تاریخ گزارش</th>
            <th class="px-3 py-2 font-bold">شماره قرارداد</th>
            <th class="px-3 py-2 font-bold">وضعیت قرارداد</th>
            <th class="px-3 py-2 font-bold">مبلغ پیش پرداخت</th>
            <th class="px-3 py-2 font-bold">آخرین مبلغ پرداخت شده</th>
            <th class="px-3 py-2 font-bold">درصد پیشرفت</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-200 dark:divide-slate-800">
          <tr v-for="(rep, idx) in reports" :key="idx">
            <td class="px-3 py-2">{{ rep['تاریخ گزارش'] }}</td>
            <td class="px-3 py-2">{{ rep['شماره قرارداد'] }}</td>
            <td class="px-3 py-2">{{ rep['وضعیت قرارداد'] }}</td>
            <td class="px-3 py-2">{{ rep['مبلغ پیش پرداخت'] }}</td>
            <td class="px-3 py-2">{{ rep['آخرین مبلغ پرداخت شده'] }}</td>
            <td class="px-3 py-2">{{ rep['درصد پیشرفت کار مطابق آخرین صورت وضعیت تایید شده'] ?? '-' }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
