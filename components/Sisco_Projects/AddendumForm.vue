<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import CompactNumberSelect from '~/components/Sisco_Projects/CompactNumberSelect.vue'
import CurrencyAmountFields from '~/components/Sisco_Projects/CurrencyAmountFields.vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'
import JalaliDateInput from '~/components/Sisco_Projects/JalaliDateInput.vue'
import { PRIMARY_BUTTON, SECONDARY_BUTTON } from '~/composables/Sisco_Projects/useButtonStyles'
import {
  ADDENDUM_NUMBERS,
  ADDENDUM_TYPES,
  HAS_ADDENDUM_OPTIONS,
  isoToDate,
  toIsoDate,
  useContractStore,
  type AddendumPayload,
} from '~/composables/Sisco_Projects/useContractStore'

const addendumStore = useContractStore()
const addendumTypeOptions = ref<string[]>([...ADDENDUM_TYPES])

type AddendumDraft = Omit<AddendumPayload, 'hasAddendum' | 'addendumType' | 'newContractDate'> & {
  hasAddendum: string
  addendumType: string
  newContractDate: Date | null
}

/**
 * فرم «الحاقیه» با رفتار شرطی.
 * ارسال فقط داده را به مرحله‌ی والد برمی‌گرداند (بدون مودال و بدون JSON).
 */
const props = withDefaults(
  defineProps<{
    initial?: AddendumPayload | null
    showPrevious?: boolean
    /** پنهان کردن دکمه‌های اقدام (برای استفاده‌ی درون‌خطی در «مشاهده قراردادها») */
    hideActions?: boolean
    /** پیشوند شناسه‌ها تا چند نمونه از فرم کنار هم قابل استفاده باشند */
    idPrefix?: string
    /** در ویرایش قرارداد، الحاقیه‌ها همیشه «دارد» هستند و این انتخاب پنهان می‌شود */
    hideHasAddendum?: boolean
    /** مقدار پیش‌فرض «آیا الحاقیه دارد؟» در حالت‌های چندآیتمی */
    defaultHasAddendum?: string
  }>(),
  {
    initial: null,
    showPrevious: false,
    hideActions: false,
    idPrefix: 'sisco-addendum',
    hideHasAddendum: false,
    defaultHasAddendum: '',
  },
)

const emit = defineEmits<{
  (e: 'submit', payload: AddendumPayload): void
  (e: 'draft', payload: AddendumPayload): void
  (e: 'previous'): void
}>()

function emptyDraft(keepHasAddendum = false): AddendumDraft {
  return {
    hasAddendum: keepHasAddendum
      ? 'دارد'
      : (props.hideHasAddendum ? 'دارد' : props.defaultHasAddendum),
    addendumIndex: null,
    addendumCode: '',
    addendumType: '',
    newAmountIRR: null,
    newAmountForeign: null,
    currencyUnit: null,
    newContractDate: null,
  }
}

function toDraft(saved: AddendumPayload | null = props.initial): AddendumDraft {
  if (!saved) {
    return emptyDraft(false)
  }
  return {
    hasAddendum: saved.hasAddendum ?? (props.hideHasAddendum ? 'دارد' : props.defaultHasAddendum),
    addendumIndex: saved.addendumIndex ?? null,
    addendumCode: saved.addendumCode ?? '',
    addendumType: saved.addendumType ?? '',
    newAmountIRR: saved.newAmountIRR ?? null,
    newAmountForeign: saved.newAmountForeign ?? null,
    currencyUnit: saved.currencyUnit ?? null,
    newContractDate: isoToDate(saved.newContractDate),
  }
}

const form = reactive<AddendumDraft>(toDraft())

const attempted = ref(false)
const ready = ref(false)
const suppressDirty = ref(false)

/** شناسه‌های یکتای فرم بر اساس idPrefix */
const ids = computed(() => ({
  has: `${props.idPrefix}-has`,
  index: `${props.idPrefix}-index`,
  code: `${props.idPrefix}-code`,
  type: (index: number) => `${props.idPrefix}-type-${index}`,
  irr: `${props.idPrefix}-irr`,
  currency: `${props.idPrefix}-currency`,
  date: `${props.idPrefix}-date`,
}))

const touched = reactive<Record<string, boolean>>({
  hasAddendum: false,
  addendumIndex: false,
  addendumCode: false,
  addendumType: false,
  newAmountIRR: false,
  currencyUnit: false,
  newContractDate: false,
})

const hasAddendum = computed(() => form.hasAddendum === 'دارد')
const needsAmount = computed(() =>
  form.addendumType === 'ریالی' || form.addendumType === 'ریالی-زمانی',
)
const needsDate = computed(() =>
  form.addendumType === 'زمانی' || form.addendumType === 'ریالی-زمانی',
)

