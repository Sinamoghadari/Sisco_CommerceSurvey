<script setup lang="ts">
import { computed } from 'vue'
import { formatThousands } from '~/composables/Sisco_Projects/useCurrencyFormatter'
import type { AddendumPayload } from '~/composables/Sisco_Projects/useContractStore'

/** کارت خواندنی برای پیش‌نمایش جزئیات یک الحاقیه */
const props = defineProps<{
  addendum: AddendumPayload | null
}>()

const rows = computed<Array<{ label: string, value: string }>>(() => {
  const addendum = props.addendum
  if (!addendum) {
    return []
  }

  const items: Array<{ label: string, value: string }> = [
    { label: 'شماره الحاقیه', value: addendum.addendumIndex === null ? '-' : `#${addendum.addendumIndex}` },
    { label: 'کد الحاقیه', value: addendum.addendumCode || '-' },
    { label: 'نوع الحاقیه', value: addendum.addendumType || '-' },
  ]

  if (addendum.addendumType === 'ریالی' || addendum.addendumType === 'ریالی-زمانی') {
    items.push({
      label: 'مبلغ ریالی',
      value: addendum.newAmountIRR === null ? '-' : formatThousands(addendum.newAmountIRR),
    })
    items.push({
      label: 'مبلغ ارزی',
      value: addendum.newAmountForeign === null
        ? '-'
        : `${formatThousands(addendum.newAmountForeign)} ${addendum.currencyUnit ?? ''}`.trim(),
    })
  }

  if (addendum.addendumType === 'زمانی' || addendum.addendumType === 'ریالی-زمانی') {
    items.push({ label: 'تاریخ جدید قرارداد', value: addendum.newContractDate || '-' })
  }

  return items
})
</script>

<template>
  <div
    v-if="addendum"
    class="rounded-lg border border-slate-200 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-800/60"
  >
    <div class="mb-3 flex items-center gap-2">
      <Icon icon="lucide:file-text" class="h-4 w-4 text-slate-500" aria-hidden="true" />
      <h4 class="text-sm font-bold text-slate-800 dark:text-slate-100">
        پیش‌نمایش الحاقیه
      </h4>
    </div>

    <dl class="grid grid-cols-1 gap-x-6 gap-y-2 sm:grid-cols-2">
      <div
        v-for="row in rows"
        :key="row.label"
        class="flex items-start justify-between gap-3 border-b border-slate-200/70 pb-1.5 dark:border-slate-700/70"
      >
        <dt class="text-xs text-slate-500 dark:text-slate-400">{{ row.label }}</dt>
        <dd class="text-xs font-semibold text-slate-800 dark:text-slate-100">{{ row.value }}</dd>
      </div>
    </dl>
  </div>
</template>
