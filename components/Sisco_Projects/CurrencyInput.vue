<script setup lang="ts">
import { ref, watch } from 'vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'
import { formatThousands, toRawInteger } from '~/composables/Sisco_Projects/useCurrencyFormatter'

/**
 * ورودی عددی با نمایش جداکننده هزارگان.
 * مقدار نگهداری‌شده (modelValue) همیشه عدد خام بدون جداکننده است.
 */
const props = withDefaults(
  defineProps<{
    /** شناسه‌ی یکتا برای اتصال label و پیام خطا */
    id: string
    /** برچسب فیلد */
    label: string
    /** مقدار عددی خام */
    modelValue?: number | null
    /** آیا فیلد الزامی است */
    required?: boolean
    /** پیام خطا */
    error?: string
    /** شناسه‌ی پیام خطا */
    errorId?: string
    /** متن راهنمای داخل فیلد */
    placeholder?: string
  }>(),
  {
    modelValue: null,
    required: false,
    error: '',
    errorId: '',
    placeholder: '',
  },
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: number | null): void
}>()

const display = ref(props.modelValue === null ? '' : formatThousands(props.modelValue))

watch(() => props.modelValue, (value) => {
  display.value = value === null ? '' : formatThousands(value)
})

function onInput(event: Event) {
  const target = event.target as HTMLInputElement
  const raw = toRawInteger(target.value)
  display.value = raw === null ? '' : formatThousands(raw)
  target.value = display.value
  emit('update:modelValue', raw)
}
</script>

<template>
  <div>
    <label
      :for="id"
      class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
    >
      {{ label }}
      <span v-if="required" class="text-red-500" aria-hidden="true">*</span>
    </label>

    <input
      :id="id"
      type="text"
      inputmode="numeric"
      dir="ltr"
      autocomplete="off"
      :value="display"
      :placeholder="placeholder"
      :class="[
        'w-full rounded-lg border bg-white px-4 py-2.5 text-left text-sm text-slate-700 shadow-sm transition-colors placeholder:text-slate-400 focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500',
        error
          ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
          : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
      ]"
      :aria-invalid="Boolean(error)"
      :aria-describedby="error && errorId ? errorId : undefined"
      @input="onInput"
    >

    <FormFieldError :error-id="errorId" :message="error" />
  </div>
</template>
