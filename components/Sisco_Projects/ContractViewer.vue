<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import Swal from 'sweetalert2'
import AddendumForm from '~/components/Sisco_Projects/AddendumForm.vue'
import ContractConfirmationModal from '~/components/Sisco_Projects/ContractConfirmationModal.vue'
import InitialContractForm from '~/components/Sisco_Projects/InitialContractForm.vue'
import ReplanForm from '~/components/Sisco_Projects/ReplanForm.vue'
import { PRIMARY_BUTTON } from '~/composables/Sisco_Projects/useButtonStyles'
import { formatThousands } from '~/composables/Sisco_Projects/useCurrencyFormatter'
import {
  formatJalaliDate,
  useContractStore,
  type AddendumPayload,
  type ContractRecordType,
  type InitialContractPayload,
  type ReplanPayload,
  type StoredRecord,
} from '~/composables/Sisco_Projects/useContractStore'

type Section = 'initial' | 'addendum' | 'replan'

type Row =
  | { uid: string, section: 'initial', submittedAt: string, data: InitialContractPayload }
  | { uid: string, section: 'addendum', submittedAt: string, data: AddendumPayload }
  | { uid: string, section: 'replan', submittedAt: string, data: ReplanPayload }

interface DetailItem {
  label: string
  value: string
}

const SECTION_TITLES: Record<Section, string> = {
  initial: 'قرارداد اولیه',
  addendum: 'الحاقیه',
  replan: 'replan',
}

const SECTION_TYPES: Record<Section, ContractRecordType> = {
  initial: 'initial_contract',
  addendum: 'addendum',
  replan: 'replan',
}

/**
 * تب «مشاهده قراردادها».
 * رکوردهای ذخیره‌شده در فایل‌های JSON مربوط به سه زیربخش قرارداد را نمایش می‌دهد
 * و اجازه می‌دهد هر رکورد به‌صورت درون‌خطی ویرایش و ذخیره شود.
 */
const store = useContractStore()

const loading = ref(true)
const loadError = ref('')
const initialRecords = ref<StoredRecord<InitialContractPayload>[]>([])
const addendumRecords = ref<StoredRecord<AddendumPayload>[]>([])
const replanRecords = ref<StoredRecord<ReplanPayload>[]>([])

const editingUid = ref<string | null>(null)
const drafts = ref<Record<string, InitialContractPayload | AddendumPayload | ReplanPayload>>({})
const editorRef = ref<{
  validate: () => boolean
  getPayload: () => InitialContractPayload | AddendumPayload | ReplanPayload
} | null>(null)

const confirmOpen = ref(false)
const confirmRow = ref<Row | null>(null)
const saving = ref(false)
const saveError = ref('')

function uidOf(record: StoredRecord<unknown>, fallback: string): string {
  return record.id ?? record.submittedAt ?? fallback
}

/** رکوردها: در صورت وجود نسخه‌ی به‌روزتر از یک رکورد، فقط آخرین نسخه نمایش داده می‌شود */
const rows = computed<Row[]>(() => {
  const all: Row[] = [
    ...initialRecords.value.map((record, index): Row => ({
      uid: uidOf(record, `initial-${index}`),
      section: 'initial',
      submittedAt: record.submittedAt ?? '',
      data: record,
    })),
    ...addendumRecords.value.map((record, index): Row => ({
      uid: uidOf(record, `addendum-${index}`),
      section: 'addendum',
      submittedAt: record.submittedAt ?? '',
      data: record,
    })),
    ...replanRecords.value.map((record, index): Row => ({
      uid: uidOf(record, `replan-${index}`),
      section: 'replan',
      submittedAt: record.submittedAt ?? '',
      data: record,
    })),
  ]

  const byUid = new Map<string, Row>()
  for (const row of all) {
    const existing = byUid.get(row.uid)
    if (!existing || row.submittedAt >= existing.submittedAt) {
      byUid.set(row.uid, row)
    }
  }

  return Array.from(byUid.values()).sort((a, b) => b.submittedAt.localeCompare(a.submittedAt))
})

const addendumOptions = computed<AddendumPayload[]>(() => addendumRecords.value.map(record => record))

