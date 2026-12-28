<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AddendumForm from '~/components/Sisco_Projects/AddendumForm.vue'
import InitialContractForm from '~/components/Sisco_Projects/InitialContractForm.vue'
import ReplanForm from '~/components/Sisco_Projects/ReplanForm.vue'
import {
  NO_BUTTON_SM,
  PRIMARY_BUTTON,
  SECONDARY_BUTTON,
  SECONDARY_BUTTON_SM,
} from '~/composables/Sisco_Projects/useButtonStyles'
import {
  ADDENDUM_NUMBERS,
  addendumPayloadToNested,
  contractToAddendumPayload,
  contractToInitialPayload,
  contractToReplanPayload,
  isoToJalali,
  replanPayloadToNested,
  type AddendumPayload,
  type ContractEntity,
  type InitialContractPayload,
  type NestedAddendum,
  type NestedReplan,
  type ReplanPayload,
} from '~/composables/Sisco_Projects/useContractStore'

/** دسته‌ی فرم‌های باز داخل مودال */
interface FormHandle {
  validate: () => boolean
  getPayload: () => unknown
}

type DraftAddendum = NestedAddendum & { _key: string }
type DraftReplan = NestedReplan & { _key: string }

interface DraftContract {
  contractNumber: string
  /** مقادیر اولیه‌ی فرم «قرارداد اولیه» (فقط برای بازپرکردن فرم) */
  initial: InitialContractPayload
  addenda: DraftAddendum[]
  replans: DraftReplan[]
  createdAt?: string
}

/**
 * مودال اختصاصی ویرایش یک قرارداد.
 * قرارداد و الحاقیه‌ها و replanهای تو در تو در همین مودال ویرایش می‌شوند؛
 * ذخیره‌سازی فقط پس از تأیید در «مشاهده قراردادها» انجام می‌شود.
 */
const props = withDefaults(
  defineProps<{
    open: boolean
    contract: ContractEntity | null
    loading?: boolean
  }>(),
  { loading: false },
)

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'save', contract: ContractEntity): void
}>()

const dialogRef = ref<HTMLElement | null>(null)
const cancelButtonRef = ref<HTMLButtonElement | null>(null)
let previouslyFocused: HTMLElement | null = null

const draft = ref<DraftContract | null>(null)
const initialRef = ref<FormHandle | null>(null)
const addendumRefs = ref<FormHandle[]>([])
const replanRefs = ref<FormHandle[]>([])
const addendumDrafts = ref<Record<string, AddendumPayload>>({})

let keySequence = 0
function nextKey(): string {
  keySequence += 1
  return `item-${keySequence}`
}

function cloneDraft(contract: ContractEntity): DraftContract {
  return {
    contractNumber: contract.contractNumber,
    initial: contractToInitialPayload(contract),
    addenda: contract.addenda.map(item => ({ ...item, details: { ...item.details }, _key: nextKey() })),
    replans: contract.replans.map(item => ({ ...item, details: { ...item.details }, _key: nextKey() })),
    createdAt: contract.createdAt,
  }
}

watch(
  () => props.open,
  (open) => {
    if (open && props.contract) {
      draft.value = cloneDraft(props.contract)
      addendumDrafts.value = {}
      for (const item of draft.value.addenda) {
        addendumDrafts.value[item._key] = contractToAddendumPayload(item)
      }
      previouslyFocused = document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null
      document.body.style.overflow = 'hidden'
      window.addEventListener('keydown', onKeydown)
    }
    else if (!open) {
      document.body.style.overflow = ''
      window.removeEventListener('keydown', onKeydown)
      const target = previouslyFocused
      previouslyFocused = null
      nextTick(() => target?.focus?.())
    }
  },
)

onMounted(() => {
  if (props.open) {
    window.addEventListener('keydown', onKeydown)
  }
})

onBeforeUnmount(() => {
  document.body.style.overflow = ''
  window.removeEventListener('keydown', onKeydown)
})

