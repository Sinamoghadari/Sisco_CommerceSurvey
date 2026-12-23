<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import CurrencyAmountFields from '~/components/Sisco_Projects/CurrencyAmountFields.vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'
import JalaliDateInput from '~/components/Sisco_Projects/JalaliDateInput.vue'
import {
  ADDENDUM_NUMBERS,
  ADDENDUM_TYPES,
  HAS_ADDENDUM_OPTIONS,
  isoToDate,
  toIsoDate,
  type AddendumPayload,
} from '~/composables/Sisco_Projects/useContractStore'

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
  }>(),
  {
    initial: null,
    showPrevious: false,
  },
)

const emit = defineEmits<{
  (e: 'submit', payload: AddendumPayload): void
  (e: 'draft', payload: AddendumPayload): void
  (e: 'previous'): void
}>()

function toDraft(): AddendumDraft {
  const saved = props.initial
  return {
    hasAddendum: saved?.hasAddendum ?? '',
    addendumIndex: saved?.addendumIndex ?? null,
    addendumCode: saved?.addendumCode ?? '',
    addendumType: saved?.addendumType ?? '',
    newAmountIRR: saved?.newAmountIRR ?? null,
    newAmountForeign: saved?.newAmountForeign ?? null,
    currencyUnit: saved?.currencyUnit ?? null,
    newContractDate: isoToDate(saved?.newContractDate),
  }
}

const form = reactive<AddendumDraft>(toDraft())

const attempted = ref(false)
const ready = ref(false)
const suppressDirty = ref(false)

const touched = reactive({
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

function onAddendumIndexChange(event: Event) {
  const value = (event.target as HTMLSelectElement).value
  form.addendumIndex = value === '' ? null : Number(value)
  touched.addendumIndex = true
}

function focusFirstInvalid() {
  const order: Array<{ key: ErrorKey, id: string }> = [
    { key: 'hasAddendum', id: 'sisco-addendum-has' },
    { key: 'addendumIndex', id: 'sisco-addendum-index' },
    { key: 'addendumCode', id: 'sisco-addendum-code' },
    { key: 'addendumType', id: 'sisco-addendum-type-0' },
    { key: 'newAmountIRR', id: 'sisco-addendum-irr' },
    { key: 'currencyUnit', id: 'sisco-addendum-currency' },
    { key: 'newContractDate', id: 'sisco-addendum-date' },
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

function handleSubmit() {
  attempted.value = true

  if (Object.values(errors.value).some(Boolean)) {
    focusFirstInvalid()
    return
  }

  emit('submit', buildPayload())
}

function reset() {
  suppressDirty.value = true
  Object.assign(form, toDraft())
  attempted.value = false
  Object.keys(touched).forEach((key) => {
    touched[key as keyof typeof touched] = false
  })
  nextTick(() => {
    suppressDirty.value = false
  })
}

defineExpose({ reset })

watch(form, () => {
  if (ready.value && !suppressDirty.value) {
    emit('draft', buildPayload())
  }
}, { deep: true })

onMounted(() => {
  ready.value = true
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
        <div>
          <label
            for="sisco-addendum-has"
            class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
          >
            آیا الحاقیه دارد ؟ <span class="text-red-500" aria-hidden="true">*</span>
          </label>
          <select
            id="sisco-addendum-has"
            v-model="form.hasAddendum"
            :class="[
              'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
              errorFor('hasAddendum')
                ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
            ]"
            :aria-invalid="Boolean(errorFor('hasAddendum'))"
            :aria-describedby="errorFor('hasAddendum') ? 'sisco-addendum-has-error' : undefined"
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
            error-id="sisco-addendum-has-error"
            :message="errorFor('hasAddendum')"
          />
        </div>

        <template v-if="hasAddendum">
          <!-- الحاقیه شماره -->
          <div>
            <label
              for="sisco-addendum-index"
              class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
            >
              الحاقیه شماره <span class="text-red-500" aria-hidden="true">*</span>
            </label>
            <select
              id="sisco-addendum-index"
              :value="form.addendumIndex === null ? '' : String(form.addendumIndex)"
              :class="[
                'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
                errorFor('addendumIndex')
                  ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                  : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
              ]"
              :aria-invalid="Boolean(errorFor('addendumIndex'))"
              :aria-describedby="errorFor('addendumIndex') ? 'sisco-addendum-index-error' : undefined"
              @change="onAddendumIndexChange"
            >
              <option value="" disabled>
                انتخاب کنید
              </option>
              <option v-for="number in ADDENDUM_NUMBERS" :key="number" :value="String(number)">
                {{ number.toLocaleString('fa-IR') }}
              </option>
            </select>
            <FormFieldError
              error-id="sisco-addendum-index-error"
              :message="errorFor('addendumIndex')"
            />
          </div>

          <!-- شماره الحاقیه -->
          <div>
            <label
              for="sisco-addendum-code"
              class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
            >
              شماره الحاقیه <span class="text-red-500" aria-hidden="true">*</span>
            </label>
            <input
              id="sisco-addendum-code"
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
              :aria-describedby="errorFor('addendumCode') ? 'sisco-addendum-code-error' : undefined"
              @blur="touched.addendumCode = true"
            >
            <FormFieldError
              error-id="sisco-addendum-code-error"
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
              :aria-describedby="errorFor('addendumType') ? 'sisco-addendum-type-error' : undefined"
              class="flex flex-wrap gap-3"
            >
              <label
                v-for="(type, index) in ADDENDUM_TYPES"
                :key="type"
                :for="`sisco-addendum-type-${index}`"
                class="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm text-slate-700 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <input
                  :id="`sisco-addendum-type-${index}`"
                  v-model="form.addendumType"
                  type="radio"
                  name="sisco-addendum-type"
                  :value="type"
                  class="h-4 w-4 accent-slate-900"
                  @change="touched.addendumType = true"
                >
                <span>{{ type }}</span>
              </label>
            </div>
            <FormFieldError
              error-id="sisco-addendum-type-error"
              :message="errorFor('addendumType')"
            />
          </div>

          <!-- مبلغ جدید قرارداد (ریالی / ریالی-زمانی) -->
          <div v-if="needsAmount" class="sm:col-span-2">
            <CurrencyAmountFields
              id-prefix="sisco-addendum"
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
            id="sisco-addendum-date"
            :model-value="form.newContractDate"
            label="تاریخ جدید قرارداد"
            required
            :error="errorFor('newContractDate')"
            error-id="sisco-addendum-date-error"
            @update:model-value="form.newContractDate = $event"
            @blur="touched.newContractDate = true"
          />
        </template>
      </div>

      <div class="mt-5 flex items-center justify-between">
        <button
          type="submit"
          class="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-6 py-2.5 text-sm font-medium text-white transition-colors hover:bg-slate-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 dark:bg-slate-100 dark:text-slate-900 dark:hover:bg-white"
        >
          ارسال
        </button>

        <button
          v-if="showPrevious"
          type="button"
          class="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          @click="emit('previous')"
        >
          صفحه قبل
        </button>
      </div>
    </form>
  </section>
</template>
