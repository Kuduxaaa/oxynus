/**
 * Locale-aware formatting and the language preference: English output
 * stays as it was before translation, Russian uses its own words,
 * grouping and decimal comma, and switching takes effect at once.
 */

import { afterEach, describe, expect, it } from 'vitest'
import { activeLocale, i18n, t, tn } from '@/i18n'
import { formatBytes, formatBytesCompact, formatNumber, shortDuration, shortUnit, timeAgo, timeFromNow } from '@/i18n/format'
import { browserLocale, isLocale } from '@/i18n/locale'

const NOW = Date.parse('2026-05-20T12:00:00Z')

function minutesAgo(minutes: number): Date {
  return new Date(NOW - minutes * 60_000)
}

afterEach(() => {
  i18n.global.locale.value = 'en'
})

describe('formatting in English', () => {
  it('keeps compact ages and sizes', () => {
    expect(activeLocale()).toBe('en')
    expect(timeAgo(minutesAgo(0), NOW)).toBe('just now')
    expect(timeAgo(minutesAgo(8), NOW)).toBe('8m ago')
    expect(timeAgo(minutesAgo(180), NOW)).toBe('3h ago')
    expect(timeAgo(minutesAgo(2 * 1440), NOW)).toBe('2d ago')
    expect(timeFromNow(new Date(NOW + 3 * 1440 * 60_000), NOW)).toBe('in 3d')
    expect(shortUnit(4, 'hours')).toBe('4h')
    expect(shortDuration(185)).toBe('3m 05s')
    expect(formatBytesCompact(1023)).toBe('1023B')
    expect(formatBytesCompact(12_595)).toBe('12.3K')
    expect(formatBytes(3_250_586)).toBe('3.1 MB')
    expect(formatNumber(1234)).toBe('1,234')
  })

  it('picks plural forms', () => {
    expect(tn('common.counts.items', 1)).toBe('1 item')
    expect(tn('common.counts.items', 1200)).toBe('1,200 items')
  })
})

describe('formatting in Russian', () => {
  it('uses Russian words, grouping and plural forms', () => {
    i18n.global.locale.value = 'ru'

    expect(timeAgo(minutesAgo(8), NOW)).toBe('8 мин назад')
    expect(timeAgo(minutesAgo(10 * 1440), NOW)).toBe('10 мая')
    expect(shortUnit(4, 'hours')).toBe('4 ч')
    expect(formatBytesCompact(12_595)).toBe('12,3 КБ')
    expect(formatNumber(1234).replace(/\s/g, ' ')).toBe('1 234')
    expect(tn('common.counts.items', 1)).toBe('1 элемент')
    expect(tn('common.counts.items', 3)).toBe('3 элемента')
    expect(tn('common.counts.items', 11)).toBe('11 элементов')
    expect(t('common.actions.save')).toBe('Сохранить')
  })
})

describe('language preference', () => {
  it('defaults to Russian only for a Russian browser', () => {
    expect(browserLocale('ru-RU')).toBe('ru')
    expect(browserLocale('ru')).toBe('ru')
    expect(browserLocale('en-GB')).toBe('en')
    expect(browserLocale('uk-UA')).toBe('en')
    expect(browserLocale(undefined)).toBe('en')
    expect(isLocale('ru')).toBe(true)
    expect(isLocale('de')).toBe(false)
  })
})