async function load() {
  loading.value = true
  loadError.value = ''

  try {
    const [initial, addendum, replan] = await Promise.all([
      store.list<StoredRecord<InitialContractPayload>>('initial_contract'),
      store.list<StoredRecord<AddendumPayload>>('addendum'),
      store.list<StoredRecord<ReplanPayload>>('replan'),
    ])

    initialRecords.value = initial
    addendumRecords.value = addendum
    replanRecords.value = replan
  }
  catch {
    loadError.value = 'دریافت اطلاعات قراردادها با خطا روبرو شد.'
  }
  finally {
    loading.value = false
  }
}

onMounted(load)

/** مقایسه‌ی داده با نسخه‌ی اصلی، بدون در نظر گرفتن فضاهای داخلی ذخیره‌سازی */
function comparable(value: unknown): unknown {
  if (!value || typeof value !== 'object') {
    return value
  }

  const clone: Record<string, unknown> = {}
  for (const key of Object.keys(value as Record<string, unknown>).sort()) {
    if (key === 'submittedAt' || key === 'id') {
      continue
    }
    clone[key] = (value as Record<string, unknown>)[key]
  }
  return clone
}

function isDirty(row: Row): boolean {
  const draft = drafts.value[row.uid]
  if (!draft) {
    return false
  }
  return JSON.stringify(comparable(draft)) !== JSON.stringify(comparable(row.data))
}

function onDraft(uid: string, payload: InitialContractPayload | AddendumPayload | ReplanPayload) {
  drafts.value = { ...drafts.value, [uid]: payload }
}

function startEdit(row: Row) {
  saveError.value = ''
  editingUid.value = row.uid
}

function requestSave(row: Row) {
  confirmRow.value = row
  confirmOpen.value = true
}

/** «خیر»: بستن مودال و دور انداختن تغییرات آن رکورد */
function onConfirmCancel() {
  const row = confirmRow.value
  if (row) {
    const next = { ...drafts.value }
    delete next[row.uid]
    drafts.value = next
  }

  confirmOpen.value = false
  confirmRow.value = null
  editingUid.value = null
}

async function onConfirmSave() {
  const row = confirmRow.value
  if (!row) {
    return
  }

  const editor = editorRef.value
  if (editor && !editor.validate()) {
    confirmOpen.value = false
    return
  }

  const payload = editor
    ? editor.getPayload()
    : drafts.value[row.uid]

  if (!payload) {
    return
  }

  saving.value = true
  saveError.value = ''

  try {
    // همان مکانیزم ذخیره‌سازی موجود (POST) استفاده می‌شود؛ نسخه‌ی به‌روز جای نسخه‌ی قبلی می‌نشیند
    await store.save(SECTION_TYPES[row.section], { ...payload, id: row.uid })

    confirmOpen.value = false
    confirmRow.value = null
    editingUid.value = null
    drafts.value = {}

    await load()

    await Swal.fire({
      icon: 'success',
      text: 'اطلاعات با موفقیت ویرایش شد.',
      confirmButtonText: 'متوجه شدم',
      allowOutsideClick: true,
    })
  }
  catch {
    saveError.value = 'ذخیره‌ی ویرایش با خطا روبرو شد. تغییرات شما حفظ شده است؛ لطفاً دوباره تلاش کنید.'
    confirmOpen.value = false
  }
  finally {
    saving.value = false
  }
}

function identifierOf(row: Row): string {
  if (row.section === 'initial') {
    const data = row.data as InitialContractPayload
    return data.contractNumber || '—'
  }

  if (row.section === 'addendum') {
    const data = row.data as AddendumPayload
    if (data.addendumCode) {
      return data.addendumCode
    }
    return data.addendumIndex === null ? '—' : `الحاقیه #${data.addendumIndex.toLocaleString('fa-IR')}`
  }

  const data = row.data as ReplanPayload
  return data.replanDate ? formatJalaliDate(data.replanDate) : '—'
}

function amount(value: number | null): string {
  return value === null ? '—' : formatThousands(value)
}

