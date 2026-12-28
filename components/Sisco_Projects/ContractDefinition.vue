<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import Swal from 'sweetalert2'
import AddendumForm from '~/components/Sisco_Projects/AddendumForm.vue'
import ContractConfirmationModal from '~/components/Sisco_Projects/ContractConfirmationModal.vue'
import ContractSubTabs from '~/components/Sisco_Projects/ContractSubTabs.vue'
import ContractSummaryTable from '~/components/Sisco_Projects/ContractSummaryTable.vue'
import InitialContractForm from '~/components/Sisco_Projects/InitialContractForm.vue'
import ReplanForm from '~/components/Sisco_Projects/ReplanForm.vue'
import {
  NO_BUTTON_SM,
  PRIMARY_BUTTON,
  PRIMARY_BUTTON_SM,
  SECONDARY_BUTTON,
} from '~/composables/Sisco_Projects/useButtonStyles'
import { formatThousands } from '~/composables/Sisco_Projects/useCurrencyFormatter'
import {
  addendumPayloadToNested,
  buildContractEntity,
  contractToAddendumPayload,
  contractToReplanPayload,
  formatJalaliText,
  replanPayloadToNested,
  useContractStore,
  type AddendumPayload,
  type ContractEntity,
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

const excelPreview = ref<{
  total_rows: number
  columns: string[]
  head_rows: Array<Record<string, unknown>>
  tail_rows: Array<Record<string, unknown>>
  omitted_count: number
} | null>(null)
const excelPreviewing = ref(false)

function clearExcelFeedback() {
  excelSuccessMessage.value = ''
  excelErrorMessage.value = ''
  excelMissingColumns.value = []
  excelUnexpectedColumns.value = []
  excelRowErrors.value = []
  excelPreview.value = null
}

async function onExcelFileChange(event: Event) {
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
  excelPreviewing.value = true
  try {
    excelPreview.value = await store.previewContractsExcel(file)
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
      excelErrorMessage.value = fetchErr?.message ?? 'خطا در بررسی فایل اکسل رخ داد.'
    }
  }
  finally {
    excelPreviewing.value = false
  }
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

/** فهرست‌های محلی هر مرحله؛ با دکمه‌های «افزودن» پر می‌شوند و با «مرحله بعد» تثبیت می‌شوند */
const addenda = ref<NestedAddendum[]>([])
const replans = ref<NestedReplan[]>([])

const addendaError = ref('')
const replansError = ref('')
const initialError = ref('')

const editingAddendumIndex = ref<number | null>(null)
const editingReplanIndex = ref<number | null>(null)

/** پیش‌نویس فرم جاری برای حفظ ورودی ناتمام هنگام جابه‌جایی بین زیربخش‌ها */
const addendumDraft = ref<AddendumPayload | null>(null)
const replanDraft = ref<ReplanPayload | null>(null)

interface AddendumFormHandle {
  validate: () => boolean
  getPayload: () => AddendumPayload
  reset: (options?: { keepHasAddendum?: boolean }) => void
  setPayload: (payload: AddendumPayload) => void
}

interface ReplanFormHandle {
  validate: () => boolean
  getPayload: () => ReplanPayload
  reset: (options?: { keepHasReplan?: boolean }) => void
  setPayload: (payload: ReplanPayload) => void
}

const addendumFormRef = ref<AddendumFormHandle | null>(null)
const replanFormRef = ref<ReplanFormHandle | null>(null)

/** قراردادهای ذخیره‌شده برای اعتبارسنجی آنی یکتایی شماره قرارداد و کد الحاقیه */
const existingContracts = ref<ContractEntity[]>([])

async function refreshExistingContracts() {
  try {
    existingContracts.value = await store.listContracts()
  }
  catch {
    // اگر سرویس در دسترس نبود، اعتبارسنجی نهایی در بک‌اند انجام می‌شود.
  }
}

onMounted(() => {
  void refreshExistingContracts()
})

function normalizeCode(value: string | null | undefined): string {
  return String(value ?? '').trim()
}

function cloneAddendum(item: NestedAddendum): NestedAddendum {
  return { ...item, details: { ...item.details } }
}

function cloneReplan(item: NestedReplan): NestedReplan {
  return { ...item, details: { ...item.details } }
}

/** اگر مرحله قبلاً تثبیت شده، تغییرات بعدی فهرست را با داده‌ی تثبیت‌شده هم‌گام می‌کند */
function syncCommittedAddenda() {
  if (completed.addendum) {
    submitted.addenda = addenda.value.map(cloneAddendum)
  }
}

function syncCommittedReplans() {
  if (completed.replan) {
    submitted.replans = replans.value.map(cloneReplan)
  }
}

/** شناسایی خطای تکراری بودن الحاقیه به‌صورت آنی (هنگام تایپ کاربر) */
const addendumDraftDuplicateError = computed(() => {
  const p = addendumDraft.value
  if (!p || p.hasAddendum !== 'دارد') {
    return ''
  }

  if (p.addendumIndex !== null) {
    const duplicateSeq = addenda.value.some(
      (item, index) => index !== editingAddendumIndex.value && item.addendumNumber === p.addendumIndex,
    )
    if (duplicateSeq) {
      return `شماره الحاقیه تکراری است: الحاقیه شماره ${p.addendumIndex.toLocaleString('fa-IR')} قبلاً به فهرست اضافه شده است.`
    }
  }

  const code = normalizeCode(p.addendumCode)
  if (!code) {
    return ''
  }

  const duplicateCodeInList = addenda.value.some(
    (item, index) => index !== editingAddendumIndex.value && normalizeCode(item.addendumCode) === code,
  )
  if (duplicateCodeInList) {
    return `شماره الحاقیه تکراری است: کد «${code}» قبلاً به فهرست اضافه شده است.`
  }

  const duplicateInExisting = existingContracts.value.find(contract =>
    (contract.addenda ?? []).some(item => normalizeCode(item.addendumCode) === code),
  )
  if (duplicateInExisting) {
    return `شماره الحاقیه تکراری است: کد «${code}» قبلاً در قرارداد «${duplicateInExisting.contractNumber}» ثبت شده است.`
  }

  return ''
})

const visibleAddendumError = computed(() => addendaError.value || addendumDraftDuplicateError.value)

function formatAmount(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return '—'
  }
  return formatThousands(value) || '0'
}

