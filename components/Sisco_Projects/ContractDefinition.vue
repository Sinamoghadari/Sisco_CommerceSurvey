<script setup lang="ts">
import { computed, nextTick, reactive, ref } from 'vue'
import Swal from 'sweetalert2'
import AddendumForm from '~/components/Sisco_Projects/AddendumForm.vue'
import ContractConfirmationModal from '~/components/Sisco_Projects/ContractConfirmationModal.vue'
import ContractSubTabs from '~/components/Sisco_Projects/ContractSubTabs.vue'
import ContractSummaryTable from '~/components/Sisco_Projects/ContractSummaryTable.vue'
import InitialContractForm from '~/components/Sisco_Projects/InitialContractForm.vue'
import ReplanForm from '~/components/Sisco_Projects/ReplanForm.vue'
import { PRIMARY_BUTTON } from '~/composables/Sisco_Projects/useButtonStyles'
import {
  buildContractEntity,
  useContractStore,
  type AddendumPayload,
  type InitialContractPayload,
  type NestedAddendum,
  type NestedReplan,
  type ReplanPayload,
} from '~/composables/Sisco_Projects/useContractStore'

type Step = 'initial' | 'addendum' | 'replan'

const STEP_ORDER: Step[] = ['initial', 'addendum', 'replan']

/**
 * بخش «تعریف قرارداد» با گردش کار ترتیبی:
 * قرارداد اولیه → الحاقیه → replan.
 * هر مرحله فقط داده را در حافظه‌ی کلاینت نگهداری می‌کند؛
 * ذخیره‌سازی JSON فقط در step نهایی و پس از تأیید انجام می‌شود.
 */
const store = useContractStore()

const activeSubTab = ref<Step>('initial')
const isFinalConfirmOpen = ref(false)
interface ExcelRowValidationError {
  row: number
  column?: string | null
  message: string
  value?: string | null
}

const excelFileInputRef = ref<HTMLInputElement | null>(null)
const excelSelectedFile = ref<File | null>(null)
const excelUploading = ref(false)
const excelDownloading = ref(false)
const excelSuccessMessage = ref('')
const excelErrorMessage = ref('')
const excelMissingColumns = ref<string[]>([])
const excelUnexpectedColumns = ref<string[]>([])
const excelRowErrors = ref<ExcelRowValidationError[]>([])

function clearExcelFeedback() {
  excelSuccessMessage.value = ''
  excelErrorMessage.value = ''
  excelMissingColumns.value = []
  excelUnexpectedColumns.value = []
  excelRowErrors.value = []
}

function onExcelFileChange(event: Event) {
  clearExcelFeedback()
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  if (!file) {
    excelSelectedFile.value = null
    return
  }
  const lower = file.name.toLowerCase()
  if (!lower.endsWith('.xlsx') && !lower.endsWith('.xls')) {
    excelErrorMessage.value = 'فایل انتخاب‌شده باید با فرمت اکسل (.xlsx یا .xls) باشد.'
    excelSelectedFile.value = null
    input.value = ''
    return
  }
  excelSelectedFile.value = file
}

async function handleDownloadExcelTemplate() {
  clearExcelFeedback()
  excelDownloading.value = true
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
    excelErrorMessage.value = fetchErr?.data?.detail ?? fetchErr?.message ?? 'خطا در دانلود فایل نمونه اکسل.'
  }
  finally {
    excelDownloading.value = false
  }
}

