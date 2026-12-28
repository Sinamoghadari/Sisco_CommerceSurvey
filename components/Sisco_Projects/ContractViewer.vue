<script setup lang="ts">
import { onMounted, ref } from 'vue'
import Swal from 'sweetalert2'
import ContractConfirmationModal from '~/components/Sisco_Projects/ContractConfirmationModal.vue'
import ContractEditModal from '~/components/Sisco_Projects/ContractEditModal.vue'
import { NO_BUTTON_SM, PRIMARY_BUTTON_SM } from '~/composables/Sisco_Projects/useButtonStyles'
import { formatThousands } from '~/composables/Sisco_Projects/useCurrencyFormatter'
import {
  formatJalaliText,
  useContractStore,
  type ContractEntity,
} from '~/composables/Sisco_Projects/useContractStore'

/**
 * تب «مشاهده قراردادها».
 * هر سطر جدول دقیقاً یک قرارداد است؛ الحاقیه‌ها و replanهای تو در تو
 * با باز کردن همان سطر قابل مشاهده‌اند. سلول‌ها فقط خواندنی‌اند و
 * ویرایش/حذف از طریق ستون «عملیات» انجام می‌شود.
 */
const store = useContractStore()

const loading = ref(true)
const loadError = ref('')
const contracts = ref<ContractEntity[]>([])
const expanded = ref<string[]>([])

const editOpen = ref(false)
const editing = ref<ContractEntity | null>(null)
const editConfirmOpen = ref(false)
const pendingEdit = ref<ContractEntity | null>(null)
const saving = ref(false)
const saveError = ref('')

const deleteOpen = ref(false)
const deleteTarget = ref<ContractEntity | null>(null)
const deleting = ref(false)
const deleteError = ref('')

async function load() {
  loading.value = true
  loadError.value = ''

  try {
    contracts.value = await store.listContracts()
  }
  catch {
    loadError.value = 'دریافت اطلاعات قراردادها با خطا روبرو شد.'
  }
  finally {
    loading.value = false
  }
}

onMounted(load)

function isExpanded(contractNumber: string): boolean {
  return expanded.value.includes(contractNumber)
}

function toggleExpand(contractNumber: string) {
  expanded.value = isExpanded(contractNumber)
    ? expanded.value.filter(item => item !== contractNumber)
    : [...expanded.value, contractNumber]
}

function amount(value: number | null): string {
  return value === null ? '—' : formatThousands(value)
}

/* ----------------------------- ویرایش ----------------------------- */

function openEdit(contract: ContractEntity) {
  saveError.value = ''
  editing.value = contract
  editOpen.value = true
}

function onCloseEdit() {
  editOpen.value = false
  editing.value = null
}

/** درخواست ذخیره: ابتدا مودال تأیید با متن استاندارد نمایش داده می‌شود */
function onEditSave(contract: ContractEntity) {
  pendingEdit.value = contract
  editConfirmOpen.value = true
}

async function onEditConfirm() {
  const contract = pendingEdit.value
  if (!contract) {
    return
  }

  saving.value = true
  saveError.value = ''

  try {
    await store.updateContract(contract.contractNumber, contract)

    editConfirmOpen.value = false
    pendingEdit.value = null
    editOpen.value = false
    editing.value = null

    await load()

    await Swal.fire({
      icon: 'success',
      text: 'اطلاعات قرارداد با موفقیت ویرایش شد.',
      confirmButtonText: 'متوجه شدم',
      allowOutsideClick: true,
    })
  }
  catch (err: unknown) {
    const fetchErr = err as { data?: { detail?: string }, message?: string }
    saveError.value = fetchErr?.data?.detail
      ?? fetchErr?.message
      ?? 'ذخیره‌ی ویرایش با خطا روبرو شد. تغییرات شما حفظ شده است؛ لطفاً دوباره تلاش کنید.'
    editConfirmOpen.value = false
  }
  finally {
    saving.value = false
  }
}

function onEditCancel() {
  editConfirmOpen.value = false
  pendingEdit.value = null
}

