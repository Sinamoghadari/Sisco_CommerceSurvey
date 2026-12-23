<script setup lang="ts">
import { nextTick, ref } from 'vue'
import ContractDefinition from '~/components/Sisco_Projects/ContractDefinition.vue'
import ContractViewer from '~/components/Sisco_Projects/ContractViewer.vue'
import ReportConfirmationModal from '~/components/Sisco_Projects/ReportConfirmationModal.vue'
import ReportSectionTabs from '~/components/Sisco_Projects/ReportSectionTabs.vue'
import ReportUploadForm from '~/components/Sisco_Projects/ReportUploadForm.vue'
import type { ReportKind } from '~/composables/Sisco_Projects/useReportFiles'

// تنظیمات متای صفحه
definePageMeta({
  layout: 'sisco-projects',
  title: 'گزارش‌های پروژه‌ها',
})

type ReportSectionId = 'contract' | 'viewer' | 'financial' | 'progress' | 'budget'

/**
 * این صفحه فقط سمت کلاینت است:
 * state بخش فعال، تاریخ، فایل و وضعیت تأیید در حافظه‌ی کلاینت نگهداری می‌شود
 * و هیچ داده‌ای به سرور ارسال نمی‌شود.
 */
const activeSection = ref<ReportSectionId>('financial')
const isConfirmOpen = ref(false)
const confirmationMessage = ref('')
const pendingKind = ref<ReportKind | null>(null)

const financialFormRef = ref<InstanceType<typeof ReportUploadForm> | null>(null)
const progressFormRef = ref<InstanceType<typeof ReportUploadForm> | null>(null)

function onFormSubmit(payload: { kind: ReportKind, date: Date, fileName: string }) {
  pendingKind.value = payload.kind
  isConfirmOpen.value = true
}

async function onConfirm() {
  const kind = pendingKind.value
  isConfirmOpen.value = false

  if (kind === 'financial') {
    confirmationMessage.value = 'گزارش مالی پروژه‌ها ثبت شد. این اطلاعات فقط در حافظه‌ی کلاینت نگهداری می‌شود و به سرور ارسال نشده است.'
    financialFormRef.value?.reset()
  }
  else if (kind === 'progress') {
    confirmationMessage.value = 'گزارش پیشرفت پروژه‌ها ثبت شد. این اطلاعات فقط در حافظه‌ی کلاینت نگهداری می‌شود و به سرور ارسال نشده است.'
    progressFormRef.value?.reset()
  }

  await nextTick()
}

function onCancelConfirm() {
  isConfirmOpen.value = false
}

function dismissConfirmation() {
  confirmationMessage.value = ''
}
</script>

<template>
  <div class="w-full">
    <!-- سرتیتر صفحه -->
    <div class="mb-6 flex items-center gap-3">
      <span
        class="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-xl bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900"
      >
        <Icon icon="lucide:clipboard-list" class="h-5 w-5" aria-hidden="true" />
      </span>
      <div>
        <h1 class="text-xl font-bold text-slate-900 dark:text-white sm:text-2xl">
          گزارش‌های پروژه‌ها
        </h1>
        <p class="mt-0.5 text-sm text-slate-500 dark:text-slate-400">
          سامانه‌ی کنترل پروژه‌ها – شرکت فولاد سیرجان ایرانیان
        </p>
      </div>
    </div>

    <div class="rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <!-- ناوبری بخش‌ها -->
      <div class="border-b border-slate-200 px-4 py-3 dark:border-slate-800 sm:px-6">
        <ReportSectionTabs v-model="activeSection" />
      </div>

      <div class="px-4 py-5 sm:px-6 sm:py-6">
        <!-- بخش تعریف قرارداد -->
        <ContractDefinition v-if="activeSection === 'contract'" />

        <!-- بخش مشاهده قراردادها -->
        <ContractViewer v-else-if="activeSection === 'viewer'" />

        <!-- بخش ۱: گزارش مالی پروژه‌ها -->
        <ReportUploadForm
          v-if="activeSection === 'financial'"
          :id="'sisco-report-section-financial'"
          ref="financialFormRef"
          kind="financial"
          title="گزارش مالی پروژه ها"
          file-label="گزارش مالی"
          file-hint="تنها یک فایل با فرمت Excel (.xls یا .xlsx) قابل انتخاب است. فایل فقط نامش در این صفحه نمایش داده می‌شود و بارگذاری نمی‌شود."
          @submit="onFormSubmit"
        />

        <!-- بخش ۲: گزارش پیشرفت پروژه‌ها -->
        <ReportUploadForm
          v-else-if="activeSection === 'progress'"
          :id="'sisco-report-section-progress'"
          ref="progressFormRef"
          kind="progress"
          title="گزارش پیشرفت پروژه ها"
          file-label="گزارش پیشرفت پروژه"
          file-hint="تنها یک فایل با فرمت Microsoft Project (.mpp) قابل انتخاب است. فایل فقط نامش در این صفحه نمایش داده می‌شود و بارگذاری نمی‌شود."
          @submit="onFormSubmit"
        />

        <!--
          بخش ۳: گزارش بودجه
          در حال حاضر خالی است و هیچ فرم، جدول یا منطقی برای آن پیاده‌سازی نشده است.
        -->
        <div
          v-else
          id="sisco-report-section-budget"
          role="tabpanel"
          aria-labelledby="sisco-report-tab-budget"
          class="min-h-[12rem]"
        />
      </div>
    </div>

    <!-- پیام تأیید ثبت (فقط سمت کلاینت) -->
    <div
      v-if="confirmationMessage"
      role="status"
      class="mt-4 flex items-start justify-between gap-3 rounded-lg border border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
    >
      <span class="flex items-start gap-2">
        <Icon icon="lucide:check" class="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
        <span>{{ confirmationMessage }}</span>
      </span>
      <button
        type="button"
        class="flex-shrink-0 rounded p-1 text-slate-400 transition-colors hover:bg-slate-200 hover:text-slate-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30 dark:hover:bg-slate-800"
        aria-label="بستن پیام"
        @click="dismissConfirmation"
      >
        <Icon icon="lucide:x" class="h-4 w-4" aria-hidden="true" />
      </button>
    </div>

    <!-- مودال تأیید ارسال گزارش -->
    <ReportConfirmationModal
      :open="isConfirmOpen"
      @confirm="onConfirm"
      @cancel="onCancelConfirm"
    />
  </div>
</template>
