<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

// عنوان صفحه در  breadcrumb لایه
const pageTitle = computed(() => (route.meta?.title as string) || 'گزارش‌های پروژه‌ها')
</script>

<template>
  <!--
    لایه‌ی رسمی «گزارش‌های پروژه‌ها»
    پایه‌ی بصری سیاه‌وسفید و خنثی؛ فقط پوسته‌ی صفحه را فراهم می‌کند.
  -->
  <div
    dir="rtl"
    class="flex min-h-screen flex-col bg-white text-slate-800 dark:bg-slate-950 dark:text-slate-200"
  >
    <!-- هدر -->
    <header
      class="sticky top-0 z-40 border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950"
    >
      <div class="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <div class="flex items-center gap-3">
          <img
            src="/img/RND/sisco-logo.png"
            alt="لوگوی شرکت فولاد سیرجان ایرانیان"
            class="h-10 w-auto object-contain sm:h-12"
          >
          <div class="leading-tight">
            <p class="text-sm font-bold text-slate-900 dark:text-white sm:text-base">
              سیستم کنترل پروژه‌ها
            </p>
            <p class="text-xs text-slate-500 dark:text-slate-400">
              شرکت فولاد سیرجان ایرانیان
            </p>
          </div>
        </div>

        <!-- نشان مسیر (breadcrumb) -->
        <nav aria-label="مسیر صفحه" class="hidden text-xs text-slate-500 dark:text-slate-400 sm:block">
          <ol class="flex items-center gap-1.5">
            <li>خانه</li>
            <li aria-hidden="true">/</li>
            <li class="font-medium text-slate-700 dark:text-slate-300">
              {{ pageTitle }}
            </li>
          </ol>
        </nav>
      </div>
    </header>

    <!-- محتوای صفحه -->
    <main class="flex-1">
      <div class="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
        <slot />
      </div>
    </main>

    <!-- فوتر -->
    <footer
      class="border-t border-slate-200 bg-slate-50 dark:border-slate-800 dark:bg-slate-900"
    >
      <div
        class="mx-auto max-w-6xl px-4 py-4 text-center text-xs text-slate-500 dark:text-slate-400"
      >
        تهیه و توسعه در امور فناوری، اطلاعات و ارتباطات شرکت فولاد سیرجان ایرانیان - تمامی حقوق محفوظ است ©
      </div>
    </footer>
  </div>
</template>
