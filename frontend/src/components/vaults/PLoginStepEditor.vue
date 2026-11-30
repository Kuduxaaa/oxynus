<script setup lang="ts">
/**
 * One step of a login recipe: method, URL, headers (`Name: value` per
 * line), body, the status it must answer with, and the values it takes
 * from the answer for later steps and headers (`{{name}}`).
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { LoginSource } from '@/api/sessionProfileTypes'
import { t } from '@/i18n'
import type { StepDraft } from '@/utils/loginRecipe'

defineProps<{ index: number; count: number }>()

const step = defineModel<StepDraft>({ required: true })

const emit = defineEmits<{ remove: []; up: []; down: [] }>()

const SOURCES: LoginSource[] = ['json', 'header', 'regex']

function addRule(): void {
  step.value.extract.push({ name: '', source: 'json', expr: '' })
}
</script>

<template>
  <article class="p-login-step">
    <header class="p-login-step__head">
      <span class="p-login-step__index">{{ index + 1 }}</span>
      <input v-model="step.name" class="p-login-step__name" :placeholder="t('vaults.sessions.login.stepName')" :aria-label="t('vaults.sessions.login.stepName')" maxlength="120" />
      <button type="button" class="p-login-step__icon" :disabled="index === 0" :aria-label="t('vaults.sessions.login.up')" @click="emit('up')"><PIcon name="chevron-up" :size="14" /></button>
      <button type="button" class="p-login-step__icon" :disabled="index === count - 1" :aria-label="t('vaults.sessions.login.down')" @click="emit('down')"><PIcon name="chevron-down" :size="14" /></button>
      <button type="button" class="p-login-step__icon" :disabled="count === 1" :aria-label="t('vaults.sessions.login.removeStep')" @click="emit('remove')"><PIcon name="trash" :size="14" /></button>
    </header>

    <div class="p-login-step__line">
      <label class="p-login-step__method">
        <span class="sr-only">{{ t('vaults.sessions.login.method') }}</span>
        <select v-model="step.method">
          <option v-for="method in ['GET', 'POST', 'PUT', 'PATCH']" :key="method" :value="method">{{ method }}</option>
        </select>
      </label>
      <label class="p-login-step__url">
        <span class="sr-only">URL</span>
        <input v-model="step.url" placeholder="https://app.example/login" spellcheck="false" />
      </label>
      <label class="p-login-step__expect">
        <span>{{ t('vaults.sessions.login.expect') }}</span>
        <input v-model="step.expect_status" inputmode="numeric" maxlength="3" placeholder="—" />
      </label>
    </div>

    <label class="p-login-step__field">
      <span>{{ t('vaults.sessions.headers') }}</span>
      <textarea v-model="step.headers" rows="2" spellcheck="false" placeholder="Content-Type: application/x-www-form-urlencoded" />
    </label>

    <label class="p-login-step__field">
      <span>{{ t('vaults.sessions.login.body') }}</span>
      <textarea v-model="step.body" rows="3" spellcheck="false" placeholder="username={{username}}&amp;password={{password}}" />
    </label>

    <div class="p-login-step__rules">
      <span class="p-login-step__label">{{ t('vaults.sessions.login.takes') }}</span>

      <div v-for="(rule, at) in step.extract" :key="at" class="p-login-step__rule">
        <input v-model="rule.name" class="is-name" :placeholder="t('vaults.sessions.login.valueName')" :aria-label="t('vaults.sessions.login.valueName')" spellcheck="false" />
        <select v-model="rule.source" :aria-label="t('vaults.sessions.login.from')">
          <option v-for="source in SOURCES" :key="source" :value="source">{{ t(`vaults.sessions.login.source.${source}`) }}</option>
        </select>
        <input v-model="rule.expr" class="is-expr" :placeholder="t(`vaults.sessions.login.exprHint.${rule.source}`)" :aria-label="t('vaults.sessions.login.expr')" spellcheck="false" />
        <button type="button" class="p-login-step__icon" :aria-label="t('vaults.sessions.login.removeRule')" @click="step.extract.splice(at, 1)"><PIcon name="close" :size="13" /></button>
      </div>

      <button type="button" class="p-login-step__add" @click="addRule"><PIcon name="plus" :size="12" /> {{ t('vaults.sessions.login.addRule') }}</button>
    </div>
  </article>
</template>

<style scoped src="./login-recipe.css"></style>