const errors = computed(() => {
  const result: Record<string, string> = {
    hasAddendum: form.hasAddendum ? '' : 'انتخاب «آیا الحاقیه دارد؟» الزامی است.',
    addendumIndex: '',
    addendumCode: '',
    addendumType: '',
    newAmountIRR: '',
    currencyUnit: '',
    newContractDate: '',
  }

  if (hasAddendum.value) {
    if (form.addendumIndex === null) {
      result.addendumIndex = 'انتخاب شماره الحاقیه الزامی است.'
    }
    if (!form.addendumCode.trim()) {
      result.addendumCode = 'شماره الحاقیه الزامی است.'
    }
    if (!form.addendumType) {
      result.addendumType = 'انتخاب نوع الحاقیه الزامی است.'
    }
    if (needsAmount.value && form.newAmountIRR === null) {
      result.newAmountIRR = 'مبلغ ریالی جدید الزامی است.'
    }
    if (needsAmount.value && (form.newAmountForeign ?? 0) > 0 && !form.currencyUnit) {
      result.currencyUnit = 'انتخاب واحد ارز الزامی است.'
    }
    if (needsDate.value && !form.newContractDate) {
      result.newContractDate = 'تاریخ جدید قرارداد الزامی است.'
    }
  }

  return result
})

type ErrorKey = keyof typeof errors.value

function errorFor(key: ErrorKey): string {
  if (!attempted.value && !touched[key]) {
    return ''
  }
  return errors.value[key]
}

function onAddendumNumberChange(value: number | null) {
  form.addendumIndex = value
  touched.addendumIndex = true
}

function focusFirstInvalid() {
  const order: Array<{ key: ErrorKey, id: string }> = [
    { key: 'hasAddendum', id: ids.value.has },
    { key: 'addendumIndex', id: ids.value.index },
    { key: 'addendumCode', id: ids.value.code },
    { key: 'addendumType', id: ids.value.type(0) },
    { key: 'newAmountIRR', id: ids.value.irr },
    { key: 'currencyUnit', id: ids.value.currency },
    { key: 'newContractDate', id: ids.value.date },
  ]

  const target = order.find(item => errors.value[item.key])
  if (target) {
    document.getElementById(target.id)?.focus()
  }
}

function buildPayload(): AddendumPayload {
  return {
    hasAddendum: form.hasAddendum as AddendumPayload['hasAddendum'],
    addendumIndex: form.addendumIndex,
    addendumCode: form.addendumCode.trim(),
    addendumType: form.addendumType as AddendumPayload['addendumType'],
    newAmountIRR: form.newAmountIRR,
    newAmountForeign: form.newAmountForeign,
    currencyUnit: form.currencyUnit,
    newContractDate: toIsoDate(form.newContractDate),
  }
}

/** اعتبارسنجی فرم؛ در صورت نامعتبر بودن false برمی‌گرداند */
function validate(): boolean {
  attempted.value = true

  if (Object.values(errors.value).some(Boolean)) {
    focusFirstInvalid()
    return false
  }

  return true
}

function handleSubmit() {
  if (!validate()) {
    return
  }

  emit('submit', buildPayload())
}

function reset(options: { keepHasAddendum?: boolean } = {}) {
  suppressDirty.value = true
  Object.assign(form, emptyDraft(Boolean(options.keepHasAddendum)))
  attempted.value = false
  Object.keys(touched).forEach((key) => {
    touched[key as keyof typeof touched] = false
  })
  nextTick(() => {
    suppressDirty.value = false
  })
}

/** پرکردن فرم با یک آیتم موجود (برای ویرایش ردیف) */
function setPayload(payload: AddendumPayload) {
  suppressDirty.value = true
  Object.assign(form, toDraft(payload))
  attempted.value = false
  Object.keys(touched).forEach((key) => {
    touched[key as keyof typeof touched] = false
  })
  nextTick(() => {
    suppressDirty.value = false
  })
}

defineExpose({ reset, validate, getPayload: buildPayload, setPayload })

watch(form, () => {
  if (ready.value && !suppressDirty.value) {
    emit('draft', buildPayload())
  }
}, { deep: true })

onMounted(async () => {
  ready.value = true
  addendumTypeOptions.value = await addendumStore.listAddendumTypes()
})
</script>