function detailsOf(row: Row): DetailItem[] {
  if (row.section === 'initial') {
    const data = row.data as InitialContractPayload
    const items: DetailItem[] = [
      { label: 'مبلغ ریالی', value: amount(data.amountIRR) },
    ]

    if (data.amountForeign !== null && data.amountForeign > 0) {
      items.push({
        label: 'مبلغ ارزی',
        value: `${formatThousands(data.amountForeign)} ${data.currencyUnit ?? ''}`.trim(),
      })
    }

    items.push({ label: 'تاریخ شروع', value: formatJalaliDate(data.startDate) })
    items.push({ label: 'تاریخ پایان', value: formatJalaliDate(data.endDate) })
    items.push({ label: 'تاریخ تحویل زمین', value: formatJalaliDate(data.handoverDate) })
    return items
  }

  if (row.section === 'addendum') {
    const data = row.data as AddendumPayload
    const items: DetailItem[] = [
      { label: 'آیا الحاقیه دارد', value: data.hasAddendum },
    ]

    if (data.hasAddendum === 'دارد') {
      items.push({
        label: 'شماره الحاقیه',
        value: data.addendumIndex === null ? '—' : `#${data.addendumIndex.toLocaleString('fa-IR')}`,
      })
      items.push({ label: 'کد الحاقیه', value: data.addendumCode || '—' })
      items.push({ label: 'نوع الحاقیه', value: data.addendumType || '—' })

      if (data.addendumType === 'ریالی' || data.addendumType === 'ریالی-زمانی') {
        items.push({ label: 'مبلغ ریالی جدید', value: amount(data.newAmountIRR) })
        if (data.newAmountForeign !== null && data.newAmountForeign > 0) {
          items.push({
            label: 'مبلغ ارزی جدید',
            value: `${formatThousands(data.newAmountForeign)} ${data.currencyUnit ?? ''}`.trim(),
          })
        }
      }

      if (data.addendumType === 'زمانی' || data.addendumType === 'ریالی-زمانی') {
        items.push({ label: 'تاریخ جدید قرارداد', value: formatJalaliDate(data.newContractDate) })
      }
    }

    return items
  }

  const data = row.data as ReplanPayload
  const items: DetailItem[] = [
    { label: 'آیا replan شده است', value: data.hasReplan },
  ]

  if (data.hasReplan === 'بله') {
    items.push({ label: 'مربوط به الحاقیه', value: data.relatedToAddendum ?? '—' })
    if (data.relatedToAddendum === 'بله' && data.relatedAddendumNumber !== null) {
      items.push({ label: 'شماره الحاقیه', value: `#${data.relatedAddendumNumber.toLocaleString('fa-IR')}` })
    }
    items.push({ label: 'تاریخ replan', value: formatJalaliDate(data.replanDate) })
  }

  return items
}
</script>

