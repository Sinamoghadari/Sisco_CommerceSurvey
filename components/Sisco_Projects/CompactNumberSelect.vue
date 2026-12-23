<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'

/**
 * انتخابگر فشرده‌ی شماره‌ی الحاقیه.
 * پنج گزینه‌ی نخست به‌صورت مستقیم نمایش داده می‌شوند و گزینه‌های ۶ تا ۱۵
 * با جستجو یا اسکرول در یک فهرست فشرده در دسترس است.
 */
const props = withDefaults(
  defineProps<{
    /** شناسه‌ی یکتا برای اتصال label و پیام خطا */
    id: string
    /** برچسب فیلد */
    label: string
    /** مقدار انتخاب‌شده */
    modelValue?: number | null
    /** گزینه‌های مجاز */
    options?: readonly number[]
    /** آیا فیلد الزامی است */
    required?: boolean
    /** پیام خطا */
    error?: string
    /** شناسه‌ی پیام خطا */
    errorId?: string
    /** متن راهنمای داخل فیلد */
    placeholder?: string
    /** تعداد گزینه‌هایی که در هر نمایش دیده می‌شوند */
    visibleCount?: number
  }>(),
  {
    modelValue: null,
    options: () => [],
    required: false,
    error: '',
    errorId: '',
    placeholder: 'انتخاب کنید',
    visibleCount: 5,
  },
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: number | null): void
  (e: 'blur'): void
}>()

const isOpen = ref(false)
const search = ref('')
const activeIndex = ref(-1)
const rootRef = ref<HTMLElement | null>(null)
const triggerRef = ref<HTMLButtonElement | null>(null)
const searchRef = ref<HTMLInputElement | null>(null)
const listRef = ref<HTMLElement | null>(null)

const normalizedOptions = computed(() =>
  [...new Set(props.options)].sort((a, b) => a - b),
)

const filteredOptions = computed(() => {
  const query = search.value.trim().replace(/[۰-۹]/g, (char) => {
    return String(char.charCodeAt(0) - 0x06F0)
  }).replace(/[٠-٩]/g, (char) => String(char.charCodeAt(0) - 0x0660))

  if (!query) {
    return normalizedOptions.value
  }

  return normalizedOptions.value.filter(option => String(option).includes(query))
})

const selectedLabel = computed(() =>
  props.modelValue === null ? '' : props.modelValue.toLocaleString('fa-IR'),
)

/** هر گزینه ۴۰px ارتفاع دارد (py-2.5 + خط ۲۰px) */
const listStyle = computed(() => ({
  maxHeight: `${Math.max(1, props.visibleCount) * 40 + 1}px`,
}))

function open() {
  if (isOpen.value) {
    return
  }
  isOpen.value = true
  search.value = ''
  activeIndex.value = -1
  nextTick(() => searchRef.value?.focus())
}

function close(restoreFocus = false) {
  if (!isOpen.value) {
    return
  }
  isOpen.value = false
  search.value = ''
  activeIndex.value = -1
  if (restoreFocus) {
    nextTick(() => triggerRef.value?.focus())
  }
}

function toggle() {
  if (isOpen.value) {
    close(true)
    return
  }
  open()
}

function select(option: number) {
  emit('update:modelValue', option)
  close(true)
  emit('blur')
}

function onSearchKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    event.preventDefault()
    close(true)
    return
  }

  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()
    const length = filteredOptions.value.length
    if (length === 0) {
      activeIndex.value = -1
      return
    }

    if (event.key === 'ArrowDown') {
      activeIndex.value = activeIndex.value + 1 >= length ? 0 : activeIndex.value + 1
    }
    else {
      activeIndex.value = activeIndex.value - 1 < 0 ? length - 1 : activeIndex.value - 1
    }

    const activeId = `${props.id}-option-${activeIndex.value}`
    document.getElementById(activeId)?.scrollIntoView({ block: 'nearest' })
    return
  }

  if (event.key === 'Enter') {
    event.preventDefault()
    const option = filteredOptions.value[activeIndex.value] ?? filteredOptions.value[0]
    if (typeof option === 'number') {
      select(option)
    }
  }
}

function onTriggerKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && isOpen.value) {
    event.preventDefault()
    close(true)
  }
}

function onDocumentClick(event: MouseEvent) {
  if (!rootRef.value) {
    return
  }
  if (!rootRef.value.contains(event.target as Node)) {
    close()
    emit('blur')
  }
}

watch(filteredOptions, () => {
  activeIndex.value = -1
})

onMounted(() => {
  document.addEventListener('click', onDocumentClick)
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick)
})
</script>

<template>
  <div ref="rootRef" class="relative">
    <label
      :for="id"
      class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
    >
      {{ label }}
      <span v-if="required" class="text-red-500" aria-hidden="true">*</span>
    </label>

    <button
      :id="id"
      ref="triggerRef"
      type="button"
      :class="[
        'flex w-full items-center justify-between gap-3 rounded-lg border bg-white px-4 py-2.5 text-sm shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900',
        error
          ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
          : 'border-slate-300 focus:border-primary-500 focus:ring-primary-500/20 dark:border-slate-700',
      ]"
      :aria-invalid="Boolean(error)"
      :aria-describedby="error ? errorId : undefined"
      aria-haspopup="listbox"
      :aria-expanded="isOpen"
      :aria-controls="isOpen ? `${id}-listbox` : undefined"
      :aria-activedescendant="activeIndex >= 0 ? `${id}-option-${activeIndex}` : undefined"
      @click="toggle"
      @keydown="onTriggerKeydown"
    >
      <span
        :class="[
          'flex-1 text-right',
          selectedLabel ? 'text-slate-700 dark:text-slate-100' : 'text-slate-400 dark:text-slate-500',
        ]"
      >
        {{ selectedLabel || placeholder }}
      </span>
      <Icon
        icon="lucide:chevron-down"
        class="h-4 w-4 flex-shrink-0 text-slate-400 transition-transform"
        :class="isOpen ? 'rotate-180' : ''"
        aria-hidden="true"
      />
    </button>

    <FormFieldError :error-id="errorId" :message="error" />

    <div
      v-if="isOpen"
      class="absolute z-30 mt-1 w-full overflow-hidden rounded-lg border border-slate-200 bg-white shadow-lg dark:border-slate-700 dark:bg-slate-900"
    >
      <div class="border-b border-slate-200 p-2 dark:border-slate-700">
        <input
          :id="`${id}-search`"
          ref="searchRef"
          v-model="search"
          type="text"
          inputmode="numeric"
          :placeholder="`جستجو بین ${normalizedOptions.length.toLocaleString('fa-IR')} گزینه`"
          class="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 placeholder:text-slate-400 focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
          @keydown="onSearchKeydown"
        >
      </div>

      <div
        v-if="filteredOptions.length > 0"
        :id="`${id}-listbox`"
        ref="listRef"
        role="listbox"
        :aria-label="label"
        class="overflow-y-auto"
        :style="listStyle"
      >
        <button
          v-for="(option, index) in filteredOptions"
          :id="`${id}-option-${index}`"
          :key="option"
          type="button"
          role="option"
          :aria-selected="modelValue === option"
          :class="[
            'flex w-full items-center justify-between px-4 py-2.5 text-right text-sm transition-colors',
            'focus:outline-none focus-visible:bg-slate-100 dark:focus-visible:bg-slate-800',
            modelValue === option
              ? 'bg-primary-50 font-semibold text-primary-700 dark:bg-primary-500/10 dark:text-primary-300'
              : index === activeIndex
                ? 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-100'
                : 'text-slate-600 hover:bg-slate-50 dark:text-slate-300 dark:hover:bg-slate-800/60',
          ]"
          @click="select(option)"
          @mouseenter="activeIndex = index"
        >
          <span>الحاقیه شماره {{ option.toLocaleString('fa-IR') }}</span>
          <Icon
            v-if="modelValue === option"
            icon="lucide:check"
            class="h-4 w-4"
            aria-hidden="true"
          />
        </button>
      </div>

      <p
        v-else
        class="px-4 py-6 text-center text-sm text-slate-500 dark:text-slate-400"
      >
        موردی یافت نشد.
      </p>
    </div>
  </div>
</template>