function isElementVisible(element: HTMLElement): boolean {
  if (element.hasAttribute('hidden')) {
    return false
  }

  let node: HTMLElement | null = element
  while (node) {
    const style = window.getComputedStyle(node)
    if (style.display === 'none' || style.visibility === 'hidden') {
      return false
    }
    node = node.parentElement
  }

  return true
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    event.preventDefault()
    emit('close')
    return
  }

  if (event.key !== 'Tab' || !dialogRef.value) {
    return
  }

  const focusables = Array.from(
    dialogRef.value.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
    ),
  ).filter(isElementVisible)

  if (focusables.length === 0) {
    event.preventDefault()
    return
  }

  const first = focusables[0]
  const last = focusables[focusables.length - 1]
  const active = document.activeElement

  if (event.shiftKey && (active === first || !dialogRef.value.contains(active))) {
    event.preventDefault()
    last.focus()
  }
  else if (!event.shiftKey && (active === last || !dialogRef.value.contains(active))) {
    event.preventDefault()
    first.focus()
  }
}

function onOverlayClick() {
  emit('close')
}

const addendumPayloads = computed<AddendumPayload[]>(() => {
  if (!draft.value) {
    return []
  }
  return draft.value.addenda.map(item => addendumDrafts.value[item._key] ?? contractToAddendumPayload(item))
})

function addAddendum() {
  if (!draft.value) {
    return
  }

  const used = new Set(draft.value.addenda.map(item => item.addendumNumber))
  const addendumNumber = ADDENDUM_NUMBERS.find(number => !used.has(number)) ?? ADDENDUM_NUMBERS[0]
  const item: DraftAddendum = {
    _key: nextKey(),
    addendumNumber,
    addendumCode: '',
    addendumType: 'ریالی',
    details: {
      newAmountIRR: null,
      newAmountForeign: null,
      currencyUnit: null,
      newContractDate: null,
    },
  }

  draft.value = { ...draft.value, addenda: [...draft.value.addenda, item] }
  addendumDrafts.value = {
    ...addendumDrafts.value,
    [item._key]: contractToAddendumPayload(item),
  }
}

function removeAddendum(key: string) {
  if (!draft.value) {
    return
  }

  const next = { ...addendumDrafts.value }
  delete next[key]

  draft.value = {
    ...draft.value,
    addenda: draft.value.addenda.filter(item => item._key !== key),
  }
  addendumDrafts.value = next
}

function addReplan() {
  if (!draft.value) {
    return
  }

  const item: DraftReplan = {
    _key: nextKey(),
    isRelatedToAddendum: false,
    relatedAddendumNumber: null,
    replanDate: null,
    details: {
      hasReplan: 'بله',
      relatedToAddendum: 'خیر',
    },
  }

  draft.value = { ...draft.value, replans: [...draft.value.replans, item] }
}

function removeReplan(key: string) {
  if (!draft.value) {
    return
  }
  draft.value = {
    ...draft.value,
    replans: draft.value.replans.filter(item => item._key !== key),
  }
}

function onAddendumDraft(key: string, payload: AddendumPayload) {
  addendumDrafts.value = { ...addendumDrafts.value, [key]: payload }
}

function onSubmit() {
  if (!draft.value || !props.contract) {
    return
  }

  const initialForm = initialRef.value
  if (initialForm && !initialForm.validate()) {
    return
  }

  const addendumPayloadList: AddendumPayload[] = []
  for (let index = 0; index < draft.value.addenda.length; index += 1) {
    const handle = addendumRefs.value[index]
    if (handle && !handle.validate()) {
      return
    }
    addendumPayloadList.push((handle?.getPayload() ?? contractToAddendumPayload(draft.value.addenda[index])) as AddendumPayload)
  }

  const replanPayloadList: ReplanPayload[] = []
  for (let index = 0; index < draft.value.replans.length; index += 1) {
    const handle = replanRefs.value[index]
    if (handle && !handle.validate()) {
      return
    }
    replanPayloadList.push((handle?.getPayload() ?? contractToReplanPayload(draft.value.replans[index])) as ReplanPayload)
  }

  const initialPayload: InitialContractPayload = initialForm
    ? initialForm.getPayload() as InitialContractPayload
    : contractToInitialPayload(props.contract)

  const entity: ContractEntity = {
    contractNumber: initialPayload.contractNumber,
    contractName: initialPayload.contractName,
    companyName: initialPayload.companyName,
    initialDurationMonths: initialPayload.initialDurationMonths,
    initialDurationDays: initialPayload.initialDurationDays,
    initialAmountIRR: initialPayload.amountIRR,
    foreignCurrency: initialPayload.amountForeign,
    currencyUnit: initialPayload.currencyUnit,
    startDate: isoToJalali(initialPayload.startDate),
    endDate: isoToJalali(initialPayload.endDate),
    siteHandoverDate: isoToJalali(initialPayload.handoverDate),
    addenda: addendumPayloadList.map(addendumPayloadToNested),
    replans: replanPayloadList.map(replanPayloadToNested),
    createdAt: props.contract.createdAt,
  }

  emit('save', entity)
}

