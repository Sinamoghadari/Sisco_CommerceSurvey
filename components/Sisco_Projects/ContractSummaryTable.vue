<script setup lang="ts">
import { computed } from 'vue'
import { formatThousands } from '~/composables/Sisco_Projects/useCurrencyFormatter'
import {
  formatDurationText,
  formatJalaliDate,
  type AddendumPayload,
  type InitialContractPayload,
  type ReplanPayload,
} from '~/composables/Sisco_Projects/useContractStore'

/** جدول خلاصه‌ی مراحل تکمیل‌شده‌ی «تعریف قرارداد» (فقط نمایش) */
const props = defineProps<{
  initial: InitialContractPayload | null
  addendum: AddendumPayload | null
  replan: ReplanPayload | null
}>()

interface SummaryRow {
  key: string
  title: string
  details: Array<{ label: string, value: string }>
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
      { label: 'مبلغ ریالی', value: item.amountIRR === null ? '-' : formatThousands(item.amountIRR) },
    ]
    if (item.amountForeign !== null) {
      details.push({
        label: 'مبلغ ارزی',
        value: `${formatThousands(item.amountForeign)} ${item.currencyUnit ?? ''}`.trim(),
      })
    }
    details.push({ label: 'تاریخ شروع', value: formatJalaliDate(item.startDate) })
    details.push({ label: 'تاریخ پایان', value: formatJalaliDate(item.endDate) })
    details.push({ label: 'تاریخ تحویل زمین', value: formatJalaliDate(item.handoverDate) })
    result.push({ key: 'initial', title: 'قرارداد اولیه', details })
  }

  if (props.addendum) {
    const item = props.addendum
    const details: Array<{ label: string, value: string }> = [
      { label: 'آیا الحاقیه دارد', value: item.hasAddendum },
    ]

    if (item.hasAddendum === 'دارد') {
      details.push({ label: 'شماره الحاقیه', value: item.addendumIndex === null ? '-' : `#${item.addendumIndex}` })
      details.push({ label: 'کد الحاقیه', value: item.addendumCode || '-' })
      details.push({ label: 'نوع الحاقیه', value: item.addendumType || '-' })

      if (item.addendumType === 'ریالی' || item.addendumType === 'ریالی-زمانی') {
        details.push({
          label: 'مبلغ ریالی جدید',
          value: item.newAmountIRR === null ? '-' : formatThousands(item.newAmountIRR),
        })
        if (item.newAmountForeign !== null && item.newAmountForeign > 0) {
          details.push({
            label: 'مبلغ ارزی جدید',
            value: `${formatThousands(item.newAmountForeign)} ${item.currencyUnit ?? ''}`.trim(),
          })
        }
      }
      if (item.addendumType === 'زمانی' || item.addendumType === 'ریالی-زمانی') {
        details.push({ label: 'تاریخ جدید قرارداد', value: formatJalaliDate(item.newContractDate) })
      }
    }

    result.push({ key: 'addendum', title: 'الحاقیه', details })
  }

  if (props.replan) {
    const item = props.replan
    const details: Array<{ label: string, value: string }> = [
      { label: 'آیا replan شده است', value: item.hasReplan },
    ]

    if (item.hasReplan === 'بله') {
      details.push({ label: 'مربوط به الحاقیه', value: item.relatedToAddendum ?? '-' })
      if (item.relatedToAddendum === 'بله' && item.relatedAddendumNumber !== null) {
        details.push({ label: 'شماره الحاقیه', value: `#${item.relatedAddendumNumber}` })
      }
      details.push({ label: 'تاریخ replan', value: formatJalaliDate(item.replanDate) })
    }

    result.push({ key: 'replan', title: 'replan', details })
  }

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