<template>
  <section
    id="sisco-contract-panel-addendum"
    role="tabpanel"
    aria-labelledby="sisco-contract-tab-addendum"
  >
    <form novalidate @submit.prevent="handleSubmit">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <!-- آیا الحاقیه دارد؟ -->
        <div v-if="!hideHasAddendum">
          <label
            :for="ids.has"
            class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
          >
            آیا الحاقیه دارد ؟ <span class="text-red-500" aria-hidden="true">*</span>
          </label>
          <select
            :id="ids.has"
            v-model="form.hasAddendum"
            :class="[
              'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
              errorFor('hasAddendum')
                ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
            ]"
            :aria-invalid="Boolean(errorFor('hasAddendum'))"
            :aria-describedby="errorFor('hasAddendum') ? `${ids.has}-error` : undefined"
            @change="touched.hasAddendum = true"
          >
            <option value="" disabled>
              انتخاب کنید
            </option>
            <option v-for="option in HAS_ADDENDUM_OPTIONS" :key="option" :value="option">
              {{ option }}
            </option>
          </select>
          <FormFieldError
            :error-id="`${ids.has}-error`"
            :message="errorFor('hasAddendum')"
          />
        </div>

        <template v-if="hasAddendum">
          <!-- الحاقیه شماره -->
          <CompactNumberSelect
            :id="ids.index"
            label="الحاقیه شماره"
            required
            :model-value="form.addendumIndex"
            :options="ADDENDUM_NUMBERS"
            :error="errorFor('addendumIndex')"
            :error-id="`${ids.index}-error`"
            @update:model-value="onAddendumNumberChange"
            @blur="touched.addendumIndex = true"
          />

          <!-- شماره الحاقیه -->
          <div>
            <label
              :for="ids.code"
              class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
            >
              شماره الحاقیه <span class="text-red-500" aria-hidden="true">*</span>
            </label>
            <input
              :id="ids.code"
              v-model="form.addendumCode"
              type="text"
              autocomplete="off"
              placeholder="SI03201-01"
              :class="[
                'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors placeholder:text-slate-400 focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500',
                errorFor('addendumCode')
                  ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                  : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
              ]"
              :aria-invalid="Boolean(errorFor('addendumCode'))"
              :aria-describedby="errorFor('addendumCode') ? `${ids.code}-error` : undefined"
              @blur="touched.addendumCode = true"
            >
            <FormFieldError
              :error-id="`${ids.code}-error`"
              :message="errorFor('addendumCode')"
            />
          </div>

          <!-- نوع الحاقیه -->
          <div class="sm:col-span-2">
            <span class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300">
              نوع الحاقیه <span class="text-red-500" aria-hidden="true">*</span>
            </span>
            <div
              role="radiogroup"
              aria-label="نوع الحاقیه"
              :aria-invalid="Boolean(errorFor('addendumType'))"
              :aria-describedby="errorFor('addendumType') ? `${ids.type(0)}-error` : undefined"
              class="flex flex-wrap gap-3"
            >
              <label
                v-for="(type, index) in addendumTypeOptions"
                :key="type"
                :for="ids.type(index)"
                class="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm text-slate-700 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <input
                  :id="ids.type(index)"
                  v-model="form.addendumType"
                  type="radio"
                  :name="`${props.idPrefix}-addendum-type`"
                  :value="type"
                  class="h-4 w-4 accent-slate-900"
                  @change="touched.addendumType = true"
                >
                <span>{{ type }}</span>
              </label>
            </div>
            <FormFieldError
              :error-id="`${ids.type(0)}-error`"
              :message="errorFor('addendumType')"
            />
          </div>

          <!-- مبلغ جدید قرارداد (ریالی / ریالی-زمانی) -->
          <div v-if="needsAmount" class="sm:col-span-2">
            <CurrencyAmountFields
              :id-prefix="props.idPrefix"
              group-label="مبلغ جدید قرارداد"
              :irr="form.newAmountIRR"
              :foreign="form.newAmountForeign"
              :currency="form.currencyUnit"
              :irr-error="errorFor('newAmountIRR')"
              :currency-error="errorFor('currencyUnit')"
              @update:irr="form.newAmountIRR = $event"
              @update:foreign="form.newAmountForeign = $event"
              @update:currency="form.currencyUnit = $event"
            />
          </div>

          <!-- تاریخ جدید قرارداد (زمانی / ریالی-زمانی) -->
          <JalaliDateInput
            v-if="needsDate"
            :id="ids.date"
            :model-value="form.newContractDate"
            label="تاریخ جدید قرارداد"
            required
            :error="errorFor('newContractDate')"
            :error-id="`${ids.date}-error`"
            @update:model-value="form.newContractDate = $event"
            @blur="touched.newContractDate = true"
          />
        </template>
      </div>

      <div v-if="!hideActions" class="mt-5 flex items-center justify-between">
        <button
          type="submit"
          :class="PRIMARY_BUTTON"
        >
          ارسال
        </button>

        <button
          v-if="showPrevious"
          type="button"
          :class="SECONDARY_BUTTON"
          @click="emit('previous')"
        >
          صفحه قبل
        </button>
      </div>
    </form>
  </section>
</template>
