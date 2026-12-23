<script setup lang="ts">
import { nextTick, ref } from 'vue'
import AddendumForm from '~/components/Sisco_Projects/AddendumForm.vue'
import ContractConfirmationModal from '~/components/Sisco_Projects/ContractConfirmationModal.vue'
import ContractSubTabs from '~/components/Sisco_Projects/ContractSubTabs.vue'
import InitialContractForm from '~/components/Sisco_Projects/InitialContractForm.vue'
import ReplanForm from '~/components/Sisco_Projects/ReplanForm.vue'
import {
  useContractStore,
  type ContractRecordType,
} from '~/composables/Sisco_Projects/useContractStore'

type ContractSubTabId = 'initial' | 'addendum' | 'replan'

/**
 * بخش «تعریف قرارداد» شامل سه زیربخش قرارداد اولیه، الحاقیه و replan.
 * ثبت نهایی پس از تأیید در مودال و با ذخیره‌ساز mock انجام می‌شود.
 */
const store = useContractStore()

const activeSubTab = ref<ContractSubTabId>('initial')
const isConfirmOpen = ref(false)
const saving = ref(false)
const pending = ref<{ type: ContractRecordType, payload: unknown } | null>(null)
const statusMessage = ref('')
const statusType = ref<'success' | 'error'>('success')

const initialFormRef = ref<InstanceType<typeof InitialContractForm> | null>(null)
const addendumFormRef = ref<InstanceType<typeof AddendumForm> | null>(null)
const replanFormRef = ref<InstanceType<typeof ReplanForm> | null>(null)

function onFormSubmit(type: ContractRecordType, payload: unknown) {
  pending.value = { type, payload }
  isConfirmOpen.value = true
}

async function onConfirm() {
  const current = pending.value
  if (!current) {
    return
  }

  saving.value = true

  try {
    await store.save(current.type, current.payload)

    if (current.type === 'initial_contract') {
      initialFormRef.value?.reset()
    }
    else if (current.type === 'addendum') {
      addendumFormRef.value?.reset()
    }
    else {
      replanFormRef.value?.reset()
    }

    statusType.value = 'success'
    statusMessage.value = 'اطلاعات با موفقیت ثبت شد.'
  }
  catch {
    statusType.value = 'error'
    statusMessage.value = 'ثبت اطلاعات با خطا روبرو شد. لطفاً دوباره تلاش کنید.'
  }
  finally {
    saving.value = false
    isConfirmOpen.value = false
    pending.value = null
    await nextTick()
  }
}

function onCancel() {
  isConfirmOpen.value = false
  pending.value = null
}

function dismissStatus() {
  statusMessage.value = ''
}
</script>

<template>
  <section
    id="sisco-report-section-contract"
    role="tabpanel"
    aria-labelledby="sisco-report-tab-contract"
  >
    <div class="mb-4 flex items-center gap-2">
      <span
        class="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200"
      >
        <Icon icon="lucide:file-signature" class="h-4 w-4" aria-hidden="true" />
      </span>
      <h2 id="sisco-contract-title" class="text-base font-bold text-slate-900 dark:text-white sm:text-lg">
        تعریف قرارداد
      </h2>
    </div>

    <ContractSubTabs v-model="activeSubTab" />

    <div class="mt-5">
      <InitialContractForm
        v-if="activeSubTab === 'initial'"
        ref="initialFormRef"
        @submit="onFormSubmit('initial_contract', $event)"
      />

      <AddendumForm
        v-else-if="activeSubTab === 'addendum'"
        ref="addendumFormRef"
        @submit="onFormSubmit('addendum', $event)"
      />

      <ReplanForm
        v-else
        ref="replanFormRef"
        @submit="onFormSubmit('replan', $event)"
      />
    </div>

    <!-- پیام وضعیت ثبت -->
    <div
      v-if="statusMessage"
      role="status"
      :class="[
        'mt-4 flex items-start justify-between gap-3 rounded-lg border px-4 py-3 text-sm',
        statusType === 'success'
          ? 'border-slate-300 bg-slate-50 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200'
          : 'border-red-300 bg-red-50 text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300',
      ]"
    >
      <span class="flex items-start gap-2">
        <Icon
          :icon="statusType === 'success' ? 'lucide:check' : 'lucide:alert-circle'"
          class="mt-0.5 h-4 w-4 flex-shrink-0"
          aria-hidden="true"
        />
        <span>{{ statusMessage }}</span>
      </span>
      <button
        type="button"
        class="flex-shrink-0 rounded p-1 text-slate-400 transition-colors hover:bg-slate-200 hover:text-slate-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30 dark:hover:bg-slate-800"
        aria-label="بستن پیام"
        @click="dismissStatus"
      >
        <Icon icon="lucide:x" class="h-4 w-4" aria-hidden="true" />
      </button>
    </div>

    <ContractConfirmationModal
      :open="isConfirmOpen"
      :loading="saving"
      @confirm="onConfirm"
      @cancel="onCancel"
    />
  </section>
</template>
