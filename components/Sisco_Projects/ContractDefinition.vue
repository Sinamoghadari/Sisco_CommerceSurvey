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
    await store.saveContract(
      buildContractEntity(submitted.initial, submitted.addendum, submitted.replan),
    )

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
    const fetchErr = err as { statusCode?: number, statusMessage?: string, data?: { message?: string }, message?: string }
    const msg = fetchErr?.message ?? String(err)
    const serverMsg = fetchErr?.data?.message ?? ''
    console.error(`[Sisco_Projects] Final contract submission failed: ${msg}${serverMsg ? ` | Server: ${serverMsg}` : ''}`, {
      statusCode: fetchErr?.statusCode,
      statusMessage: fetchErr?.statusMessage,
      data: fetchErr?.data,
      error: err,
    })
    errorMessage.value = 'ثبت نهایی با خطا روبرو شد. داده‌ها حفظ شده‌اند؛ لطفاً دوباره تلاش کنید.'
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
        :initial="addendumSource"
        :show-previous="showPrevious"
        @submit="onSubmit('addendum', $event)"
        @draft="onDraft('addendum', $event)"
        @previous="goPrevious"
      />

      <ReplanForm
        v-else
        :initial="replanSource"
        :show-previous="showPrevious"
        :available-addendums="addendumSource ? [addendumSource] : []"
        @submit="onSubmit('replan', $event)"
        @draft="onDraft('replan', $event)"
        @previous="goPrevious"
      />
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

    <div class="w-full p-2 mb-2 bg-yellow-500 text-black font-bold text-center rounded">--- DEBUG: REACHED EXCEL SECTION ---</div>
    <ContractExcelImport />

    <ContractConfirmationModal
      :open="isFinalConfirmOpen"
      :loading="savingFinal"
      @confirm="onFinalConfirm"
      @cancel="onFinalCancel"
    />
  </section>
</template>
