<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import CurrencyAmountFields from '~/components/Sisco_Projects/CurrencyAmountFields.vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'
import JalaliDateInput from '~/components/Sisco_Projects/JalaliDateInput.vue'
import { PRIMARY_BUTTON, SECONDARY_BUTTON } from '~/composables/Sisco_Projects/useButtonStyles'
import {
  isoToDate,
  toIsoDate,
  type InitialContractPayload,
} from '~/composables/Sisco_Projects/useContractStore'

type InitialContractDraft = Omit<InitialContractPayload, 'startDate' | 'endDate' | 'handoverDate'> & {
  startDate: Date | null
  endDate: Date | null
  handoverDate: Date | null
}

/**
 * فرم «قرارداد اولیه».
 * مقادیر عددی به‌صورت عدد خام نگهداری می‌شوند؛ تاریخ‌ها به‌صورت Date در state هستند.
 * ارسال فقط داده را به مرحله‌ی والد برمی‌گرداند (بدون مودال و بدون JSON).
 */
const props = withDefaults(
  defineProps<{
    /** مقادیر ذخیره‌شده‌ی قبلی برای بازبینی/ویرایش */
    initial?: InitialContractPayload | null
    /** نمایش دکمه‌ی «صفحه قبل» */
    showPrevious?: boolean
    /** پنهان کردن دکمه‌های اقدام (برای استفاده‌ی درون‌خطی در «مشاهده قراردادها») */
    hideActions?: boolean
    /** پیشوند شناسه‌ها تا چند نمونه از فرم کنار هم قابل استفاده باشند */
    idPrefix?: string
  }>(),
  {
    initial: null,
    showPrevious: false,
    hideActions: false,
    idPrefix: 'sisco-contract',
  },
)

const emit = defineEmits<{
  (e: 'submit', payload: InitialContractPayload): void
  (e: 'draft', payload: InitialContractPayload): void
  (e: 'previous'): void
}>()

function toDraft(): InitialContractDraft {
  const saved = props.initial
  return {
    contractNumber: saved?.contractNumber ?? '',
    contractName: saved?.contractName ?? '',
    amountIRR: saved?.amountIRR ?? null,
    amountForeign: saved?.amountForeign ?? null,
    currencyUnit: saved?.currencyUnit ?? null,
    startDate: isoToDate(saved?.startDate),
    endDate: isoToDate(saved?.endDate),
    handoverDate: isoToDate(saved?.handoverDate),
  }
}

const form = reactive<InitialContractDraft>(toDraft())

const attempted = ref(false)
const ready = ref(false)
const suppressDirty = ref(false)

/** شناسه‌های یکتای فرم بر اساس idPrefix */
const ids = computed(() => ({
  number: `${props.idPrefix}-number`,
  name: `${props.idPrefix}-name`,
  irr: `${props.idPrefix}-irr`,
  currency: `${props.idPrefix}-currency`,
  start: `${props.idPrefix}-start`,
  end: `${props.idPrefix}-end`,
  handover: `${props.idPrefix}-handover`,
}))

const touched = reactive({
  contractNumber: false,
  contractName: false,
  amountIRR: false,
  currencyUnit: false,
  startDate: false,
  endDate: false,
  handoverDate: false,
})

const errors = computed(() => ({
  contractNumber: form.contractNumber.trim() ? '' : 'شماره قرارداد الزامی است.',
  contractName: form.contractName.trim() ? '' : 'نام قرارداد الزامی است.',
  amountIRR: form.amountIRR === null ? 'مبلغ ریالی الزامی است.' : '',
  currencyUnit: (form.amountForeign ?? 0) > 0 && !form.currencyUnit
    ? 'انتخاب واحد ارز الزامی است.'
    : '',
  startDate: form.startDate ? '' : 'تاریخ شروع قرارداد الزامی است.',
  endDate: form.endDate ? '' : 'تاریخ پایان قرارداد الزامی است.',
  handoverDate: form.handoverDate ? '' : 'تاریخ تحویل زمین الزامی است.',
}))

type ErrorKey = keyof typeof errors.value

function errorFor(key: ErrorKey): string {
  if (!attempted.value && !touched[key]) {
    return ''
  }
  return errors.value[key]
}

