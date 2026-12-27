<script setup lang="ts">
import { computed } from 'vue'
import CurrencyInput from '~/components/Sisco_Projects/CurrencyInput.vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'
import { onMounted, ref } from 'vue'
import { CURRENCY_UNITS, useContractStore, type CurrencyUnit } from '~/composables/Sisco_Projects/useContractStore'

/**
 * گروه «مبلغ قرارداد» با دو بخش ریالی و ارزی.
 * «واحد ارز» فقط زمانی نمایش داده می‌شود که مقدار ارزی بیشتر از صفر باشد.
 */
const props = withDefaults(
  defineProps<{
    /** پیشوند شناسه‌ها برای یکتایی در صفحه */
    idPrefix: string
    /** عنوان گروه */
    groupLabel: string
    /** مبلغ ریالی (خام) */
    irr: number | null
    /** مبلغ ارزی (خام) */
    foreign: number | null
    /** واحد ارز */
    currency: CurrencyUnit | null
    irrError?: string
    foreignError?: string
    currencyError?: string
    /** آیا بخش ارزی نمایش داده شود */
    showForeign?: boolean
  }>(),
  {
    irrError: '',
    foreignError: '',
    currencyError: '',
    showForeign: true,
  },
)

const store = useContractStore()
const currencyOptions = ref<string[]>([...CURRENCY_UNITS])

onMounted(async () => {
  currencyOptions.value = await store.listCurrencyUnits()
})

const emit = defineEmits<{
  (e: 'update:irr', value: number | null): void
  (e: 'update:foreign', value: number | null): void
  (e: 'update:currency', value: CurrencyUnit | null): void
}>()

const showCurrency = computed(() => props.showForeign && (props.foreign ?? 0) > 0)

function onCurrencyChange(event: Event) {
  const value = (event.target as HTMLSelectElement).value as CurrencyUnit | ''
  emit('update:currency', value || null)
}
</script>

<template>
  <fieldset>
    <legend class="mb-2 text-sm font-bold text-slate-700 dark:text-slate-300">
      {{ groupLabel }}
    </legend>

    <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <CurrencyInput
        :id="`${idPrefix}-irr`"
        label="ریالی"
        :model-value="irr"
        required
        :error="irrError"
        :error-id="`${idPrefix}-irr-error`"
        @update:model-value="emit('update:irr', $event)"
      />

      <CurrencyInput
        v-if="showForeign"
        :id="`${idPrefix}-foreign`"
        label="ارزی"
        :model-value="foreign"
        :error="foreignError"
        :error-id="`${idPrefix}-foreign-error`"
        @update:model-value="emit('update:foreign', $event)"
      />

      <div v-if="showCurrency">
        <label
          :for="`${idPrefix}-currency`"
          class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
        >
          واحد ارز <span class="text-red-500" aria-hidden="true">*</span>
        </label>

        <select
          :id="`${idPrefix}-currency`"
          :value="currency || ''"
          :class="[
            'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
            currencyError
              ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
              : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
          ]"
          :aria-invalid="Boolean(currencyError)"
          :aria-describedby="currencyError ? `${idPrefix}-currency-error` : undefined"
          @change="onCurrencyChange"
        >
          <option value="" disabled>
            انتخاب کنید
          </option>
          <option v-for="unit in currencyOptions" :key="unit" :value="unit">
            {{ unit }}
          </option>
        </select>

        <FormFieldError :error-id="`${idPrefix}-currency-error`" :message="currencyError" />
      </div>
    </div>
  </fieldset>
</template>
