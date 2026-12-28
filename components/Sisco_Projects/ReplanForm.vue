<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import FormFieldError from '~/components/Sisco_Projects/FormFieldError.vue'
import JalaliDateInput from '~/components/Sisco_Projects/JalaliDateInput.vue'
import { PRIMARY_BUTTON, SECONDARY_BUTTON } from '~/composables/Sisco_Projects/useButtonStyles'
import {
  isoToDate,
  toIsoDate,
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
 * فرم «replan» با رفتار شرطی.
 * ارسال فقط داده را به مرحله‌ی والد برمی‌گرداند (بدون مودال و بدون JSON).
 */
const props = withDefaults(
  defineProps<{
    initial?: ReplanPayload | null
    showPrevious?: boolean
    /** الحاقیه‌های همان قرارداد (برای انتخاب «مربوط به الحاقیه شماره») */
    availableAddendums?: AddendumPayload[]
    /** پنهان کردن دکمه‌های اقدام (برای استفاده‌ی درون‌خطی در «مشاهده قراردادها») */
    hideActions?: boolean
    /** پیشوند شناسه‌ها تا چند نمونه از فرم کنار هم قابل استفاده باشند */
    idPrefix?: string
    /** مقدار پیش‌فرض «آیا برنامه replan شده است؟» در حالت چندآیتمی */
    defaultHasReplan?: string
  }>(),
  {
    initial: null,
    showPrevious: false,
    availableAddendums: () => [],
    hideActions: false,
    idPrefix: 'sisco-replan',
    defaultHasReplan: '',
  },
)

const emit = defineEmits<{
  (e: 'submit', payload: ReplanPayload): void
  (e: 'draft', payload: ReplanPayload): void
  (e: 'previous'): void
}>()

function emptyDraft(keepHasReplan = false): ReplanDraft {
  return {
    hasReplan: keepHasReplan ? 'بله' : props.defaultHasReplan,
    relatedToAddendum: '',
    relatedAddendumNumber: null,
    replanDate: null,
  }
}

function toDraft(saved: ReplanPayload | null = props.initial): ReplanDraft {
  if (!saved) {
    return emptyDraft(false)
  }
  return {
    hasReplan: saved.hasReplan ?? props.defaultHasReplan,
    relatedToAddendum: saved.relatedToAddendum ?? '',
    relatedAddendumNumber: saved.relatedAddendumNumber ?? null,
    replanDate: isoToDate(saved.replanDate),
  }
}

const form = reactive<ReplanDraft>(toDraft())

const attempted = ref(false)
const ready = ref(false)
const suppressDirty = ref(false)

/** شناسه‌های یکتای فرم بر اساس idPrefix */
const ids = computed(() => ({
  has: `${props.idPrefix}-has`,
  related: `${props.idPrefix}-related`,
  addendumNumber: `${props.idPrefix}-addendum-number`,
  date: `${props.idPrefix}-date`,
}))

const touched = reactive<Record<string, boolean>>({
  hasReplan: false,
  relatedToAddendum: false,
  relatedAddendumNumber: false,
  replanDate: false,
})

onMounted(() => {
  ready.value = true
})

const showRelated = computed(() => form.hasReplan === 'بله')
const showAddendumNumber = computed(() =>
  form.hasReplan === 'بله' && form.relatedToAddendum === 'بله',
)

/** الحاقیه‌های قابل انتخاب از همان قرارداد */
const selectableAddendums = computed(() => {
  const byIndex = new Map<number, AddendumPayload>()

  for (const item of props.availableAddendums) {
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
    { key: 'hasReplan', id: ids.value.has },
    { key: 'relatedToAddendum', id: ids.value.related },
    { key: 'relatedAddendumNumber', id: ids.value.addendumNumber },
    { key: 'replanDate', id: ids.value.date },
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

/** اعتبارسنجی فرم؛ در صورت نامعتبر بودن false برمی‌گرداند */
function validate(): boolean {
  attempted.value = true

  if (Object.values(errors.value).some(Boolean)) {
    focusFirstInvalid()
    return false
  }

  return true
}

function handleSubmit() {
  if (!validate()) {
    return
  }

  emit('submit', buildPayload())
}

function reset(options: { keepHasReplan?: boolean } = {}) {
  suppressDirty.value = true
  Object.assign(form, emptyDraft(Boolean(options.keepHasReplan)))
  attempted.value = false
  Object.keys(touched).forEach((key) => {
    touched[key as keyof typeof touched] = false
  })
  nextTick(() => {
    suppressDirty.value = false
  })
}

/** پرکردن فرم با یک آیتم موجود (برای ویرایش ردیف) */
function setPayload(payload: ReplanPayload) {
  suppressDirty.value = true
  Object.assign(form, toDraft(payload))
  attempted.value = false
  Object.keys(touched).forEach((key) => {
    touched[key as keyof typeof touched] = false
  })
  nextTick(() => {
    suppressDirty.value = false
  })
}

defineExpose({ reset, validate, getPayload: buildPayload, setPayload })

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
            :for="ids.has"
            class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
          >
            آیا برنامه replan شده است؟ <span class="text-red-500" aria-hidden="true">*</span>
          </label>
          <select
            :id="ids.has"
            v-model="form.hasReplan"
            :class="[
              'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
              errorFor('hasReplan')
                ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
            ]"
            :aria-invalid="Boolean(errorFor('hasReplan'))"
            :aria-describedby="errorFor('hasReplan') ? `${ids.has}-error` : undefined"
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
            :error-id="`${ids.has}-error`"
            :message="errorFor('hasReplan')"
          />
        </div>

        <template v-if="showRelated">
          <!-- آیا برنامه replan شده مربوط به الحاقیه می باشد ؟ -->
          <div>
            <label
              :for="ids.related"
              class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
            >
              آیا برنامه replan شده مربوط به الحاقیه می باشد ؟
              <span class="text-red-500" aria-hidden="true">*</span>
            </label>
            <select
              :id="ids.related"
              v-model="form.relatedToAddendum"
              :class="[
                'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
                errorFor('relatedToAddendum')
                  ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                  : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
              ]"
                :aria-invalid="Boolean(errorFor('relatedToAddendum'))"
                :aria-describedby="errorFor('relatedToAddendum') ? `${ids.related}-error` : undefined"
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
              :error-id="`${ids.related}-error`"
              :message="errorFor('relatedToAddendum')"
            />
          </div>

          <!-- مربوط به الحاقیه شماره + پیش‌نمایش -->
          <template v-if="showAddendumNumber">
            <div>
              <label
                :for="ids.addendumNumber"
                class="mb-1.5 block text-sm font-bold text-slate-700 dark:text-slate-300"
              >
                مربوط به الحاقیه شماره
                <span class="text-red-500" aria-hidden="true">*</span>
              </label>
              <select
                :id="ids.addendumNumber"
                :value="form.relatedAddendumNumber === null ? '' : String(form.relatedAddendumNumber)"
                :class="[
                  'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-slate-700 shadow-sm transition-colors focus:outline-none focus:ring-2 dark:bg-slate-900 dark:text-slate-100',
                  errorFor('relatedAddendumNumber')
                    ? 'border-red-400 focus:border-red-500 focus:ring-red-500/30 dark:border-red-500/70'
                    : 'border-slate-300 focus:border-slate-900 focus:ring-slate-900/10 dark:border-slate-700',
                ]"
                :aria-invalid="Boolean(errorFor('relatedAddendumNumber'))"
                :aria-describedby="errorFor('relatedAddendumNumber') ? `${ids.addendumNumber}-error` : undefined"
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
                :error-id="`${ids.addendumNumber}-error`"
                :message="errorFor('relatedAddendumNumber')"
              />
              <p
                v-if="availableAddendumNumbers.length === 0"
                class="mt-1.5 text-xs text-slate-500 dark:text-slate-400"
              >
                الحاقیه‌ای در این قرارداد ثبت نشده است.
              </p>
            </div>
          </template>

          <!-- تاریخ replan -->
          <JalaliDateInput
            :id="ids.date"
            :model-value="form.replanDate"
            label="تاریخ replan"
            required
            :error="errorFor('replanDate')"
            :error-id="`${ids.date}-error`"
            @update:model-value="form.replanDate = $event"
            @blur="touched.replanDate = true"
          />
        </template>
      </div>

      <div v-if="!hideActions" class="mt-5 flex items-center justify-between">
        <button
          type="submit"
          :class="PRIMARY_BUTTON"
        >
          ارسال
        </button>

        <button
          v-if="showPrevious"
          type="button"
          :class="SECONDARY_BUTTON"
          @click="emit('previous')"
        >
          صفحه قبل
        </button>
      </div>
    </form>
  </section>
</template>