async function handleUploadExcel() {
  if (excelUploading.value) {
    return
  }
  clearExcelFeedback()
  if (!excelSelectedFile.value) {
    excelErrorMessage.value = 'لطفاً ابتدا یک فایل اکسل انتخاب کنید.'
    return
  }
  excelUploading.value = true
  try {
    const res = await store.importContractsExcel(excelSelectedFile.value)
    excelSuccessMessage.value = `${res.imported_count.toLocaleString('fa-IR')} قرارداد با موفقیت از فایل اکسل وارد شد.`
    excelSelectedFile.value = null
    if (excelFileInputRef.value) {
      excelFileInputRef.value.value = ''
    }
  }
  catch (err: unknown) {
    const fetchErr = err as {
      data?: {
        detail?: string | {
          message?: string
          missing_columns?: string[]
          unexpected_columns?: string[]
          errors?: ExcelRowValidationError[]
        }
      }
      message?: string
    }
    const detail = fetchErr?.data?.detail
    if (typeof detail === 'string') {
      excelErrorMessage.value = detail
    }
    else if (detail && typeof detail === 'object') {
      excelErrorMessage.value = detail.message ?? 'خطا در اعتبارسنجی فایل اکسل.'
      excelMissingColumns.value = Array.isArray(detail.missing_columns) ? detail.missing_columns : []
      excelUnexpectedColumns.value = Array.isArray(detail.unexpected_columns) ? detail.unexpected_columns : []
      excelRowErrors.value = Array.isArray(detail.errors) ? detail.errors : []
    }
    else {
      excelErrorMessage.value = fetchErr?.message ?? 'خطا در ارسال فایل اکسل رخ داد.'
    }
  }
  finally {
    excelUploading.value = false
  }
}

const addedAddenda = ref<NestedAddendum[]>([])
const addedReplans = ref<NestedReplan[]>([])

const addendumFormRef = ref<{ validate: () => boolean, getPayload: () => AddendumPayload, reset: () => void } | null>(null)
const replanFormRef = ref<{ validate: () => boolean, getPayload: () => ReplanPayload, reset: () => void } | null>(null)

function handleAddAddendum() {
  if (!addendumFormRef.value?.validate()) {
    return
  }
  const p = addendumFormRef.value.getPayload()
  if (p.hasAddendum !== 'دارد' || !p.addendumIndex || !p.addendumType) {
    return
  }
  addedAddenda.value.push({
    addendumNumber: p.addendumIndex,
    addendumCode: p.addendumCode.trim(),
    addendumType: p.addendumType,
    details: {
      newAmountIRR: p.newAmountIRR,
      newAmountForeign: p.newAmountForeign,
      currencyUnit: p.currencyUnit,
      newContractDate: p.newContractDate ? p.newContractDate : null,
    },
  })
  addendumFormRef.value.reset()
}

function removeAddedAddendum(idx: number) {
  addedAddenda.value.splice(idx, 1)
}

const replanFormKey = ref(0)

function handleAddReplan() {
  if (!replanFormRef.value?.validate()) {
    return
  }
  const p = replanFormRef.value.getPayload()
  if (p.hasReplan !== 'بله') {
    return
  }
  addedReplans.value.push({
    isRelatedToAddendum: p.relatedToAddendum === 'بله',
    relatedAddendumNumber: p.relatedToAddendum === 'بله' ? p.relatedAddendumNumber : null,
    replanDate: p.replanDate ? p.replanDate : null,
    details: {
      hasReplan: 'بله',
      relatedToAddendum: p.relatedToAddendum === 'بله' ? 'بله' : 'خیر',
    },
  })
  replanFormRef.value.reset()
}

function removeAddedReplan(idx: number) {
  addedReplans.value.splice(idx, 1)
}

const entryMode = ref<'manual' | 'excel'>('manual')
const savingFinal = ref(false)
const finalSaved = ref(false)
const errorMessage = ref('')
/** کلید بازسازی فرم‌ها برای پاک شدن کامل مقادیر پس از ثبت نهایی */
const resetToken = ref(0)

/** داده‌های ثبت‌شده‌ی هر مرحله (حافظه‌ی کلاینت) */
const submitted = reactive<{
  initial: InitialContractPayload | null
  addendum: AddendumPayload | null
  replan: ReplanPayload | null
}>({
  initial: null,
  addendum: null,
  replan: null,
})

/** وضعیت تکمیل هر مرحله */
const completed = reactive<Record<Step, boolean>>({
  initial: false,
  addendum: false,
  replan: false,
})

/**
 * پیش‌نویس در حال ویرایش هر مرحله.
 * با جابه‌جایی بین زیربخش‌ها، ویرایش‌های ناتمام از بین نمی‌رود.
 */
const drafts = reactive<{
  initial: InitialContractPayload | null
  addendum: AddendumPayload | null
  replan: ReplanPayload | null
}>({
  initial: null,
  addendum: null,
  replan: null,
})

