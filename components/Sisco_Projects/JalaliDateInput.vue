<script setup lang="ts">
import { computed } from 'vue'
import { DatePicker } from 'v-calendars'
import 'v-calendars/dist/style.css'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'

/**
 * ورودی تاریخ شمسی (جلالی).
 * هم‌راستا با date-picker موجود در پروژه: locale فارسی روی تقویم پارسی می‌نشیند
 * و مقدار خروجی یک Date است که فقط در حافظه‌ی کلاینت نگهداری می‌شود.
 */
const props = withDefaults(
  defineProps<{
    /** شناسه‌ی یکتا برای اتصال label و پیام خطا */
    id: string
    /** برچسب فیلد */
    label: string
    /** تاریخ انتخاب‌شده */
    modelValue?: Date | null
    /** آیا فیلد الزامی است */
    required?: boolean
    /** پیام خطای نمایش‌داده‌شده زیر فیلد */
    error?: string
    /** شناسه‌ی پیام خطا برای aria-describedby */
    errorId?: string
    /** متن راهنمای داخل فیلد */
    placeholder?: string
  }>(),
  {
    modelValue: null,
    required: false,
    error: '',
    errorId: '',
    placeholder: '۱۴۰۳-۰۵-۱۲',
  },
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: Date | null): void
  (e: 'blur'): void
}>()

/** الگوی تاریخ، هم‌سو با الگوی date-input موجود در پروژه */
const datePickerMasks = { input: 'YYYY-MM-DD' }

const baseFieldClass = [
  'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors',
  'placeholder:text-slate-400 focus:outline-none focus:ring-2',
  'dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500',
].join(' ')

const inputClass = computed(() =>
  [
    baseFieldClass,
    props.error
      ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
      : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
  ].join(' '),
)

function onUpdate(value: Date | null) {
  emit('update:modelValue', value)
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

    <DatePicker
      :model-value="modelValue"
      :masks="datePickerMasks"
      locale="fa"
      @update:model-value="onUpdate"
    >
      <template #default="{ inputValue, inputEvents }">
        <input
          :id="id"
          dir="ltr"
          type="text"
          autocomplete="off"
          :placeholder="placeholder"
          :value="inputValue"
          :class="inputClass"
          :aria-invalid="Boolean(error)"
          :aria-describedby="error && errorId ? errorId : undefined"
          v-on="inputEvents"
          @blur="emit('blur')"
        >
      </template>
    </DatePicker>

    <FormFieldError :error-id="errorId" :message="error" />
  </div>
</template>