function onAddendumDraft(payload: AddendumPayload) {
  addendumDraft.value = payload
  if (addendaError.value) {
    addendaError.value = ''
  }
}

function onReplanDraft(payload: ReplanPayload) {
  replanDraft.value = payload
  if (replansError.value) {
    replansError.value = ''
  }
}

function handleAddAddendum() {
  addendaError.value = ''
  const form = addendumFormRef.value
  if (!form?.validate()) {
    return
  }

  const p = form.getPayload()
  if (p.hasAddendum !== 'دارد' || p.addendumIndex === null || !p.addendumType) {
    addendaError.value = 'برای افزودن الحاقیه، گزینه «دارد» را انتخاب کرده و فیلدهای الزامی را تکمیل کنید.'
    return
  }

  const code = normalizeCode(p.addendumCode)

  const duplicateSeqIndex = addenda.value.findIndex(
    (item, index) => index !== editingAddendumIndex.value && item.addendumNumber === p.addendumIndex,
  )
  if (duplicateSeqIndex !== -1) {
    addendaError.value = `شماره الحاقیه تکراری است: الحاقیه شماره ${p.addendumIndex.toLocaleString('fa-IR')} قبلاً به فهرست اضافه شده است.`
    return
  }

  const duplicateCodeInList = addenda.value.findIndex(
    (item, index) => index !== editingAddendumIndex.value && normalizeCode(item.addendumCode) === code,
  )
  if (duplicateCodeInList !== -1) {
    addendaError.value = `شماره الحاقیه تکراری است: کد «${code}» قبلاً به فهرست اضافه شده است.`
    return
  }

  const duplicateInExisting = existingContracts.value.find(contract =>
    (contract.addenda ?? []).some(item => normalizeCode(item.addendumCode) === code),
  )
  if (duplicateInExisting) {
    addendaError.value = `شماره الحاقیه تکراری است: کد «${code}» قبلاً در قرارداد «${duplicateInExisting.contractNumber}» ثبت شده است.`
    return
  }

  const nested = addendumPayloadToNested(p)

  if (editingAddendumIndex.value !== null && addenda.value[editingAddendumIndex.value]) {
    addenda.value.splice(editingAddendumIndex.value, 1, nested)
    editingAddendumIndex.value = null
  }
  else {
    addenda.value.push(nested)
  }

  addendumDraft.value = null
  addendaError.value = ''
  syncCommittedAddenda()
  form.reset({ keepHasAddendum: true })
}

