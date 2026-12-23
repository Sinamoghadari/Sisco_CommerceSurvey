<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

/**
 * مودال تأیید ارسال اطلاعات قرارداد.
 * فقط اقدام «بله» و «خیر» دارد و هیچ داده‌ای خودبه‌خود ارسال نمی‌کند.
 */
const props = withDefaults(
  defineProps<{
    open: boolean
    /** آیا در حال ثبت است؟ */
    loading?: boolean
  }>(),
  { loading: false },
)

const emit = defineEmits<{
  (e: 'confirm'): void
  (e: 'cancel'): void
}>()

const dialogRef = ref<HTMLElement | null>(null)
const cancelButtonRef = ref<HTMLButtonElement | null>(null)
let previouslyFocused: HTMLElement | null = null

watch(
  () => props.open,
  async (open) => {
    if (open) {
      previouslyFocused = document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null
      document.body.style.overflow = 'hidden'
      window.addEventListener('keydown', onKeydown)
      await nextTick()
      cancelButtonRef.value?.focus()
    }
    else {
      document.body.style.overflow = ''
      window.removeEventListener('keydown', onKeydown)
      const target = previouslyFocused
      previouslyFocused = null
      await nextTick()
      target?.focus?.()
    }
  },
)

onMounted(() => {
  if (props.open) {
    window.addEventListener('keydown', onKeydown)
  }
})

onBeforeUnmount(() => {
  document.body.style.overflow = ''
  window.removeEventListener('keydown', onKeydown)
})

function isElementVisible(element: HTMLElement): boolean {
  if (element.hasAttribute('hidden')) {
    return false
  }

  let node: HTMLElement | null = element
  while (node) {
    const style = window.getComputedStyle(node)
    if (style.display === 'none' || style.visibility === 'hidden') {
      return false
    }
    node = node.parentElement
  }

  return true
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    event.preventDefault()
    emit('cancel')
    return
  }

  if (event.key !== 'Tab' || !dialogRef.value) {
    return
  }

  const focusables = Array.from(
    dialogRef.value.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
    ),
  ).filter(isElementVisible)

  if (focusables.length === 0) {
    event.preventDefault()
    return
  }

  const first = focusables[0]
  const last = focusables[focusables.length - 1]
  const active = document.activeElement

  if (event.shiftKey && (active === first || !dialogRef.value.contains(active))) {
    event.preventDefault()
    last.focus()
  }
  else if (!event.shiftKey && (active === last || !dialogRef.value.contains(active))) {
    event.preventDefault()
    first.focus()
  }
}

function onOverlayClick() {
  emit('cancel')
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/50 p-4"
      @click.self="onOverlayClick"
    >
      <div
        ref="dialogRef"
        role="dialog"
        aria-modal="true"
        aria-labelledby="sisco-contract-confirm-title"
        aria-describedby="sisco-contract-confirm-message"
        class="w-full max-w-md rounded-xl border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900"
      >
        <div class="border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <h2
            id="sisco-contract-confirm-title"
            class="text-base font-bold text-slate-900 dark:text-white"
          >
            تأیید ارسال اطلاعات
          </h2>
        </div>

        <div class="px-5 py-4">
          <p
            id="sisco-contract-confirm-message"
            class="text-sm leading-7 text-slate-700 dark:text-slate-300"
          >
            آیا از ارسال اطلاعات مطمئن هستید؟
          </p>
        </div>

        <div
          class="flex flex-col-reverse gap-2 border-t border-slate-200 px-5 py-4 dark:border-slate-800 sm:flex-row sm:items-center sm:justify-end"
        >
          <button
            ref="cancelButtonRef"
            type="button"
            class="rounded-lg border border-slate-300 bg-white px-5 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            @click="emit('cancel')"
          >
            خیر
          </button>

          <button
            type="button"
            :disabled="props.loading"
            class="rounded-lg bg-slate-900 px-6 py-2 text-sm font-medium text-white transition-colors hover:bg-slate-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-slate-100 dark:text-slate-900 dark:hover:bg-white"
            @click="emit('confirm')"
          >
            {{ props.loading ? 'در حال ثبت...' : 'بله' }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
