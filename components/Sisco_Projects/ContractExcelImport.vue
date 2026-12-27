<script setup lang="ts">
import { ref } from 'vue'
import { PRIMARY_BUTTON, SECONDARY_BUTTON } from '~/composables/Sisco_Projects/useButtonStyles'
import { useContractStore } from '~/composables/Sisco_Projects/useContractStore'

interface RowValidationError {
  row: number
  column?: string | null
  message: string
  value?: string | null
}

const emit = defineEmits<{
  (e: 'imported', count: number): void
}>()

const store = useContractStore()

const fileInputRef = ref<HTMLInputElement | null>(null)
const selectedFile = ref<File | null>(null)
const uploading = ref(false)
const downloading = ref(false)

const successMessage = ref('')
const errorMessage = ref('')
const missingColumns = ref<string[]>([])
const unexpectedColumns = ref<string[]>([])
const rowErrors = ref<RowValidationError[]>([])

function clearFeedback() {
  successMessage.value = ''
  errorMessage.value = ''
  missingColumns.value = []
  unexpectedColumns.value = []
  rowErrors.value = []
}

function onFileChange(event: Event) {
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

  selectedFile.value = file
}

async function handleDownloadTemplate() {
  clearFeedback()
  downloading.value = true
  try {
    const blob = await store.downloadImportTemplate()
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'نمونه_فرم_قراردادها.xlsx'
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(url)
  }
  catch (err: unknown) {
    const fetchErr = err as { data?: { detail?: string }, message?: string }
    errorMessage.value = fetchErr?.data?.detail ?? fetchErr?.message ?? 'خطا در دانلود فایل نمونه اکسل.'
  }
  finally {
    downloading.value = false
  }
}

async function handleUpload() {
  if (uploading.value) {
    return
  }
  clearFeedback()

  if (!selectedFile.value) {
    errorMessage.value = 'لطفاً ابتدا یک فایل اکسل انتخاب کنید.'
    return
  }

  uploading.value = true
  try {
    const res = await store.importContractsExcel(selectedFile.value)
    successMessage.value = `${res.imported_count.toLocaleString('fa-IR')} قرارداد با موفقیت از فایل اکسل وارد شد.`
    selectedFile.value = null
    if (fileInputRef.value) {
      fileInputRef.value.value = ''
    }
    emit('imported', res.imported_count)
  }
  catch (err: unknown) {
    const fetchErr = err as {
      data?: {
        detail?: string | {
          message?: string
          missing_columns?: string[]
          unexpected_columns?: string[]
          errors?: RowValidationError[]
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
      unexpectedColumns.value = Array.isArray(detail.unexpected_columns) ? detail.unexpected_columns : []
      rowErrors.value = Array.isArray(detail.errors) ? detail.errors : []
    }
    else {
      errorMessage.value = fetchErr?.message ?? 'خطا در ارسال فایل اکسل رخ داد.'
    }
  }
  finally {
    uploading.value = false
  }
}
</script>

<template>
  <section
    aria-labelledby="sisco-excel-import-title"
    class="mt-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
  >
    <div class="w-full p-4 my-3 bg-purple-700 text-white font-bold text-center rounded">--- DEBUG: EXCEL COMPONENT MOUNTED SUCCESSFULLY ---</div>
    <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-2">
        <Icon name="lucide:file-spreadsheet" class="h-5 w-5 text-slate-700 dark:text-slate-300" aria-hidden="true" />
        <h3 id="sisco-excel-import-title" class="text-base font-bold text-slate-900 dark:text-slate-100">
          ورود گروهی قراردادها از فایل اکسل
        </h3>
      </div>

      <button
        type="button"
        :class="SECONDARY_BUTTON"
        :disabled="downloading"
        @click="handleDownloadTemplate"
      >
        <Icon name="lucide:download" class="h-4 w-4" aria-hidden="true" />
        <span>{{ downloading ? 'در حال دانلود...' : 'دانلود نمونه فرم قراردادها' }}</span>
      </button>
    </div>

    <!-- هشدار ساختار فایل اکسل -->
    <div
      role="note"
      class="mb-4 rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-xs leading-6 text-amber-900 dark:border-amber-800/60 dark:bg-amber-950/30 dark:text-amber-200"
    >
      <p class="mb-1 font-bold">
        نکات مهم پیش از بارگذاری فایل اکسل:
      </p>
      <ul class="list-disc space-y-0.5 pr-5">
        <li>فایل آپلودشده باید با فرمت اکسل (<code>.xlsx</code> یا <code>.xls</code>) باشد.</li>
        <li>نام و ترتیب ستون‌ها باید دقیقاً مطابق فایل نمونه باشد؛ هیچ ستونی نباید اضافه، حذف، تغییر نام یا جابه‌جا شود.</li>
        <li>هر سطر باید حداقل یک مبلغ قرارداد معتبر بزرگ‌تر از صفر داشته باشد.</li>
        <li>شماره قرارداد باید در کل سیستم (و درون فایل) یکتا باشد.</li>
      </ul>
    </div>

    <div class="flex flex-wrap items-center gap-3">
      <label class="sr-only" for="sisco-excel-file-input">انتخاب فایل اکسل قراردادها</label>
      <input
        id="sisco-excel-file-input"
        ref="fileInputRef"
        type="file"
        accept=".xlsx,.xls"
        class="block w-full max-w-md cursor-pointer rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-700 file:ml-3 file:rounded-md file:border-0 file:bg-slate-800 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
        @change="onFileChange"
      >

      <button
        type="button"
        :class="PRIMARY_BUTTON"
        :disabled="uploading || !selectedFile"
        @click="handleUpload"
      >
        <Icon v-if="uploading" name="lucide:loader-2" class="h-4 w-4 animate-spin" aria-hidden="true" />
        <Icon v-else name="lucide:upload" class="h-4 w-4" aria-hidden="true" />
        <span>{{ uploading ? 'در حال بررسی و ثبت...' : 'ورود اطلاعات از اکسل' }}</span>
      </button>
    </div>

    <!-- پیام موفقیت -->
    <div
      v-if="successMessage"
      role="status"
      class="mt-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/30 dark:text-emerald-200"
    >
      <Icon name="lucide:check-circle-2" class="h-4 w-4 flex-shrink-0" aria-hidden="true" />
      <span>{{ successMessage }}</span>
    </div>

    <!-- پیام خطا و جزئیات سطرها -->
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
        <span class="font-semibold">ستون‌های جاافتاده:</span>
        {{ missingColumns.join('، ') }}
      </div>

      <div v-if="unexpectedColumns.length" class="mt-1 text-xs">
        <span class="font-semibold">ستون‌های اضافی/نامعتبر:</span>
        {{ unexpectedColumns.join('، ') }}
      </div>

      <ul v-if="rowErrors.length" class="mt-2 max-h-56 list-disc space-y-1 overflow-y-auto pr-5 text-xs">
        <li v-for="(item, idx) in rowErrors" :key="idx">
          <span class="font-semibold">سطر {{ item.row }}</span>
          <span v-if="item.column"> (ستون «{{ item.column }}»)</span>:
          {{ item.message }}
        </li>
      </ul>
    </div>
  </section>
</template>