/* ------------------------------ حذف ------------------------------ */

function requestDelete(contract: ContractEntity) {
  deleteError.value = ''
  deleteTarget.value = contract
  deleteOpen.value = true
}

async function onDeleteConfirm() {
  const contract = deleteTarget.value
  if (!contract) {
    return
  }

  deleting.value = true
  deleteError.value = ''

  try {
    await store.deleteContract(contract.contractNumber)

    deleteOpen.value = false
    deleteTarget.value = null
    expanded.value = expanded.value.filter(item => item !== contract.contractNumber)

    await load()

    await Swal.fire({
      icon: 'success',
      text: 'قرارداد و اطلاعات آن حذف شد.',
      confirmButtonText: 'متوجه شدم',
      allowOutsideClick: true,
    })
  }
  catch {
    deleteError.value = 'حذف قرارداد با خطا روبرو شد. لطفاً دوباره تلاش کنید.'
    deleteOpen.value = false
  }
  finally {
    deleting.value = false
  }
}

function onDeleteCancel() {
  deleteOpen.value = false
  deleteTarget.value = null
}
</script>

<template>
  <section
    id="sisco-report-section-viewer"
    role="tabpanel"
    aria-labelledby="sisco-report-tab-viewer"
  >
    <div class="mb-4 flex items-center gap-2">
      <span
        class="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200"
      >
        <Icon name="lucide:eye" class="h-4 w-4" aria-hidden="true" />
      </span>
      <h2 id="sisco-viewer-title" class="text-base font-bold text-slate-900 dark:text-white sm:text-lg">
        مشاهده قراردادها
      </h2>
    </div>

    <p class="mb-4 text-sm text-slate-500 dark:text-slate-400">
      هر سطر یک قرارداد است. برای دیدن الحاقیه‌ها و replanهای آن، سطر را باز کنید.
    </p>

    <!-- در حال دریافت -->
    <div
      v-if="loading"
      class="flex items-center justify-center gap-2 rounded-lg border border-slate-200 py-10 text-sm text-slate-500 dark:border-slate-700 dark:text-slate-400"
    >
      <Icon name="lucide:loader-2" class="h-4 w-4 animate-spin" aria-hidden="true" />
      در حال دریافت اطلاعات...
    </div>

    <!-- خطای دریافت -->
    <div
      v-else-if="loadError"
      role="alert"
      class="rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
    >
      {{ loadError }}
    </div>

    <!-- خالی -->
    <div
      v-else-if="contracts.length === 0"
      class="flex flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-slate-300 px-4 py-12 text-center dark:border-slate-700"
    >
      <Icon name="lucide:inbox" class="h-8 w-8 text-slate-300 dark:text-slate-600" aria-hidden="true" />
      <p class="text-sm font-medium text-slate-600 dark:text-slate-300">
        هیچ قراردادی ثبت نشده است.
      </p>
      <p class="text-xs text-slate-400 dark:text-slate-500">
        پس از ثبت نهایی در بخش «تعریف قرارداد»، قراردادها اینجا نمایش داده می‌شوند.
      </p>
    </div>

    <!-- جدول قراردادها -->
    <div
      v-else
      class="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700"
    >
      <table class="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-700">
        <thead class="bg-slate-50 dark:bg-slate-800/60">
          <tr>
            <th scope="col" class="w-10 px-3 py-3 text-right">
              <span class="sr-only">باز کردن جزئیات</span>
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              شماره قرارداد
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              مبلغ اولیه (ریالی)
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              مبلغ ارزی
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              تاریخ شروع
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-right text-xs font-bold text-slate-600 dark:text-slate-300">
              تاریخ پایان
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-center text-xs font-bold text-slate-600 dark:text-slate-300">
              الحاقیه‌ها
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-center text-xs font-bold text-slate-600 dark:text-slate-300">
              replanها
            </th>
            <th scope="col" class="whitespace-nowrap px-4 py-3 text-left text-xs font-bold text-slate-600 dark:text-slate-300">
              عملیات
            </th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-200 bg-white dark:divide-slate-700 dark:bg-slate-900">
          <template v-for="contract in contracts" :key="contract.contractNumber">
            <tr class="transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/50">
              <td class="px-3 py-3 align-top">
                <button
                  type="button"
                  class="inline-flex h-7 w-7 items-center justify-center rounded-md text-slate-500 transition-colors hover:bg-slate-200 hover:text-slate-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30 dark:text-slate-400 dark:hover:bg-slate-700 dark:hover:text-slate-100"
                  :aria-expanded="isExpanded(contract.contractNumber)"
                  :aria-controls="`sisco-contract-details-${contract.contractNumber}`"
                  :aria-label="isExpanded(contract.contractNumber) ? 'بستن جزئیات قرارداد' : 'نمایش جزئیات قرارداد'"
                  @click="toggleExpand(contract.contractNumber)"
                >
                  <Icon
                    name="lucide:chevron-down"
                    class="h-4 w-4 transition-transform"
                    :class="isExpanded(contract.contractNumber) ? 'rotate-180' : ''"
                    aria-hidden="true"
                  />
                </button>
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top font-bold text-slate-900 dark:text-white">
                {{ contract.contractNumber || '—' }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top text-slate-700 dark:text-slate-200">
                {{ amount(contract.initialAmountIRR) }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top text-slate-700 dark:text-slate-200">
                <template v-if="contract.foreignCurrency !== null && contract.foreignCurrency > 0">
                  {{ amount(contract.foreignCurrency) }} {{ contract.currencyUnit ?? '' }}
                </template>
                <template v-else>—</template>
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top text-slate-700 dark:text-slate-200">
                {{ formatJalaliText(contract.startDate) }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top text-slate-700 dark:text-slate-200">
                {{ formatJalaliText(contract.endDate) }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top text-center text-slate-700 dark:text-slate-200">
                {{ contract.addenda.length.toLocaleString('fa-IR') }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top text-center text-slate-700 dark:text-slate-200">
                {{ contract.replans.length.toLocaleString('fa-IR') }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 align-top">
                <div class="flex items-center gap-2">
                  <button
                    type="button"
                    :class="PRIMARY_BUTTON_SM"
                    @click="openEdit(contract)"
                  >
                    <Icon name="lucide:edit-2" class="h-3.5 w-3.5" aria-hidden="true" />
                    ویرایش
                  </button>
                  <button
                    type="button"
                    :class="NO_BUTTON_SM"
                    @click="requestDelete(contract)"
                  >
                    <Icon name="lucide:trash-2" class="h-3.5 w-3.5" aria-hidden="true" />
                    حذف
                  </button>
                </div>
              </td>
            </tr>

            <!-- جزئیات تو در تو: الحاقیه‌ها و replanها -->
            <tr
              v-if="isExpanded(contract.contractNumber)"
              :id="`sisco-contract-details-${contract.contractNumber}`"
              class="bg-slate-50/70 dark:bg-slate-800/40"
            >
              <td colspan="9" class="px-4 py-4">
                <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
                  <!-- الحاقیه‌ها -->
                  <div class="overflow-hidden rounded-lg border border-slate-200 dark:border-slate-700">
                    <div class="border-b border-slate-200 bg-white px-4 py-2.5 dark:border-slate-700 dark:bg-slate-900">
                      <h3 class="text-xs font-bold text-slate-800 dark:text-slate-100">
                        الحاقیه‌ها ({{ contract.addenda.length.toLocaleString('fa-IR') }})
                      </h3>
                    </div>

                    <p
                      v-if="contract.addenda.length === 0"
                      class="px-4 py-3 text-xs text-slate-500 dark:text-slate-400"
                    >
                      الحاقیه‌ای ثبت نشده است.
                    </p>

                    <div v-else class="overflow-x-auto">
                      <table class="min-w-full divide-y divide-slate-200 text-xs dark:divide-slate-700">
                        <thead class="bg-slate-100/70 dark:bg-slate-800/60">
                          <tr>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">شماره</th>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">کد</th>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">نوع</th>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">مبلغ ریالی جدید</th>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">مبلغ ارزی جدید</th>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">تاریخ جدید</th>
                          </tr>
                        </thead>
                        <tbody class="divide-y divide-slate-200 bg-white dark:divide-slate-700 dark:bg-slate-900">
                          <tr v-for="addendum in contract.addenda" :key="addendum.addendumNumber">
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              {{ addendum.addendumNumber.toLocaleString('fa-IR') }}
                            </td>
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              {{ addendum.addendumCode || '—' }}
                            </td>
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              {{ addendum.addendumType }}
                            </td>
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              {{ amount(addendum.details.newAmountIRR) }}
                            </td>
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              <template v-if="addendum.details.newAmountForeign !== null && addendum.details.newAmountForeign > 0">
                                {{ amount(addendum.details.newAmountForeign) }} {{ addendum.details.currencyUnit ?? '' }}
                              </template>
                              <template v-else>—</template>
                            </td>
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              {{ formatJalaliText(addendum.details.newContractDate) }}
                            </td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </div>

                  <!-- replanها -->
                  <div class="overflow-hidden rounded-lg border border-slate-200 dark:border-slate-700">
                    <div class="border-b border-slate-200 bg-white px-4 py-2.5 dark:border-slate-700 dark:bg-slate-900">
                      <h3 class="text-xs font-bold text-slate-800 dark:text-slate-100">
                        replanها ({{ contract.replans.length.toLocaleString('fa-IR') }})
                      </h3>
                    </div>

                    <p
                      v-if="contract.replans.length === 0"
                      class="px-4 py-3 text-xs text-slate-500 dark:text-slate-400"
                    >
                      replanی ثبت نشده است.
                    </p>

                    <div v-else class="overflow-x-auto">
                      <table class="min-w-full divide-y divide-slate-200 text-xs dark:divide-slate-700">
                        <thead class="bg-slate-100/70 dark:bg-slate-800/60">
                          <tr>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">مربوط به الحاقیه</th>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">شماره الحاقیه</th>
                            <th scope="col" class="whitespace-nowrap px-3 py-2 text-right font-bold text-slate-600 dark:text-slate-300">تاریخ replan</th>
                          </tr>
                        </thead>
                        <tbody class="divide-y divide-slate-200 bg-white dark:divide-slate-700 dark:bg-slate-900">
                          <tr v-for="(replan, index) in contract.replans" :key="index">
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              {{ replan.isRelatedToAddendum ? 'بله' : 'خیر' }}
                            </td>
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              {{ replan.relatedAddendumNumber === null ? '—' : replan.relatedAddendumNumber.toLocaleString('fa-IR') }}
                            </td>
                            <td class="whitespace-nowrap px-3 py-2 text-slate-700 dark:text-slate-200">
                              {{ formatJalaliText(replan.replanDate) }}
                            </td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <!-- خطای ذخیره -->
    <div
      v-if="saveError"
      role="alert"
      class="mt-4 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
    >
      {{ saveError }}
    </div>

    <!-- خطای حذف -->
    <div
      v-if="deleteError"
      role="alert"
      class="mt-4 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300"
    >
      {{ deleteError }}
    </div>

    <!-- مودال ویرایش قرارداد -->
    <ContractEditModal
      :open="editOpen"
      :contract="editing"
      :loading="saving"
      @save="onEditSave"
      @close="onCloseEdit"
    />

    <!-- تأیید ویرایش -->
    <ContractConfirmationModal
      :open="editConfirmOpen"
      :loading="saving"
      title="تأیید ویرایش اطلاعات"
      message="آیا از ویرایش اطلاعات مطمئن هستید؟"
      @confirm="onEditConfirm"
      @cancel="onEditCancel"
    />

    <!-- تأیید حذف -->
    <ContractConfirmationModal
      :open="deleteOpen"
      :loading="deleting"
      title="تأیید حذف قرارداد"
      message="آیا از حذف این قرارداد و اطلاعات آن مطمئن هستید؟"
      @confirm="onDeleteConfirm"
      @cancel="onDeleteCancel"
    />
  </section>
</template>