/** مقدار نمایشی هر مرحله: پیش‌نویس در حال ویرایش در صورت وجود، وگرنه داده‌ی ثبت‌شده */
const initialSource = computed<InitialContractPayload | null>(() => drafts.initial ?? submitted.initial)
const addendumSource = computed<AddendumPayload | null>(() => drafts.addendum ?? submitted.addendum)
const replanSource = computed<ReplanPayload | null>(() => drafts.replan ?? submitted.replan)

function nextStep(step: Step): Step | null {
  const index = STEP_ORDER.indexOf(step)
  return index >= 0 && index < STEP_ORDER.length - 1 ? STEP_ORDER[index + 1] : null
}

function previousStepOf(step: Step): Step | null {
  const index = STEP_ORDER.indexOf(step)
  return index > 0 ? STEP_ORDER[index - 1] : null
}

/**
 * زیربخش‌های قفل‌شده بر اساس ترتیب گردش کار.
 * زیربخشِ باز همیشه قابل دسترس است تا ویرایش همان مرحله دچار قطعی نشود.
 */
const disabledSteps = computed<Step[]>(() => {
  const result: Step[] = []
  if (activeSubTab.value !== 'addendum' && !completed.initial) {
    result.push('addendum')
  }
  if (activeSubTab.value !== 'replan' && (!completed.initial || !completed.addendum)) {
    result.push('replan')
  }
  return result
})

const allCompleted = computed(() =>
  completed.initial && completed.addendum && completed.replan,
)

const hasAnySubmitted = computed(() =>
  Boolean(submitted.initial || submitted.addendum || submitted.replan),
)

const showPrevious = computed(() => previousStepOf(activeSubTab.value) !== null)

/** ثبت مرحله و باز کردن قفل مرحله‌ی بعدی + پیمایش خودکار */
function onSubmit(step: Step, payload: InitialContractPayload | AddendumPayload | ReplanPayload) {
  submitted[step] = payload as never
  completed[step] = true
  drafts[step] = null

  const next = nextStep(step)
  if (next) {
    activeSubTab.value = next
  }
}

/**
 * به‌روزرسانی پیش‌نویس در حال ویرایش.
 * اگر مرحله‌ی ویرایش‌شده یا مراحل بعدی تکمیل شده باشند، ویرایش آن‌ها را باطل می‌کند
 * چون داده‌ی آن‌ها ممکن است وابسته به مقدار تغییرکرده باشد.
 * خودِ پیش‌نویس حفظ می‌شود تا ویرایش‌های ناتمام از بین نرود.
 */
function onDraft(step: Step, payload: InitialContractPayload | AddendumPayload | ReplanPayload) {
  drafts[step] = payload as never

  const index = STEP_ORDER.indexOf(step)
  const shouldInvalidate = STEP_ORDER.slice(index).some(item => completed[item])

  if (!shouldInvalidate) {
    return
  }

  for (let i = index; i < STEP_ORDER.length; i++) {
    completed[STEP_ORDER[i]] = false
    submitted[STEP_ORDER[i]] = null
  }

  finalSaved.value = false
}

function goPrevious() {
  const previous = previousStepOf(activeSubTab.value)
  if (previous) {
    activeSubTab.value = previous
  }
}

function onFinalCancel() {
  isFinalConfirmOpen.value = false
}

