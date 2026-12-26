/**
 * کلاس‌های استاندارد دکمه‌ها برای بخش «گزارش‌های پروژه‌ها».
 * - دکمه‌ی اصلی/اقدام: بنفش (primary)
 * - دکمه‌ی «بله»: سبز
 * - دکمه‌ی «خیر»: قرمز
 * - دکمه‌ی ثانویه: خنثی (سياه‌وسفید)
 */

/** دکمه‌ی اصلی / اقدام اصلی — بنفش */
export const PRIMARY_BUTTON = [
  'inline-flex items-center justify-center gap-2 rounded-lg',
  'bg-primary-600 px-6 py-2.5 text-sm font-medium text-white shadow-sm',
  'transition-colors hover:bg-primary-700',
  'focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-500/40',
  'disabled:cursor-not-allowed disabled:opacity-50',
  'dark:bg-primary-500 dark:hover:bg-primary-400',
].join(' ')

/** دکمه‌ی تأیید «بله» — سبز */
export const YES_BUTTON = [
  'inline-flex items-center justify-center gap-2 rounded-lg',
  'bg-green-600 px-6 py-2 text-sm font-medium text-white shadow-sm',
  'transition-colors hover:bg-green-700',
  'focus:outline-none focus-visible:ring-2 focus-visible:ring-green-500/40',
  'disabled:cursor-not-allowed disabled:opacity-50',
  'dark:bg-green-500 dark:hover:bg-green-400',
].join(' ')

/** دکمه‌ی رد «خیر» — قرمز */
export const NO_BUTTON = [
  'inline-flex items-center justify-center gap-2 rounded-lg',
  'bg-red-600 px-6 py-2 text-sm font-medium text-white shadow-sm',
  'transition-colors hover:bg-red-700',
  'focus:outline-none focus-visible:ring-2 focus-visible:ring-red-500/40',
  'disabled:cursor-not-allowed disabled:opacity-50',
  'dark:bg-red-500 dark:hover:bg-red-400',
].join(' ')

/** دکمه‌ی ثانویه (مثلاً «صفحه قبل» یا «انصراف») — خنثی */
export const SECONDARY_BUTTON = [
  'inline-flex items-center justify-center gap-2 rounded-lg',
  'border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 shadow-sm',
  'transition-colors hover:bg-slate-100',
  'focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30',
  'disabled:cursor-not-allowed disabled:opacity-50',
  'dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800',
].join(' ')

/** دکمه‌ی اصلی فشرده — بنفش (برای ستون «عملیات» جدول) */
export const PRIMARY_BUTTON_SM = [
  'inline-flex items-center justify-center gap-1.5 rounded-md',
  'bg-primary-600 px-3 py-1.5 text-xs font-medium text-white shadow-sm',
  'transition-colors hover:bg-primary-700',
  'focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-500/40',
  'disabled:cursor-not-allowed disabled:opacity-50',
  'dark:bg-primary-500 dark:hover:bg-primary-400',
].join(' ')

/** دکمه‌ی حذف فشرده — قرمز (برای ستون «عملیات» جدول) */
export const NO_BUTTON_SM = [
  'inline-flex items-center justify-center gap-1.5 rounded-md',
  'bg-red-600 px-3 py-1.5 text-xs font-medium text-white shadow-sm',
  'transition-colors hover:bg-red-700',
  'focus:outline-none focus-visible:ring-2 focus-visible:ring-red-500/40',
  'disabled:cursor-not-allowed disabled:opacity-50',
  'dark:bg-red-500 dark:hover:bg-red-400',
].join(' ')

/** دکمه‌ی ثانویه‌ی فشرده — خنثی (مثلاً «افزودن الحاقیه») */
export const SECONDARY_BUTTON_SM = [
  'inline-flex items-center justify-center gap-1.5 rounded-md',
  'border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm',
  'transition-colors hover:bg-slate-100',
  'focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/30',
  'disabled:cursor-not-allowed disabled:opacity-50',
  'dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800',
].join(' ')
