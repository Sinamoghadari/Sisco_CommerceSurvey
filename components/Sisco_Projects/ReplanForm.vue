<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import AddendumPreviewCard from '~/components/Sisco_Projects/AddendumPreviewCard.vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'
import JalaliDateInput from '~/components/Sisco_Projects/JalaliDateInput.vue'
import {
  isoToDate,
  toIsoDate,
  useContractStore,
  YES_NO_OPTIONS,
  type AddendumPayload,
  type ReplanPayload,
} from '~/composables/Sisco_Projects/useContractStore'

type ReplanDraft = Omit<ReplanPayload, 'hasReplan' | 'relatedToAddendum' | 'replanDate'> & {
  hasReplan: string
  relatedToAddendum: string
  replanDate: Date | null
}

/**
 * فرم «replan» با رفتار شرطی و پیش‌نمایش الحاقیه‌ی انتخاب‌شده.
 * ارسال فقط داده را به مرحله‌ی والد برمی‌گرداند (بدون مودال و بدون JSON).
 */
const props = withDefaults(
  defineProps<{
    initial?: ReplanPayload | null
    showPrevious?: boolean
    /** الحاقیه‌های موجود در حافظه‌ی کلاینت (مرحله‌ی قبل) */
    availableAddendums?: AddendumPayload[]
  }>(),
  {
    initial: null,
    showPrevious: false,
    availableAddendums: () => [],
  },
)

const emit = defineEmits<{
  (e: 'submit', payload: ReplanPayload): void
  (e: 'draft', payload: ReplanPayload): void
  (e: 'previous'): void
}>()

const store = useContractStore()

function toDraft(): ReplanDraft {
  const saved = props.initial
  return {
    hasReplan: saved?.hasReplan ?? '',
    relatedToAddendum: saved?.relatedToAddendum ?? '',
    relatedAddendumNumber: saved?.relatedAddendumNumber ?? null,
    replanDate: isoToDate(saved?.replanDate),
  }
}

const form = reactive<ReplanDraft>(toDraft())

const persistedAddendums = ref<AddendumPayload[]>([])
const loading = ref(true)
const loadError = ref('')

const attempted = ref(false)
const ready = ref(false)
const suppressDirty = ref(false)

const touched = reactive({
  hasReplan: false,
  relatedToAddendum: false,
  relatedAddendumNumber: false,
  replanDate: false,
})

onMounted(async () => {
  try {
    persistedAddendums.value = await store.list<AddendumPayload>('addendum')
  }
  catch {
    loadError.value = 'دریافت فهرست الحاقیه‌ها با خطا روبرو شد.'
  }
  finally {
    loading.value = false
  }
  ready.value = true
})

const showRelated = computed(() => form.hasReplan === 'بله')
const showAddendumNumber = computed(() =>
  form.hasReplan === 'بله' && form.relatedToAddendum === 'بله',
)

/** الحاقیه‌های قابل انتخاب: داده‌ی مرحله‌ی قبل + رکوردهای ذخیره‌شده */
const selectableAddendums = computed(() => {
  const merged = [...props.availableAddendums, ...persistedAddendums.value]
  const byIndex = new Map<number, AddendumPayload>()

  for (const item of merged) {
    if (item.hasAddendum === 'دارد' && item.addendumIndex !== null) {
      if (!byIndex.has(item.addendumIndex)) {
        byIndex.set(item.addendumIndex, item)
      }
    }
  }

  return Array.from(byIndex.values()).sort((a, b) => (a.addendumIndex ?? 0) - (b.addendumIndex ?? 0))
})

const availableAddendumNumbers = computed(() =>
  selectableAddendums.value.map(item => item.addendumIndex as number),
)

const selectedAddendum = computed(() =>
  selectableAddendums.value.find(item => item.addendumIndex === form.relatedAddendumNumber) ?? null,
)

const errors = computed(() => {
  const result: Record<string, string> = {
    hasReplan: form.hasReplan ? '' : 'انتخاب «آیا برنامه replan شده است؟» الزامی است.',
    relatedToAddendum: '',
    relatedAddendumNumber: '',
    replanDate: '',
  }

  if (showRelated.value) {
    if (!form.relatedToAddendum) {
      result.relatedToAddendum = 'انتخاب این فیلد الزامی است.'
    }
    if (!form.replanDate) {
      result.replanDate = 'تاریخ replan الزامی است.'
    }
    if (form.relatedToAddendum === 'بله' && form.relatedAddendumNumber === null) {
      result.relatedAddendumNumber = 'انتخاب شماره الحاقیه الزامی است.'
    }
  }

  return result
})

type ErrorKey = keyof typeof errors.value

function errorFor(key: ErrorKey): string {
  if (!attempted.value && !touched[key]) {
    return ''
  }
  return errors.value[key]
}

function onRelatedAddendumChange(event: Event) {
  const value = (event.target as HTMLSelectElement).value
  form.relatedAddendumNumber = value === '' ? null : Number(value)
  touched.relatedAddendumNumber = true
}

function focusFirstInvalid() {
  const order: Array<{ key: ErrorKey, id: string }> = [
    { key: 'hasReplan', id: 'sisco-replan-has' },
    { key: 'relatedToAddendum', id: 'sisco-replan-related' },
    { key: 'relatedAddendumNumber', id: 'sisco-replan-addendum-number' },
    { key: 'replanDate', id: 'sisco-replan-date' },
  ]

  const target = order.find(item => errors.value[item.key])
  if (target) {
    document.getElementById(target.id)?.focus()
  }
}

function buildPayload(): ReplanPayload {
  return {
    hasReplan: form.hasReplan as ReplanPayload['hasReplan'],
    relatedToAddendum: showRelated.value
      ? (form.relatedToAddendum as ReplanPayload['relatedToAddendum'])
      : null,
    relatedAddendumNumber: showAddendumNumber.value ? form.relatedAddendumNumber : null,
    replanDate: toIsoDate(form.replanDate),
  }
}