async function onFinalConfirm() {
  savingFinal.value = true

  try {
    if (!submitted.initial) {
      throw new Error('اطلاعات قرارداد اولیه ناقص است.')
    }

    // ذخیره‌ی یکپارچه‌ی قرارداد با الحاقیه‌ها و replanهای تو در تو
    const entity = buildContractEntity(submitted.initial, submitted.addendum, submitted.replan)
    if (addedAddenda.value.length > 0) {
      entity.addenda = [...addedAddenda.value]
    }
    if (addedReplans.value.length > 0) {
      entity.replans = [...addedReplans.value]
    }
    await store.saveContract(entity)

    finalSaved.value = true
    isFinalConfirmOpen.value = false
    errorMessage.value = ''

    // پاک شدن کامل فضای کاری پس از ثبت نهایی؛ آماده‌ی ثبت قرارداد جدید
    resetWorkspace()

    // بازخورد موفقیت فقط یک‌بار و به‌صورت مودال
    await Swal.fire({
      icon: 'success',
      text: 'اطلاعات به‌طور کامل ثبت شد.',
      confirmButtonText: 'متوجه شدم',
      allowOutsideClick: true,
    })
  }
  catch (err: unknown) {
    const fetchErr = err as { statusCode?: number, statusMessage?: string, data?: { detail?: string, message?: string }, message?: string }
    const msg = fetchErr?.message ?? String(err)
    const serverDetail = typeof fetchErr?.data?.detail === 'string' ? fetchErr.data.detail : ''
    const serverMsg = serverDetail || fetchErr?.data?.message || ''
    console.error(`[Sisco_Projects] Final contract submission failed: ${msg}${serverMsg ? ` | Server: ${serverMsg}` : ''}`, {
      statusCode: fetchErr?.statusCode,
      statusMessage: fetchErr?.statusMessage,
      data: fetchErr?.data,
      error: err,
    })
    if (fetchErr?.statusCode === 409 || serverDetail === 'این شماره قرارداد قبلا ثبت شده است') {
      errorMessage.value = 'این شماره قرارداد قبلا ثبت شده است'
    }
    else {
      errorMessage.value = 'ثبت نهایی با خطا روبرو شد. داده‌ها حفظ شده‌اند؛ لطفاً دوباره تلاش کنید.'
    }
    isFinalConfirmOpen.value = false
  }
  finally {
    savingFinal.value = false
    await nextTick()
  }
}

/** بازگرداندن کامل فضای کاری به حالت اولیه */
function resetWorkspace() {
  submitted.initial = null
  submitted.addendum = null
  submitted.replan = null
  addedAddenda.value = []
  addedReplans.value = []

  drafts.initial = null
  drafts.addendum = null
  drafts.replan = null

  completed.initial = false
  completed.addendum = false
  completed.replan = false

  finalSaved.value = false
  activeSubTab.value = 'initial'
  resetToken.value += 1
}

function dismissError() {
  errorMessage.value = ''
}
</script>