<template>
  <section
    id="sisco-report-section-viewer"
    role="tabpanel"
    aria-labelledby="sisco-report-tab-viewer"
  >
    <div class="mb-4 flex items-center gap-2">
      <span
        class="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200"
      >
        <Icon icon="lucide:eye" class="h-4 w-4" aria-hidden="true" />
      </span>
      <h2 id="sisco-viewer-title" class="text-base font-bold text-slate-900 dark:text-white sm:text-lg">
        مشاهده قراردادها
      </h2>
    </div>

    <p class="mb-4 text-sm text-slate-500 dark:text-slate-400">
      برای ویرایش یک رکورد، روی آن کلیک کنید.
    </p>

    <!-- در حال دریافت -->
    <div
      v-if="loading"
      class="flex items-center justify-center gap-2 rounded-lg border border-slate-200 py-10 text-sm text-slate-500 dark:border-slate-700 dark:text-slate-400"
    >
      <Icon icon="lucide:loader-2" class="h-4 w-4 animate-spin" aria-hidden="true" />
      در حال دریافت اطلاعات...
    </div>

    <!-- خطای دریافت -->
    <div
      v-else-if="loadError"
      role="alert"
      class="rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
    >
      {{ loadError }}
    </div>

    <!-- خالی -->
    <div
      v-else-if="rows.length === 0"
      class="flex flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-slate-300 px-4 py-12 text-center dark:border-slate-700"
    >
      <Icon icon="lucide:inbox" class="h-8 w-8 text-slate-300 dark:text-slate-600" aria-hidden="true" />
      <p class="text-sm font-medium text-slate-600 dark:text-slate-300">
        هیچ قراردادی ثبت نشده است.
      </p>
      <p class="text-xs text-slate-400 dark:text-slate-500">
        پس از ثبت نهایی در بخش «تعریف قرارداد»، رکوردها اینجا نمایش داده می‌شوند.
      </p>
    </div>

    <!-- جدول رکوردها -->
    <div
      v-else
      class="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700"
    >
      <table class="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-700">
        <thead class="bg-slate-50 dark:bg-slate-800/60">
          <tr>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              بخش
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              شناسه
            </th>
            <th scope="col" class="min-w-[16rem] px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              جزئیات
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              عملیات
            </th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-200 bg-white dark:divide-slate-700 dark:bg-slate-900">
          <template v-for="row in rows" :key="row.uid">
            <tr
              tabindex="0"
              :class="[
                'cursor-pointer transition-colors',
                'focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-primary-500/40',
                editingUid === row.uid
                  ? 'bg-primary-50/60 dark:bg-primary-500/5'
                  : 'hover:bg-slate-50 dark:hover:bg-slate-800/50',
              ]"
              @click="startEdit(row)"
              @keydown.enter.prevent="startEdit(row)"
              @keydown.space.prevent="startEdit(row)"
            >
              <td class="whitespace-nowrap px-4 py-3 align-top">
                <span
                  :class="[
                    'inline-flex items-center rounded-md px-2 py-1 text-xs font-semibold',
                    row.section === 'initial'
                      ? 'bg-primary-50 text-primary-700 dark:bg-primary-500/10 dark:text-primary-300'
                      : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300',
                  ]"
                >
                  {{ SECTION_TITLES[row.section] }}
                </span>
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top font-semibold text-slate-800 dark:text-slate-100">
                {{ identifierOf(row) }}
              </td>
              <td class="px-4 py-3 align-top">
                <dl class="grid grid-cols-1 gap-x-6 gap-y-1 sm:grid-cols-2">
                  <div
                    v-for="item in detailsOf(row)"
                    :key="item.label"
                    class="flex items-start gap-2 text-xs"
                  >
                    <dt class="flex-shrink-0 text-slate-500 dark:text-slate-400">{{ item.label }}:</dt>
                    <dd class="font-semibold text-slate-800 dark:text-slate-100">{{ item.value }}</dd>
                  </div>
                </dl>
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top">
                <button
                  v-if="isDirty(row)"
                  type="button"
                  :class="PRIMARY_BUTTON"
                  @click.stop="requestSave(row)"
                >
                  ویرایش
                </button>
                <span v-else class="text-xs text-slate-300 dark:text-slate-600">—</span>
              </td>
            </tr>

            <!-- ویرایشگر درون‌خطی -->
            <tr
              v-if="editingUid === row.uid"
              class="bg-slate-50/70 dark:bg-slate-800/40"
            >
              <td colspan="4" class="px-4 py-4">
                <p class="mb-3 text-sm font-bold text-slate-800 dark:text-slate-100">
                  ویرایش «{{ SECTION_TITLES[row.section] }}»
                </p>

                <InitialContractForm
                  v-if="row.section === 'initial'"
                  ref="editorRef"
                  :initial="row.data"
                  :hide-actions="true"
                  @draft="onDraft(row.uid, $event)"
                  @submit="requestSave(row)"
                />

                <AddendumForm
                  v-else-if="row.section === 'addendum'"
                  ref="editorRef"
                  :initial="row.data"
                  :hide-actions="true"
                  @draft="onDraft(row.uid, $event)"
                  @submit="requestSave(row)"
                />

                <ReplanForm
                  v-else
                  ref="editorRef"
                  :initial="row.data"
                  :hide-actions="true"
                  :available-addendums="addendumOptions"
                  @draft="onDraft(row.uid, $event)"
                  @submit="requestSave(row)"
                />

                <p class="mt-3 text-xs text-slate-400 dark:text-slate-500">
                  تغییرات هنوز ذخیره نشده است. برای ذخیره، دکمه‌ی «ویرایش» در سطر رکورد را بزنید.
                </p>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <!-- خطای ذخیره -->
    <div
      v-if="saveError"
      role="alert"
      class="mt-4 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
    >
      {{ saveError }}
    </div>

    <ContractConfirmationModal
      :open="confirmOpen"
      :loading="saving"
      title="تأیید ویرایش اطلاعات"
      message="آیا از ویرایش اطلاعات مطمئن هستید؟"
      @confirm="onConfirmSave"
      @cancel="onConfirmCancel"
    />
  </section>
</template>