function handleSubmit() {
  attempted.value = true

  if (Object.values(errors.value).some(Boolean)) {
    focusFirstInvalid()
    return
  }

  emit('submit', buildPayload())
}

function reset() {
  suppressDirty.value = true
  Object.assign(form, toDraft())
  attempted.value = false
  Object.keys(touched).forEach((key) => {
    touched[key as keyof typeof touched] = false
  })
  nextTick(() => {
    suppressDirty.value = false
  })
}

defineExpose({ reset })

watch(form, () => {
  if (ready.value && !suppressDirty.value) {
    emit('draft', buildPayload())
  }
}, { deep: true })
</script>

<template>
  <section
    id="sisco-contract-panel-replan"
    role="tabpanel"
    aria-labelledby="sisco-contract-tab-replan"
  >
    <form novalidate @submit.prevent="handleSubmit">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <!-- آیا برنامه replan شده است؟ -->
        <div>
          <label
            for="sisco-replan-has"
            class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
          >
            آیا برنامه replan شده است؟ <span class="text-red-500" aria-hidden="true">*</span>
          </label>
          <select
            id="sisco-replan-has"
            v-model="form.hasReplan"
            :class="[
              'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
              errorFor('hasReplan')
                ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
            ]"
            :aria-invalid="Boolean(errorFor('hasReplan'))"
            :aria-describedby="errorFor('hasReplan') ? 'sisco-replan-has-error' : undefined"
            @change="touched.hasReplan = true"
          >
            <option value="" disabled>
              انتخاب کنید
            </option>
            <option v-for="option in YES_NO_OPTIONS" :key="option" :value="option">
              {{ option }}
            </option>
          </select>
          <FormFieldError
            error-id="sisco-replan-has-error"
            :message="errorFor('hasReplan')"
          />
        </div>

        <template v-if="showRelated">
          <!-- آیا برنامه replan شده مربوط به الحاقیه می باشد ؟ -->
          <div>
            <label
              for="sisco-replan-related"
              class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
            >
              آیا برنامه replan شده مربوط به الحاقیه می باشد ؟
              <span class="text-red-500" aria-hidden="true">*</span>
            </label>
            <select
              id="sisco-replan-related"
              v-model="form.relatedToAddendum"
              :class="[
                'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
                errorFor('relatedToAddendum')
                  ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                  : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
              ]"
              :aria-invalid="Boolean(errorFor('relatedToAddendum'))"
              :aria-describedby="errorFor('relatedToAddendum') ? 'sisco-replan-related-error' : undefined"
              @change="touched.relatedToAddendum = true"
            >
              <option value="" disabled>
                انتخاب کنید
              </option>
              <option v-for="option in YES_NO_OPTIONS" :key="option" :value="option">
                {{ option }}
              </option>
            </select>
            <FormFieldError
              error-id="sisco-replan-related-error"
              :message="errorFor('relatedToAddendum')"
            />
          </div>

          <!-- مربوط به الحاقیه شماره + پیش‌نمایش -->
          <template v-if="showAddendumNumber">
            <div>
              <label
                for="sisco-replan-addendum-number"
                class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
              >
                مربوط به الحاقیه شماره
                <span class="text-red-500" aria-hidden="true">*</span>
              </label>
              <select
                id="sisco-replan-addendum-number"
                :value="form.relatedAddendumNumber === null ? '' : String(form.relatedAddendumNumber)"
                :class="[
                  'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
                  errorFor('relatedAddendumNumber')
                    ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                    : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
                ]"
                :aria-invalid="Boolean(errorFor('relatedAddendumNumber'))"
                :aria-describedby="errorFor('relatedAddendumNumber') ? 'sisco-replan-addendum-number-error' : undefined"
                @change="onRelatedAddendumChange"
              >
                <option value="" disabled>
                  انتخاب کنید
                </option>
                <option
                  v-for="number in availableAddendumNumbers"
                  :key="number"
                  :value="String(number)"
                >
                  {{ number.toLocaleString('fa-IR') }}
                </option>
              </select>
              <FormFieldError
                error-id="sisco-replan-addendum-number-error"
                :message="errorFor('relatedAddendumNumber')"
              />
              <p
                v-if="!loading && availableAddendumNumbers.length === 0"
                class="mt-1.5 text-xs text-slate-500 dark:text-slate-400"
              >
                الحاقیه‌ای در سیستم ثبت نشده است.
              </p>
              <p
                v-if="loadError"
                class="mt-1.5 text-xs text-red-500 dark:text-red-400"
                role="alert"
              >
                {{ loadError }}
              </p>
            </div>

            <div class="sm:col-span-2">
              <AddendumPreviewCard :addendum="selectedAddendum" />
            </div>
          </template>

          <!-- تاریخ replan -->
          <JalaliDateInput
            id="sisco-replan-date"
            :model-value="form.replanDate"
            label="تاریخ replan"
            required
            :error="errorFor('replanDate')"
            error-id="sisco-replan-date-error"
            @update:model-value="form.replanDate = $event"
            @blur="touched.replanDate = true"
          />
        </template>
      </div>

      <div class="mt-5 flex items-center justify-between">
        <button
          type="submit"
          class="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-6 py-2.5 text-sm font-medium text-white transition-colors hover:bg-slate-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 dark:bg-slate-100 dark:text-slate-900 dark:hover:bg-white"
        >
          ارسال
        </button>

        <button
          v-if="showPrevious"
          type="button"
          class="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          @click="emit('previous')"
        >
          صفحه قبل
        </button>
      </div>
    </form>
  </section>
</template>