<template>
  <section
    id="sisco-report-section-contract"
    role="tabpanel"
    aria-labelledby="sisco-report-tab-contract"
  >
    <!-- سوییچ بالای بخش تعریف قرارداد: ورود دستی یا آپلود اکسل -->
    <div
      role="tablist"
      aria-label="روش ثبت قرارداد"
      class="mb-5 inline-flex flex-wrap gap-2 rounded-xl border border-slate-200 bg-slate-100 p-1.5 dark:border-slate-800 dark:bg-slate-900"
    >
      <button
        type="button"
        role="tab"
        :aria-selected="entryMode === 'manual'"
        :class="[
          'inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-bold transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/20',
          entryMode === 'manual'
            ? 'border border-purple-500 bg-white text-slate-900 shadow-sm dark:border-purple-400 dark:bg-slate-800 dark:text-white'
            : 'border border-transparent text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
        ]"
        @click="entryMode = 'manual'"
      >
        <Icon name="lucide:file-edit" class="h-4 w-4" aria-hidden="true" />
        <span>ورود قرارداد جدید به‌صورت دستی</span>
      </button>

      <button
        type="button"
        role="tab"
        :aria-selected="entryMode === 'excel'"
        :class="[
          'inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-bold transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/20',
          entryMode === 'excel'
            ? 'border border-purple-500 bg-white text-slate-900 shadow-sm dark:border-purple-400 dark:bg-slate-800 dark:text-white'
            : 'border border-transparent text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
        ]"
        @click="entryMode = 'excel'"
      >
        <Icon name="lucide:file-spreadsheet" class="h-4 w-4" aria-hidden="true" />
        <span>آپلود فایل اکسل قراردادها</span>
      </button>
    </div>

    <template v-if="entryMode === 'manual'">
    <div class="mb-4 flex items-center gap-2">
      <span
        class="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200"
      >
        <Icon name="lucide:file-signature" class="h-4 w-4" aria-hidden="true" />
      </span>
      <h2 id="sisco-contract-title" class="text-base font-bold text-slate-900 dark:text-white sm:text-lg">
        تعریف قرارداد
      </h2>
    </div>

    <ContractSubTabs v-model="activeSubTab" :disabled-steps="disabledSteps" />

    <div class="mt-5" :key="resetToken">
      <InitialContractForm
        v-if="activeSubTab === 'initial'"
        :initial="initialSource"
        :show-previous="showPrevious"
        @submit="onSubmit('initial', $event)"
        @draft="onDraft('initial', $event)"
        @previous="goPrevious"
      />

      <AddendumForm
        v-else-if="activeSubTab === 'addendum'"
        :key="`addendum-${resetToken}-${addendumFormKey}`"
        ref="addendumFormRef"
        :initial="addendumSource"
        :show-previous="showPrevious"
        @submit="onSubmit('addendum', $event)"
        @draft="onDraft('addendum', $event)"
        @previous="goPrevious"
      />

      <ReplanForm
        v-else
        :key="`replan-${resetToken}-${replanFormKey}`"
        ref="replanFormRef"
        :initial="replanSource"
        :show-previous="showPrevious"
        :available-addendums="addendumSource ? [addendumSource] : []"
        @submit="onSubmit('replan', $event)"
        @draft="onDraft('replan', $event)"
        @previous="goPrevious"
      />

      <!-- افزودن چند الحاقیه -->
      <div v-if="activeSubTab === 'addendum'" class="mt-4 border-t border-slate-200 pt-4 dark:border-slate-800">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <button
            type="button"
            :class="SECONDARY_BUTTON"
            @click="handleAddAddendum"
          >
            <Icon name="lucide:plus" class="h-4 w-4" aria-hidden="true" />
            <span>افزودن الحاقیه</span>
          </button>
          <span v-if="addedAddenda.length" class="text-xs font-medium text-slate-500">
            تعداد الحاقیه‌های اضافه‌شده: {{ addedAddenda.length.toLocaleString('fa-IR') }}
          </span>
        </div>

        <ul v-if="addedAddenda.length" class="mt-3 space-y-2">
          <li
            v-for="(item, idx) in addedAddenda"
            :key="idx"
            class="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-800/60"
          >
            <span>
              الحاقیه {{ item.addendumNumber }} — کد {{ item.addendumCode || '-' }} ({{ item.addendumType }})
            </span>
            <button
              type="button"
              class="text-red-600 hover:underline dark:text-red-400"
              @click="removeAddedAddendum(idx)"
            >
              حذف
            </button>
          </li>
        </ul>
      </div>

      <!-- افزودن چند replan -->
      <div v-if="activeSubTab === 'replan'" class="mt-4 border-t border-slate-200 pt-4 dark:border-slate-800">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <button
            type="button"
            :class="SECONDARY_BUTTON"
            @click="handleAddReplan"
          >
            <Icon name="lucide:plus" class="h-4 w-4" aria-hidden="true" />
            <span>افزودن replan</span>
          </button>
          <span v-if="addedReplans.length" class="text-xs font-medium text-slate-500">
            تعداد replanهای اضافه‌شده: {{ addedReplans.length.toLocaleString('fa-IR') }}
          </span>
        </div>

        <ul v-if="addedReplans.length" class="mt-3 space-y-2">
          <li
            v-for="(item, idx) in addedReplans"
            :key="idx"
            class="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-800/60"
          >
            <span>
              تاریخ: {{ item.replanDate || '-' }}
              <span v-if="item.isRelatedToAddendum && item.relatedAddendumNumber">
                (مرتبط با الحاقیه {{ item.relatedAddendumNumber }})
              </span>
            </span>
            <button
              type="button"
              class="text-red-600 hover:underline dark:text-red-400"
              @click="removeAddedReplan(idx)"
            >
              حذف
            </button>
          </li>
        </ul>
      </div>
    </div>

    <!-- جدول خلاصه (همواره پس از اولین ثبت مرحله نمایش داده می‌شود) -->
    <ContractSummaryTable
      v-if="hasAnySubmitted"
      :initial="submitted.initial"
      :addendum="submitted.addendum"
      :replan="submitted.replan"
    />

    <!-- دکمه‌ی ثبت نهایی -->
    <div v-if="allCompleted" class="mt-6 flex justify-center border-t border-slate-200 pt-5 dark:border-slate-800">
      <button
        type="button"
        :disabled="finalSaved || savingFinal"
        :class="PRIMARY_BUTTON"
        @click="isFinalConfirmOpen = true"
      >
        {{ savingFinal ? 'در حال ثبت...' : 'ارسال نهایی اطلاعات' }}
      </button>
    </div>

    <!-- پیام خطای ثبت نهایی (بازخورد موفقیت به‌صورت مودال نمایش داده می‌شود) -->
    <div
      v-if="errorMessage"
      role="alert"
      class="mt-4 flex items-start justify-between gap-3 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
    >
      <span class="flex items-start gap-2">
        <Icon
          name="lucide:alert-circle"
          class="mt-0.5 h-4 w-4 flex-shrink-0"
          aria-hidden="true"
        />
        <span>{{ errorMessage }}</span>
      </span>
      <button
        type="button"
        class="flex-shrink-0 rounded p-1 text-slate-400 transition-colors hover:bg-slate-200 hover:text-slate-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30 dark:hover:bg-slate-800"
        aria-label="بستن پیام"
        @click="dismissError"
      >
        <Icon name="lucide:x" class="h-4 w-4" aria-hidden="true" />
      </button>
    </div>
    </template>

    <template v-else>
      <!-- بخش ورود گروهی قراردادها از فایل اکسل -->
      <section
      aria-labelledby="sisco-excel-import-title"
      class="mt-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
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
          :disabled="excelDownloading"
          @click="handleDownloadExcelTemplate"
        >
          <Icon name="lucide:download" class="h-4 w-4" aria-hidden="true" />
          <span>{{ excelDownloading ? 'در حال دانلود...' : 'دانلود نمونه فرم قراردادها' }}</span>
        </button>
      </div>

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
          ref="excelFileInputRef"
          type="file"
          accept=".xlsx,.xls"
          class="block w-full max-w-md cursor-pointer rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-700 file:ml-3 file:rounded-md file:border-0 file:bg-slate-800 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
          @change="onExcelFileChange"
        >

        <button
          type="button"
          :class="PRIMARY_BUTTON"
          :disabled="excelUploading || !excelSelectedFile"
          @click="handleUploadExcel"
        >
          <Icon v-if="excelUploading" name="lucide:loader-2" class="h-4 w-4 animate-spin" aria-hidden="true" />
          <Icon v-else name="lucide:upload" class="h-4 w-4" aria-hidden="true" />
          <span>{{ excelUploading ? 'در حال بررسی و ثبت...' : 'ورود اطلاعات از اکسل' }}</span>
        </button>
      </div>

      <div
        v-if="excelSuccessMessage"
        role="status"
        class="mt-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/30 dark:text-emerald-200"
      >
        <Icon name="lucide:check-circle-2" class="h-4 w-4 flex-shrink-0" aria-hidden="true" />
        <span>{{ excelSuccessMessage }}</span>
      </div>

      <div
        v-if="excelErrorMessage"
        role="alert"
        class="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-800/60 dark:bg-red-950/30 dark:text-red-200"
      >
        <div class="flex items-center gap-2 font-bold">
          <Icon name="lucide:alert-circle" class="h-4 w-4 flex-shrink-0" aria-hidden="true" />
          <span>{{ excelErrorMessage }}</span>
        </div>

        <div v-if="excelMissingColumns.length" class="mt-2 text-xs">
          <span class="font-semibold">ستون‌های جاافتاده:</span>
          {{ excelMissingColumns.join('، ') }}
        </div>

        <div v-if="excelUnexpectedColumns.length" class="mt-1 text-xs">
          <span class="font-semibold">ستون‌های اضافی/نامعتبر:</span>
          {{ excelUnexpectedColumns.join('، ') }}
        </div>

        <ul v-if="excelRowErrors.length" class="mt-2 max-h-56 list-disc space-y-1 overflow-y-auto pr-5 text-xs">
          <li v-for="(item, idx) in excelRowErrors" :key="idx">
            <span class="font-semibold">سطر {{ item.row }}</span>
            <span v-if="item.column"> (ستون «{{ item.column }}»)</span>:
            {{ item.message }}
          </li>
        </ul>
      </div>
    </section>
    </template>

    <ContractConfirmationModal
      :open="isFinalConfirmOpen"
      :loading="savingFinal"
      @confirm="onFinalConfirm"
      @cancel="onFinalCancel"
    />
  </section>
</template>