function editAddendum(index: number) {
  const item = addenda.value[index]
  if (!item) {
    return
  }
  addendaError.value = ''
  editingAddendumIndex.value = index
  const payload = contractToAddendumPayload(item)
  addendumDraft.value = payload
  addendumFormRef.value?.setPayload(payload)
}

function cancelEditAddendum() {
  editingAddendumIndex.value = null
  addendaError.value = ''
  addendumDraft.value = null
  addendumFormRef.value?.reset({ keepHasAddendum: true })
}

function removeAddendum(index: number) {
  addenda.value.splice(index, 1)
  if (editingAddendumIndex.value === index) {
    cancelEditAddendum()
  }
  else if (editingAddendumIndex.value !== null && editingAddendumIndex.value > index) {
    editingAddendumIndex.value -= 1
  }
  syncCommittedAddenda()
}

function handleAddReplan() {
  replansError.value = ''
  const form = replanFormRef.value
  if (!form?.validate()) {
    return
  }

  const p = form.getPayload()
  if (p.hasReplan !== 'بله') {
    replansError.value = 'برای افزودن replan، گزینه «بله» را انتخاب کرده و فیلدهای الزامی را تکمیل کنید.'
    return
  }

  const nested = replanPayloadToNested(p)
  if (editingReplanIndex.value !== null && replans.value[editingReplanIndex.value]) {
    replans.value.splice(editingReplanIndex.value, 1, nested)
    editingReplanIndex.value = null
  }
  else {
    replans.value.push(nested)
  }

  replanDraft.value = null
  replansError.value = ''
  syncCommittedReplans()
  form.reset({ keepHasReplan: true })
}

function editReplan(index: number) {
  const item = replans.value[index]
  if (!item) {
    return
  }
  replansError.value = ''
  editingReplanIndex.value = index
  const payload = contractToReplanPayload(item)
  replanDraft.value = payload
  replanFormRef.value?.setPayload(payload)
}

function cancelEditReplan() {
  editingReplanIndex.value = null
  replansError.value = ''
  replanDraft.value = null
  replanFormRef.value?.reset({ keepHasReplan: true })
}

function removeReplan(index: number) {
  replans.value.splice(index, 1)
  if (editingReplanIndex.value === index) {
    cancelEditReplan()
  }
  else if (editingReplanIndex.value !== null && editingReplanIndex.value > index) {
    editingReplanIndex.value -= 1
  }
  syncCommittedReplans()
}

const entryMode = ref<'manual' | 'excel'>('manual')
const savingFinal = ref(false)
const finalSaved = ref(false)
const errorMessage = ref('')
/** کلید بازسازی فرم‌ها برای پاک شدن کامل مقادیر پس از ثبت نهایی */
const resetToken = ref(0)

/** داده‌های تثبیت‌شده‌ی هر مرحله (حافظه‌ی کلاینت) */
const submitted = reactive<{
  initial: InitialContractPayload | null
  addenda: NestedAddendum[]
  replans: NestedReplan[]
}>({
  initial: null,
  addenda: [],
  replans: [],
})

/** وضعیت تکمیل هر مرحله */
const completed = reactive<Record<Step, boolean>>({
  initial: false,
  addendum: false,
  replan: false,
})