function focusFirstInvalid() {
  const order: Array<{ key: ErrorKey, id: string }> = [
    { key: 'contractNumber', id: ids.value.number },
    { key: 'contractName', id: ids.value.name },
    { key: 'amountIRR', id: ids.value.irr },
    { key: 'currencyUnit', id: ids.value.currency },
    { key: 'startDate', id: ids.value.start },
    { key: 'endDate', id: ids.value.end },
    { key: 'handoverDate', id: ids.value.handover },
  ]

  const target = order.find(item => errors.value[item.key])
  if (target) {
    document.getElementById(target.id)?.focus()
  }
}

function buildPayload(): InitialContractPayload {
  return {
    contractNumber: form.contractNumber.trim(),
    contractName: form.contractName.trim(),
    amountIRR: form.amountIRR,
    amountForeign: form.amountForeign,
    currencyUnit: form.currencyUnit,
    startDate: toIsoDate(form.startDate),
    endDate: toIsoDate(form.endDate),
    handoverDate: toIsoDate(form.handoverDate),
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

defineExpose({ reset, validate, getPayload: buildPayload })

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
    id="sisco-contract-panel-initial"
    role="tabpanel"
    aria-labelledby="sisco-contract-tab-initial"
  >
    <form novalidate @submit.prevent="handleSubmit">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <!-- شماره قرارداد -->
        <div>
          <label
            :for="ids.number"
            class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
          >
            شماره قرارداد <span class="text-red-500" aria-hidden="true">*</span>
          </label>
          <input
            :id="ids.number"
            v-model="form.contractNumber"
            type="text"
            autocomplete="off"
            placeholder="SI03201"
            :class="[
              'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors placeholder:text-slate-400 focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500',
              errorFor('contractNumber')
                ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
            ]"
            :aria-invalid="Boolean(errorFor('contractNumber'))"
            :aria-describedby="errorFor('contractNumber') ? `${ids.number}-error` : undefined"
            @blur="touched.contractNumber = true"
          >
          <FormFieldError
            :error-id="`${ids.number}-error`"
            :message="errorFor('contractNumber')"
          />
        </div>

        <!-- نام قرارداد -->
        <div>
          <label
            :for="ids.name"
            class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
          >
            نام قرارداد <span class="text-red-500" aria-hidden="true">*</span>
          </label>
          <input
            :id="ids.name"
            v-model="form.contractName"
            type="text"
            autocomplete="off"
            placeholder="نام قرارداد"
            :class="[
              'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors placeholder:text-slate-400 focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500',
              errorFor('contractName')
                ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
            ]"
            :aria-invalid="Boolean(errorFor('contractName'))"
            :aria-describedby="errorFor('contractName') ? `${ids.name}-error` : undefined"
            @blur="touched.contractName = true"
          >
          <FormFieldError
            :error-id="`${ids.name}-error`"
            :message="errorFor('contractName')"
          />
        </div>

        <!-- مبلغ اولیه قرارداد -->
        <div class="sm:col-span-2">
          <CurrencyAmountFields
            :id-prefix="props.idPrefix"
            group-label="مبلغ اولیه قرارداد"
            :irr="form.amountIRR"
            :foreign="form.amountForeign"
            :currency="form.currencyUnit"
            :irr-error="errorFor('amountIRR')"
            :currency-error="errorFor('currencyUnit')"
            @update:irr="form.amountIRR = $event"
            @update:foreign="form.amountForeign = $event"
            @update:currency="form.currencyUnit = $event"
          />
        </div>

        <!-- تاریخ شروع قرارداد -->
        <JalaliDateInput
          :id="ids.start"
          :model-value="form.startDate"
          label="تاریخ شروع قرارداد"
          required
          :error="errorFor('startDate')"
          :error-id="`${ids.start}-error`"
          @update:model-value="form.startDate = $event"
          @blur="touched.startDate = true"
        />

        <!-- تاریخ پایان قرارداد -->
        <JalaliDateInput
          :id="ids.end"
          :model-value="form.endDate"
          label="تاریخ پایان قرارداد"
          required
          :error="errorFor('endDate')"
          :error-id="`${ids.end}-error`"
          @update:model-value="form.endDate = $event"
          @blur="touched.endDate = true"
        />

        <!-- تاریخ تحویل زمین -->
        <JalaliDateInput
          :id="ids.handover"
          :model-value="form.handoverDate"
          label="تاریخ تحویل زمین"
          required
          placeholder="۱۴۰۵/۰۱/۰۱"
          :error="errorFor('handoverDate')"
          :error-id="`${ids.handover}-error`"
          @update:model-value="form.handoverDate = $event"
          @blur="touched.handoverDate = true"
        />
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
