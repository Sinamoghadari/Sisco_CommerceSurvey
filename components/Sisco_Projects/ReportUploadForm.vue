<script setup lang="ts">
import { computed, ref } from 'vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'
import JalaliDateInput from '~/components/Sisco_Projects/JalaliDateInput.vue'
import {
  MULTIPLE_FILES_MESSAGE,
  REQUIRED_DATE_MESSAGE,
  REQUIRED_FILE_MESSAGE,
  acceptForReport,
  validateReportFile,
  type ReportKind,
} from '~/composables/Sisco_Projects/useReportFiles'

/**
 * فرم مشترک گزارش‌ها (مالی / پیشرفت پروژه).
 * فقط state و اعتبارسنجی سمت کلاینت؛ هیچ فایلی بارگذاری یا به سرور ارسال نمی‌شود.
 */
const props = defineProps<{
  /** شناسه‌ی یکتای بخش برای aria-controls تب‌ها */
  id: string
  /** نوع گزارش که قوانین فایل را تعیین می‌کند */
  kind: ReportKind
  /** عنوان بخش */
  title: string
  /** برچسب فیلد فایل */
  fileLabel: string
  /** متن راهنمای فایل */
  fileHint: string
}>()

const emit = defineEmits<{
  (e: 'submit', payload: { kind: ReportKind, date: Date, fileName: string }): void
}>()

const date = ref<Date | null>(null)
const file = ref<File | null>(null)
const fileError = ref('')
const attempted = ref(false)
const dateTouched = ref(false)
const fileTouched = ref(false)

const fileInputRef = ref<HTMLInputElement | null>(null)

const dateInputId = computed(() => `sisco-report-${props.kind}-date`)
const fileInputId = computed(() => `sisco-report-${props.kind}-file`)
const dateErrorId = computed(() => `${dateInputId.value}-error`)
const fileErrorId = computed(() => `${fileInputId.value}-error`)

const accept = computed(() => acceptForReport(props.kind))

const dateError = computed(() => {
  if (!attempted.value && !dateTouched.value) {
    return ''
  }
  return date.value ? '' : REQUIRED_DATE_MESSAGE
})

const fileErrorMessage = computed(() => {
  if (fileError.value) {
    return fileError.value
  }
  if (!attempted.value && !fileTouched.value) {
    return ''
  }
  return file.value ? '' : REQUIRED_FILE_MESSAGE
})

function onDateChange(value: Date | null) {
  date.value = value
  dateTouched.value = true
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const files = input.files

  fileTouched.value = true
  fileError.value = ''

  if (!files || files.length === 0) {
    file.value = null
    return
  }

  if (files.length > 1) {
    fileError.value = MULTIPLE_FILES_MESSAGE
    file.value = null
    input.value = ''
    return
  }

  const error = validateReportFile(files[0], props.kind)
  if (error) {
    fileError.value = error
    file.value = null
    input.value = ''
    return
  }

  file.value = files[0]
  // بازنشانی مقدار input تا انتخاب دوباره‌ی همان فایل نیز رویداد change تولید شود
  input.value = ''
}

function clearFile() {
  file.value = null
  fileError.value = ''
  fileTouched.value = false
  if (fileInputRef.value) {
    fileInputRef.value.value = ''
  }
}

function handleSubmit() {
  attempted.value = true

  if (!date.value || !file.value || fileError.value) {
    if (!date.value) {
      document.getElementById(dateInputId.value)?.focus()
    }
    else if (!file.value) {
      fileInputRef.value?.focus()
    }
    return
  }

  emit('submit', {
    kind: props.kind,
    date: date.value,
    fileName: file.value.name,
  })
}

function reset() {
  date.value = null
  file.value = null
  fileError.value = ''
  attempted.value = false
  dateTouched.value = false
  fileTouched.value = false
  if (fileInputRef.value) {
    fileInputRef.value.value = ''
  }
}

defineExpose({ reset })
</script>

<template>
  <section
    :id="id"
    role="tabpanel"
    :aria-labelledby="`sisco-report-tab-${kind}`"
  >
    <div class="mb-4 flex items-center gap-2">
      <span
        class="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200"
      >
        <Icon
          :icon="kind === 'financial' ? 'lucide:file-text' : 'lucide:trending-up'"
          class="h-4 w-4"
          aria-hidden="true"
        />
      </span>
      <h2
        :id="`sisco-report-${kind}-title`"
        class="text-base font-bold text-slate-900 dark:text-white sm:text-lg"
      >
        {{ title }}
      </h2>
    </div>

    <form novalidate @submit.prevent="handleSubmit">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <!-- تاریخ گزارش -->
        <JalaliDateInput
          :id="dateInputId"
          :model-value="date"
          label="تاریخ گزارش"
          required
          :error="dateError"
          :error-id="dateErrorId"
          @update:model-value="onDateChange"
          @blur="dateTouched = true"
        />

        <!-- فایل گزارش -->
        <div>
          <label
            :for="fileInputId"
            class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
          >
            {{ fileLabel }} <span class="text-red-500" aria-hidden="true">*</span>
          </label>

          <div
            class="rounded-lg border border-dashed p-3"
            :class="fileErrorMessage
              ? 'border-red-400 dark:border-red-500/70'
              : 'border-slate-300 dark:border-slate-700'"
          >
            <div class="flex flex-col gap-2 sm:flex-row sm:items-center">
              <label
                :for="fileInputId"
                class="inline-flex cursor-pointer items-center justify-center gap-2 rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-100 focus-within:ring-2 focus-within:ring-slate-900/20 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              >
                <Icon icon="lucide:paperclip" class="h-4 w-4" aria-hidden="true" />
                انتخاب فایل
              </label>

              <input
                :id="fileInputId"
                ref="fileInputRef"
                type="file"
                class="sr-only"
                :accept="accept"
                :aria-invalid="Boolean(fileErrorMessage)"
                :aria-describedby="fileErrorMessage ? fileErrorId : undefined"
                @change="onFileChange"
              >

              <div class="flex min-w-0 flex-1 items-center gap-2 text-xs sm:text-sm">
                <span
                  v-if="file"
                  class="truncate text-slate-700 dark:text-slate-200"
                  :title="file.name"
                >
                  {{ file.name }}
                </span>
                <span v-else class="text-slate-400 dark:text-slate-500">
                  فایلی انتخاب نشده است
                </span>

                <button
                  v-if="file"
                  type="button"
                  class="flex-shrink-0 rounded px-2 py-1 text-xs font-medium text-red-500 transition-colors hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-500/10"
                  @click="clearFile"
                >
                  حذف فایل
                </button>
              </div>
            </div>

            <p class="mt-2 text-[11px] leading-5 text-slate-500 dark:text-slate-400">
              {{ fileHint }}
            </p>
          </div>

          <FormFieldError :error-id="fileErrorId" :message="fileErrorMessage" />
        </div>
      </div>

      <div class="mt-5 flex items-center justify-end">
        <button
          type="submit"
          class="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-6 py-2.5 text-sm font-medium text-white transition-colors hover:bg-slate-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-slate-100 dark:text-slate-900 dark:hover:bg-white"
        >
          ثبت گزارش
        </button>
      </div>
    </form>
  </section>
</template>