/** پیش‌نویس قرارداد اولیه؛ با جابه‌جایی بین زیربخش‌ها حفظ می‌شود */
const drafts = reactive<{
  initial: InitialContractPayload | null
}>({
  initial: null,
})

/** مقدار نمایشی قرارداد اولیه: پیش‌نویس در حال ویرایش در صورت وجود، وگرنه داده‌ی ثبت‌شده */
const initialSource = computed<InitialContractPayload | null>(() => drafts.initial ?? submitted.initial)

/** الحاقیه‌های تثبیت‌شده‌ی همان قرارداد برای انتخاب در مرحله‌ی replan */
const availableAddendumsForReplan = computed<AddendumPayload[]>(() =>
  submitted.addenda.map(item => contractToAddendumPayload(item)),
)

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
  Boolean(submitted.initial) || submitted.addenda.length > 0 || submitted.replans.length > 0,
)

const showPrevious = computed(() => previousStepOf(activeSubTab.value) !== null)

const initialDuplicateError = computed(() => {
  const contractNumber = drafts.initial?.contractNumber.trim() ?? ''
  if (!contractNumber) {
    return ''
  }
  const duplicate = existingContracts.value.some(
    contract => contract.contractNumber.trim() === contractNumber,
  )
  return duplicate ? 'این شماره قرارداد قبلا ثبت شده است' : ''
})

const visibleInitialError = computed(() => initialError.value || initialDuplicateError.value)

function onInitialDraft(payload: InitialContractPayload) {
  drafts.initial = payload
  if (initialError.value) {
    initialError.value = ''
  }
}

/** ثبت قرارداد اولیه و ورود به مرحله‌ی الحاقیه */
async function handleInitialSubmit(payload: InitialContractPayload) {
  initialError.value = ''
  const contractNumber = payload.contractNumber.trim()

  await refreshExistingContracts()
  const duplicate = existingContracts.value.some(
    contract => contract.contractNumber.trim() === contractNumber,
  )
  if (duplicate) {
    initialError.value = 'این شماره قرارداد قبلا ثبت شده است'
    return
  }

  submitted.initial = payload
  completed.initial = true
  drafts.initial = null
  finalSaved.value = false
  activeSubTab.value = 'addendum'
  await nextTick()
}

/** تثبیت فهرست الحاقیه‌ها و رفتن به مرحله‌ی replan (فهرست می‌تواند خالی باشد) */
async function submitAddendumStep() {
  addendaError.value = ''
  submitted.addenda = addenda.value.map(cloneAddendum)
  completed.addendum = true
  editingAddendumIndex.value = null
  addendumDraft.value = null
  finalSaved.value = false

  const next = nextStep('addendum')
  if (next) {
    activeSubTab.value = next
  }
  await nextTick()
}