function onCancel() {
  emit('close')
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-[100] overflow-y-auto bg-slate-950/50 p-3 sm:p-6"
      @click.self="onOverlayClick"
    >
      <div class="flex min-h-full items-start justify-center py-2 sm:py-6">
        <div
          ref="dialogRef"
          role="dialog"
          aria-modal="true"
          aria-labelledby="sisco-edit-contract-title"
          class="flex max-h-[calc(100dvh-2.5rem)] w-full max-w-4xl flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900 sm:max-h-[calc(100dvh-6rem)]"
        >
          <!-- سربرگ مودال -->
          <div class="flex flex-shrink-0 items-start justify-between gap-4 border-b border-slate-200 px-5 py-4 dark:border-slate-800 sm:px-6">
            <div>
              <h2 id="sisco-edit-contract-title" class="text-base font-bold text-slate-900 dark:text-white sm:text-lg">
                ویرایش قرارداد
              </h2>
              <p class="mt-1 text-xs text-slate-500 dark:text-slate-400">
                شماره قرارداد: {{ draft?.contractNumber ?? '' }}
              </p>
            </div>

            <button
              type="button"
              class="-m-1 flex-shrink-0 rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30 dark:hover:bg-slate-800"
              aria-label="بستن فرم ویرایش"
              @click="onCancel"
            >
              <Icon name="lucide:x" class="h-5 w-5" aria-hidden="true" />
            </button>
          </div>

          <!-- ناحیه‌ی اسکرول‌شو -->
          <div class="min-h-0 flex-1 overflow-y-auto px-5 pb-5 pt-4 sm:px-6">
            <div v-if="draft" class="space-y-6">
              <!-- اطلاعات قرارداد اولیه -->
              <section aria-labelledby="sisco-edit-initial-title">
                <div class="mb-3 flex items-center gap-2">
                  <span class="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                    <Icon name="lucide:file-signature" class="h-4 w-4" aria-hidden="true" />
                  </span>
                  <h3 id="sisco-edit-initial-title" class="text-sm font-bold text-slate-800 dark:text-slate-100">
                    اطلاعات قرارداد اولیه
                  </h3>
                </div>

                <InitialContractForm
                  ref="initialRef"
                  :initial="draft.initial"
                  id-prefix="sisco-edit-contract"
                  :hide-actions="true"
                />
              </section>

              <!-- الحاقیه‌ها -->
              <section aria-labelledby="sisco-edit-addenda-title">
                <div class="mb-3 flex items-center justify-between gap-3">
                  <div class="flex items-center gap-2">
                    <span class="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                      <Icon name="lucide:paperclip" class="h-4 w-4" aria-hidden="true" />
                    </span>
                    <h3 id="sisco-edit-addenda-title" class="text-sm font-bold text-slate-800 dark:text-slate-100">
                      الحاقیه‌ها
                    </h3>
                  </div>
                  <button
                    type="button"
                    :class="SECONDARY_BUTTON_SM"
                    @click="addAddendum"
                  >
                    <Icon name="lucide:plus" class="h-3.5 w-3.5" aria-hidden="true" />
                    افزودن الحاقیه
                  </button>
                </div>

                <p
                  v-if="draft.addenda.length === 0"
                  class="rounded-lg border border-dashed border-slate-300 px-4 py-3 text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400"
                >
                  الحاقیه‌ای برای این قرارداد ثبت نشده است.
                </p>

                <div
                  v-for="(item, index) in draft.addenda"
                  :key="item._key"
                  class="mb-4 rounded-lg border border-slate-200 p-4 dark:border-slate-800"
                >
                  <div class="mb-3 flex items-center justify-between gap-3">
                    <p class="text-xs font-bold text-slate-700 dark:text-slate-300">
                      الحاقیه {{ (index + 1).toLocaleString('fa-IR') }}
                    </p>
                    <button
                      type="button"
                      :class="NO_BUTTON_SM"
                      @click="removeAddendum(item._key)"
                    >
                      <Icon name="lucide:trash-2" class="h-3.5 w-3.5" aria-hidden="true" />
                      حذف الحاقیه
                    </button>
                  </div>

                  <AddendumForm
                    ref="addendumRefs"
                    :initial="contractToAddendumPayload(item)"
                    :id-prefix="`sisco-edit-addendum-${index}`"
                    :hide-actions="true"
                    :hide-has-addendum="true"
                    @draft="onAddendumDraft(item._key, $event)"
                  />
                </div>
              </section>

              <!-- replanها -->
              <section aria-labelledby="sisco-edit-replans-title">
                <div class="mb-3 flex items-center justify-between gap-3">
                  <div class="flex items-center gap-2">
                    <span class="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                      <Icon name="lucide:calendar-clock" class="h-4 w-4" aria-hidden="true" />
                    </span>
                    <h3 id="sisco-edit-replans-title" class="text-sm font-bold text-slate-800 dark:text-slate-100">
                      replanها
                    </h3>
                  </div>
                  <button
                    type="button"
                    :class="SECONDARY_BUTTON_SM"
                    @click="addReplan"
                  >
                    <Icon name="lucide:plus" class="h-3.5 w-3.5" aria-hidden="true" />
                    افزودن replan
                  </button>
                </div>

                <p
                  v-if="draft.replans.length === 0"
                  class="rounded-lg border border-dashed border-slate-300 px-4 py-3 text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400"
                >
                  replanی برای این قرارداد ثبت نشده است.
                </p>

                <div
                  v-for="(item, index) in draft.replans"
                  :key="item._key"
                  class="mb-4 rounded-lg border border-slate-200 p-4 dark:border-slate-800"
                >
                  <div class="mb-3 flex items-center justify-between gap-3">
                    <p class="text-xs font-bold text-slate-700 dark:text-slate-300">
                      replan {{ (index + 1).toLocaleString('fa-IR') }}
                    </p>
                    <button
                      type="button"
                      :class="NO_BUTTON_SM"
                      @click="removeReplan(item._key)"
                    >
                      <Icon name="lucide:trash-2" class="h-3.5 w-3.5" aria-hidden="true" />
                      حذف replan
                    </button>
                  </div>

                  <ReplanForm
                    ref="replanRefs"
                    :initial="contractToReplanPayload(item)"
                    :available-addendums="addendumPayloads"
                    :id-prefix="`sisco-edit-replan-${index}`"
                    :hide-actions="true"
                  />
                </div>
              </section>
            </div>
          </div>

          <!-- پاصفحه‌ی مودال -->
          <div class="flex flex-shrink-0 flex-col-reverse gap-2 border-t border-slate-200 px-5 py-4 dark:border-slate-800 sm:flex-row sm:items-center sm:justify-end sm:px-6">
            <button
              ref="cancelButtonRef"
              type="button"
              :class="SECONDARY_BUTTON"
              @click="onCancel"
            >
              انصراف
            </button>
            <button
              type="button"
              :disabled="loading"
              :class="PRIMARY_BUTTON"
              @click="onSubmit"
            >
              {{ loading ? 'در حال ذخیره...' : 'ذخیره' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>
