<script setup lang="ts">
type ReportSectionId = 'contract' | 'viewer' | 'financial' | 'progress' | 'budget'

/**
 * ناوبری بخش‌های گزارش (تب‌ها).
 * تب فعال با aria-selected و استایل مشخص دیده می‌شود و با کیبورد نیز قابل استفاده است.
 */
const props = defineProps<{
  modelValue: ReportSectionId
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: ReportSectionId): void
}>()

const sections: Array<{ id: ReportSectionId, label: string, icon: string }> = [
  { id: 'contract', label: 'تعریف قرارداد', icon: 'lucide:file-signature' },
  { id: 'viewer', label: 'مشاهده قراردادها', icon: 'lucide:eye' },
  { id: 'financial', label: 'گزارش مالی پروژه ها', icon: 'lucide:file-text' },
  { id: 'progress', label: 'گزارش پیشرفت پروژه ها', icon: 'lucide:trending-up' },
  { id: 'budget', label: 'گزارش بودجه', icon: 'lucide:wallet' },
]

/** ارجاع به دکمه‌های تب برای مدیریت فوکوس با کیبورد */
const tabRefs: Array<HTMLButtonElement | null> = []

function select(id: ReportSectionId) {
  emit('update:modelValue', id)
}

/** پیمایش با کلیدهای جهت‌دار، Home و End (راست‌به‌چپ) */
function onKeydown(event: KeyboardEvent, index: number) {
  let nextIndex: number | null = null

  if (event.key === 'ArrowLeft') {
    nextIndex = (index + 1) % sections.length
  }
  else if (event.key === 'ArrowRight') {
    nextIndex = (index - 1 + sections.length) % sections.length
  }
  else if (event.key === 'Home') {
    nextIndex = 0
  }
  else if (event.key === 'End') {
    nextIndex = sections.length - 1
  }

  if (nextIndex === null) {
    return
  }

  event.preventDefault()
  emit('update:modelValue', sections[nextIndex].id)
  tabRefs[nextIndex]?.focus()
}
</script>

<template>
  <div role="tablist" aria-label="بخش‌های گزارش" class="overflow-x-auto">
    <div
      class="flex min-w-max items-center gap-1 border-b border-slate-200 dark:border-slate-800"
    >
      <button
        v-for="(section, index) in sections"
        :key="section.id"
        :id="`sisco-report-tab-${section.id}`"
        :ref="element => { tabRefs[index] = (element as HTMLButtonElement | null) }"
        type="button"
        role="tab"
        :aria-selected="props.modelValue === section.id"
        :aria-controls="`sisco-report-section-${section.id}`"
        :tabindex="props.modelValue === section.id ? 0 : -1"
        :class="[
          'flex items-center gap-2 whitespace-nowrap border-b-2 px-4 py-2.5 text-sm font-medium transition-colors',
          'focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30',
          props.modelValue === section.id
            ? 'border-slate-900 text-slate-900 dark:border-slate-100 dark:text-white'
            : 'border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200',
        ]"
        @click="select(section.id)"
        @keydown="onKeydown($event, index)"
      >
        <Icon :icon="section.icon" class="h-4 w-4" aria-hidden="true" />
        <span>{{ section.label }}</span>
      </button>
    </div>
  </div>
</template>
