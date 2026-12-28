<script setup lang="ts">
import { computed } from 'vue'
import { formatThousands } from '~/composables/Sisco_Projects/useCurrencyFormatter'
import {
  formatDurationText,
  formatJalaliDate,
  formatJalaliText,
  type InitialContractPayload,
  type NestedAddendum,
  type NestedReplan,
} from '~/composables/Sisco_Projects/useContractStore'

/** جدول خلاصه‌ی مراحل تکمیل‌شده‌ی «تعریف قرارداد» (فقط نمایش) */
const props = withDefaults(
  defineProps<{
    initial: InitialContractPayload | null
    addenda?: NestedAddendum[]
    replans?: NestedReplan[]
  }>(),
  {
    addenda: () => [],
    replans: () => [],
  },
)

interface SummaryRow {
  key: string
  title: string
  details: Array<{ label: string, value: string }>
}

function formatAmount(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return '-'
  }
  return formatThousands(value) || '0'
}

const rows = computed<SummaryRow[]>(() => {
  const result: SummaryRow[] = []

  if (props.initial) {
    const item = props.initial
    const details: Array<{ label: string, value: string }> = [
      { label: 'شماره قرارداد', value: item.contractNumber || '-' },
      { label: 'نام قرارداد', value: item.contractName || '-' },
      { label: 'نام شرکت', value: item.companyName || '-' },
      { label: 'مدت اولیه قرارداد', value: formatDurationText(item.initialDurationMonths, item.initialDurationDays) },
      { label: 'مبلغ ریالی', value: formatAmount(item.amountIRR) },
    ]
    if (item.amountForeign !== null) {
      details.push({
        label: 'مبلغ ارزی',
        value: `${formatAmount(item.amountForeign)} ${item.currencyUnit ?? ''}`.trim(),
      })
    }
    details.push({ label: 'تاریخ شروع', value: formatJalaliDate(item.startDate) })
    details.push({ label: 'تاریخ پایان', value: formatJalaliDate(item.endDate) })
    details.push({ label: 'تاریخ تحویل زمین', value: formatJalaliDate(item.handoverDate) })
    result.push({ key: 'initial', title: 'قرارداد اولیه', details })
  }

  props.addenda.forEach((item, index) => {
    const details: Array<{ label: string, value: string }> = [
      { label: 'الحاقیه شماره', value: item.addendumNumber.toLocaleString('fa-IR') },
      { label: 'شماره الحاقیه', value: item.addendumCode || '-' },
      { label: 'نوع الحاقیه', value: item.addendumType || '-' },
    ]

    if (item.addendumType === 'ریالی' || item.addendumType === 'ریالی-زمانی') {
      details.push({
        label: 'مبلغ ریالی جدید',
        value: formatAmount(item.details.newAmountIRR),
      })
      if ((item.details.newAmountForeign ?? 0) > 0) {
        details.push({
          label: 'مبلغ ارزی جدید',
          value: `${formatAmount(item.details.newAmountForeign)} ${item.details.currencyUnit ?? ''}`.trim(),
        })
      }
    }
    if (item.addendumType === 'زمانی' || item.addendumType === 'ریالی-زمانی') {
      details.push({ label: 'تاریخ جدید قرارداد', value: formatJalaliText(item.details.newContractDate) })
    }

    result.push({
      key: `addendum-${index}`,
      title: `الحاقیه ${item.addendumNumber.toLocaleString('fa-IR')}`,
      details,
    })
  })

  props.replans.forEach((item, index) => {
    const details: Array<{ label: string, value: string }> = [
      { label: 'مربوط به الحاقیه', value: item.isRelatedToAddendum ? 'بله' : 'خیر' },
    ]
    if (item.isRelatedToAddendum && item.relatedAddendumNumber !== null) {
      details.push({
        label: 'شماره الحاقیه',
        value: (item.relatedAddendumNumber ?? 0).toLocaleString('fa-IR'),
      })
    }
    details.push({ label: 'تاریخ replan', value: formatJalaliText(item.replanDate) })

    result.push({
      key: `replan-${index}`,
      title: `replan ${(index + 1).toLocaleString('fa-IR')}`,
      details,
    })
  })

  return result
})
</script>

<template>
  <section aria-labelledby="sisco-contract-summary-title" class="mt-6">
    <div class="mb-3 flex items-center gap-2">
      <Icon name="lucide:clipboard-list" class="h-4 w-4 text-slate-500" aria-hidden="true" />
      <h3 id="sisco-contract-summary-title" class="text-sm font-bold text-slate-800 dark:text-slate-100 sm:text-base">
        خلاصه اطلاعات ثبت‌شده
      </h3>
    </div>

    <div class="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700">
      <table class="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-700">
        <thead class="bg-slate-50 dark:bg-slate-800/60">
          <tr>
            <th scope="col" class="px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              بخش
            </th>
            <th scope="col" class="px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              جزئیات
            </th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-200 bg-white dark:divide-slate-700 dark:bg-slate-900">
          <tr v-for="row in rows" :key="row.key">
            <th scope="row" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-700 dark:text-slate-200">
              {{ row.title }}
            </th>
            <td class="px-4 py-3">
              <dl class="grid grid-cols-1 gap-x-6 gap-y-1 sm:grid-cols-2">
                <div
                  v-for="detail in row.details"
                  :key="detail.label"
                  class="flex items-start gap-2 text-xs"
                >
                  <dt class="text-slate-500 dark:text-slate-400">{{ detail.label }}:</dt>
                  <dd class="font-semibold text-slate-800 dark:text-slate-100">{{ detail.value }}</dd>
                </div>
              </dl>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