/** تثبیت فهرست replanها و نمایش دکمه‌ی ارسال نهایی (فهرست می‌تواند خالی باشد) */
async function submitReplanStep() {
  replansError.value = ''
  submitted.replans = replans.value.map(cloneReplan)
  completed.replan = true
  editingReplanIndex.value = null
  replanDraft.value = null
  finalSaved.value = false
  await nextTick()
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

    // ذخیره‌ی یکپارچه‌ی قرارداد با تمام الحاقیه‌ها و replanهای تو در تو
    const entity = buildContractEntity(submitted.initial, null, null)
    entity.addenda = submitted.addenda.map(cloneAddendum)
    entity.replans = submitted.replans.map(cloneReplan)
    await store.saveContract(entity)

    const existingIndex = existingContracts.value.findIndex(
      contract => contract.contractNumber.trim() === entity.contractNumber.trim(),
    )
    if (existingIndex === -1) {
      existingContracts.value.push(JSON.parse(JSON.stringify(entity)) as ContractEntity)
    }
    else {
      existingContracts.value.splice(existingIndex, 1, JSON.parse(JSON.stringify(entity)) as ContractEntity)
    }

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
    if (serverDetail) {
      errorMessage.value = serverDetail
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
  submitted.addenda = []
  submitted.replans = []

  addenda.value = []
  replans.value = []

  drafts.initial = null
  addendumDraft.value = null
  replanDraft.value = null
  editingAddendumIndex.value = null
  editingReplanIndex.value = null
  addendaError.value = ''
  replansError.value = ''
  initialError.value = ''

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
      <template v-if="activeSubTab === 'initial'">
        <InitialContractForm
          :initial="initialSource"
          :show-previous="showPrevious"
          @submit="handleInitialSubmit"
          @draft="onInitialDraft"
          @previous="goPrevious"
        />
        <div
          v-if="visibleInitialError"
          role="alert"
          class="mt-4 flex items-start gap-2 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
        >
          <Icon name="lucide:alert-circle" class="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
          <span>{{ visibleInitialError }}</span>
        </div>
      </template>

      <template v-else-if="activeSubTab === 'addendum'">
        <AddendumForm
          ref="addendumFormRef"
          :initial="addendumDraft"
          :default-has-addendum="'دارد'"
          :show-previous="false"
          :hide-actions="true"
          @submit="handleAddAddendum"
          @draft="onAddendumDraft"
        />

        <div
          v-if="visibleAddendumError"
          role="alert"
          class="mt-4 flex items-start gap-2 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
        >
          <Icon name="lucide:alert-circle" class="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
          <span>{{ visibleAddendumError }}</span>
        </div>

        <!-- افزودن چند الحاقیه -->
        <div class="mt-4 border-t border-slate-200 pt-4 dark:border-slate-800">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex flex-wrap items-center gap-2">
              <button
                type="button"
                :class="SECONDARY_BUTTON"
                @click="handleAddAddendum"
              >
                <Icon name="lucide:plus" class="h-4 w-4" aria-hidden="true" />
                <span>{{ editingAddendumIndex === null ? '+ افزودن الحاقیه' : 'ذخیره تغییرات الحاقیه' }}</span>
              </button>
              <button
                v-if="editingAddendumIndex !== null"
                type="button"
                :class="SECONDARY_BUTTON"
                @click="cancelEditAddendum"
              >
                انصراف از ویرایش
              </button>
            </div>
            <span v-if="addenda.length" class="text-xs font-medium text-slate-500">
              تعداد الحاقیه‌های اضافه‌شده: {{ addenda.length.toLocaleString('fa-IR') }}
            </span>
          </div>

          <div class="mt-3 overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700">
            <table class="min-w-full divide-y divide-slate-200 text-xs dark:divide-slate-700">
              <thead class="bg-slate-50 dark:bg-slate-800/60">
                <tr>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">الحاقیه شماره</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">شماره الحاقیه</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">نوع الحاقیه</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">مبلغ ریالی جدید</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">مبلغ ارزی جدید</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">تاریخ جدید قرارداد</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-center font-bold text-slate-600 dark:text-slate-300">عملیات</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-200 bg-white dark:divide-slate-700 dark:bg-slate-900">
                <tr v-if="addenda.length === 0">
                  <td colspan="7" class="px-3 py-4 text-center text-slate-500 dark:text-slate-400">
                    هنوز الحاقیه‌ای اضافه نشده است.
                  </td>
                </tr>
                <tr v-for="(item, idx) in addenda" :key="`addendum-row-${idx}`">
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ item.addendumNumber.toLocaleString('fa-IR') }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ item.addendumCode || '—' }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ item.addendumType }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ formatAmount(item.details.newAmountIRR) }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    <template v-if="(item.details.newAmountForeign ?? 0) > 0">
                      {{ formatAmount(item.details.newAmountForeign) }} {{ item.details.currencyUnit ?? '' }}
                    </template>
                    <template v-else>—</template>
                  </td>
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ formatJalaliText(item.details.newContractDate) }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2">
                    <div class="flex items-center justify-center gap-1.5">
                      <button
                        type="button"
                        :class="PRIMARY_BUTTON_SM"
                        @click="editAddendum(idx)"
                      >
                        <Icon name="lucide:edit-2" class="h-3.5 w-3.5" aria-hidden="true" />
                        ویرایش
                      </button>
                      <button
                        type="button"
                        :class="NO_BUTTON_SM"
                        @click="removeAddendum(idx)"
                      >
                        <Icon name="lucide:trash-2" class="h-3.5 w-3.5" aria-hidden="true" />
                        حذف
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4 dark:border-slate-800">
            <button
              v-if="showPrevious"
              type="button"
              :class="SECONDARY_BUTTON"
              @click="goPrevious"
            >
              صفحه قبل
            </button>
            <span v-else />
            <button
              type="button"
              :class="PRIMARY_BUTTON"
              @click="submitAddendumStep"
            >
              ثبت و رفتن به مرحله بعد
            </button>
          </div>
        </div>
      </template>

      <template v-else>
        <ReplanForm
          ref="replanFormRef"
          :initial="replanDraft"
          :default-has-replan="'بله'"
          :show-previous="false"
          :hide-actions="true"
          :available-addendums="availableAddendumsForReplan"
          @submit="handleAddReplan"
          @draft="onReplanDraft"
        />

        <div
          v-if="replansError"
          role="alert"
          class="mt-4 flex items-start gap-2 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
        >
          <Icon name="lucide:alert-circle" class="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
          <span>{{ replansError }}</span>
        </div>

        <!-- افزودن چند replan -->
        <div class="mt-4 border-t border-slate-200 pt-4 dark:border-slate-800">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex flex-wrap items-center gap-2">
              <button
                type="button"
                :class="SECONDARY_BUTTON"
                @click="handleAddReplan"
              >
                <Icon name="lucide:plus" class="h-4 w-4" aria-hidden="true" />
                <span>{{ editingReplanIndex === null ? '+ افزودن replan' : 'ذخیره تغییرات replan' }}</span>
              </button>
              <button
                v-if="editingReplanIndex !== null"
                type="button"
                :class="SECONDARY_BUTTON"
                @click="cancelEditReplan"
              >
                انصراف از ویرایش
              </button>
            </div>
            <span v-if="replans.length" class="text-xs font-medium text-slate-500">
              تعداد replanهای اضافه‌شده: {{ replans.length.toLocaleString('fa-IR') }}
            </span>
          </div>

          <div class="mt-3 overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700">
            <table class="min-w-full divide-y divide-slate-200 text-xs dark:divide-slate-700">
              <thead class="bg-slate-50 dark:bg-slate-800/60">
                <tr>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">ردیف</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">مربوط به الحاقیه</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">شماره الحاقیه</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">تاریخ replan</th>
                  <th scope="col" class="whitespace-nowrap px-3 py-2 text-center font-bold text-slate-600 dark:text-slate-300">عملیات</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-200 bg-white dark:divide-slate-700 dark:bg-slate-900">
                <tr v-if="replans.length === 0">
                  <td colspan="5" class="px-3 py-4 text-center text-slate-500 dark:text-slate-400">
                    هنوز replanای اضافه نشده است.
                  </td>
                </tr>
                <tr v-for="(item, idx) in replans" :key="`replan-row-${idx}`">
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ (idx + 1).toLocaleString('fa-IR') }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ item.isRelatedToAddendum ? 'بله' : 'خیر' }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ item.relatedAddendumNumber === null ? '—' : item.relatedAddendumNumber.toLocaleString('fa-IR') }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                    {{ formatJalaliText(item.replanDate) }}
                  </td>
                  <td class="whitespace-nowrap px-3 py-2">
                    <div class="flex items-center justify-center gap-1.5">
                      <button
                        type="button"
                        :class="PRIMARY_BUTTON_SM"
                        @click="editReplan(idx)"
                      >
                        <Icon name="lucide:edit-2" class="h-3.5 w-3.5" aria-hidden="true" />
                        ویرایش
                      </button>
                      <button
                        type="button"
                        :class="NO_BUTTON_SM"
                        @click="removeReplan(idx)"
                      >
                        <Icon name="lucide:trash-2" class="h-3.5 w-3.5" aria-hidden="true" />
                        حذف
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4 dark:border-slate-800">
            <button
              v-if="showPrevious"
              type="button"
              :class="SECONDARY_BUTTON"
              @click="goPrevious"
            >
              صفحه قبل
            </button>
            <span v-else />
            <button
              type="button"
              :class="PRIMARY_BUTTON"
              @click="submitReplanStep"
            >
              ثبت و رفتن به مرحله بعد
            </button>
          </div>
        </div>
      </template>
    </div>

    <!-- جدول خلاصه (همواره پس از اولین ثبت مرحله نمایش داده می‌شود) -->
    <ContractSummaryTable
      v-if="hasAnySubmitted"
      :initial="submitted.initial"
      :addenda="submitted.addenda"
      :replans="submitted.replans"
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
          :disabled="excelUploading || excelPreviewing || !excelPreview"
          @click="handleUploadExcel"
        >
          <Icon v-if="excelUploading || excelPreviewing" name="lucide:loader-2" class="h-4 w-4 animate-spin" aria-hidden="true" />
          <Icon v-else name="lucide:send" class="h-4 w-4" aria-hidden="true" />
          <span>{{ excelPreviewing ? 'در حال بررسی فایل...' : excelUploading ? 'در حال ثبت...' : 'ارسال اطلاعات' }}</span>
        </button>
      </div>

      <!-- جدول پیش‌نمایش ۳ سطر اول و ۳ سطر آخر -->
      <div v-if="excelPreview" class="mt-4 overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700">
        <div class="flex items-center justify-between bg-slate-100 px-3 py-2 text-xs font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-200">
          <span>پیش‌نمایش فایل اکسل (تعداد کل سطرها: {{ excelPreview.total_rows.toLocaleString('fa-IR') }})</span>
        </div>
        <table class="min-w-full divide-y divide-slate-200 text-right text-xs dark:divide-slate-700">
          <thead class="bg-slate-50 dark:bg-slate-800/60">
            <tr>
              <th class="px-3 py-2 font-bold text-slate-700 dark:text-slate-300">شماره قرارداد</th>
              <th class="px-3 py-2 font-bold text-slate-700 dark:text-slate-300">نام پروژه</th>
              <th class="px-3 py-2 font-bold text-slate-700 dark:text-slate-300">نام شرکت</th>
              <th class="px-3 py-2 font-bold text-slate-700 dark:text-slate-300">تاریخ شروع</th>
              <th class="px-3 py-2 font-bold text-slate-700 dark:text-slate-300">تاریخ پایان</th>
              <th class="px-3 py-2 font-bold text-slate-700 dark:text-slate-300">مدت (روز)</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-200 dark:divide-slate-800">
            <tr v-for="(r, i) in excelPreview.head_rows" :key="`h-${i}`">
              <td class="px-3 py-2">{{ r.contractNumber }}</td>
              <td class="px-3 py-2">{{ r.contractName }}</td>
              <td class="px-3 py-2">{{ r.companyName }}</td>
              <td class="px-3 py-2">{{ r.startDate }}</td>
              <td class="px-3 py-2">{{ r.endDate }}</td>
              <td class="px-3 py-2">{{ r.initialDurationDays }}</td>
            </tr>
            <tr v-if="excelPreview.omitted_count > 0" class="bg-slate-50 text-center text-slate-500 dark:bg-slate-800/40">
              <td colspan="6" class="px-3 py-2 font-medium">
                ... [{{ excelPreview.omitted_count.toLocaleString('fa-IR') }} سطر میانی] ...
              </td>
            </tr>
            <tr v-for="(r, i) in excelPreview.tail_rows" :key="`t-${i}`">
              <td class="px-3 py-2">{{ r.contractNumber }}</td>
              <td class="px-3 py-2">{{ r.contractName }}</td>
              <td class="px-3 py-2">{{ r.companyName }}</td>
              <td class="px-3 py-2">{{ r.startDate }}</td>
              <td class="px-3 py-2">{{ r.endDate }}</td>
              <td class="px-3 py-2">{{ r.initialDurationDays }}</td>
            </tr>
          </tbody>
        </table>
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
