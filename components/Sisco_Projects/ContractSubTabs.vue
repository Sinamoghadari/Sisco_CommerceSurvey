<script setup lang="ts">
type ContractSubTabId = 'initial' | 'addendum' | 'replan'

/**
 * زیربخش‌های «تعریف قرارداد»: قرارداد اولیه / الحاقیه / replan
 * هر زیربخش تا قبل از ثبت موفق مرحله‌ی قبلی غیرفعال است.
 */
const props = withDefaults(
  defineProps<{
    modelValue: ContractSubTabId
    /** زیربخش‌های قفل‌شده */
    disabledSteps?: ContractSubTabId[]
  }>(),
  {
    disabledSteps: () => [],
  },
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: ContractSubTabId): void
}>()

const tabs: Array<{ id: ContractSubTabId, label: string }> = [
  { id: 'initial', label: 'قرارداد اولیه' },
  { id: 'addendum', label: 'الحاقیه' },
  { id: 'replan', label: 'replan' },
]

function isDisabled(id: ContractSubTabId): boolean {
  return props.disabledSteps.includes(id)
}
</script>

<template>
  <div role="tablist" aria-label="زیربخش‌های تعریف قرارداد" class="overflow-x-auto">
    <div
      class="flex min-w-max items-center gap-1 border-b border-slate-200 dark:border-slate-800"
    >
      <button
        v-for="tab in tabs"
        :key="tab.id"
        :id="`sisco-contract-tab-${tab.id}`"
        type="button"
        role="tab"
        :aria-selected="props.modelValue === tab.id"
        :aria-controls="`sisco-contract-panel-${tab.id}`"
        :aria-disabled="isDisabled(tab.id) || undefined"
        :tabindex="isDisabled(tab.id) ? -1 : (props.modelValue === tab.id ? 0 : -1)"
        :disabled="isDisabled(tab.id)"
        :class="[
          'whitespace-nowrap border-b-2 px-4 py-2 text-sm font-medium transition-colors',
          'focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30',
          isDisabled(tab.id)
            ? 'cursor-not-allowed border-transparent text-slate-300 dark:text-slate-600'
            : props.modelValue === tab.id
              ? 'border-slate-900 text-slate-900 dark:border-slate-100 dark:text-white'
              : 'border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200',
        ]"
        @click="!isDisabled(tab.id) && emit('update:modelValue', tab.id)"
      >
        {{ tab.label }}
      </button>
    </div>
  </div>
</template>
