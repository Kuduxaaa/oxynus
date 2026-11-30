<script setup lang="ts">
/**
 * The vault's engagement rules: whether active testing is allowed, the
 * daily request budget with today's count, the time zone, engagement
 * dates and testing windows, edited as a draft and saved together; and
 * the gate's recent decisions. Whether active work would be refused
 * right now is read from the backend, never guessed here.
 */

import { computed, onBeforeUnmount, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import { realtime } from '@/api/realtime'
import { engagementApi } from '@/api/resources'
import type { AuthorizationDecision, Engagement, EngagementRules } from '@/api/types'
import { t } from '@/i18n'
import { formatDateTime } from '@/i18n/format'
import { useUiStore } from '@/stores/ui'
import { DAYS, editable, newWindow, toggleDay, zones } from '@/utils/engagement'

interface Props {
  vaultId: number
}

const props = defineProps<Props>()

const ui = useUiStore()

const current = ref<Engagement | null>(null)
const draft = ref<EngagementRules | null>(null)
const recent = ref<AuthorizationDecision[]>([])
const saving = ref<boolean>(false)

const dirty = computed<boolean>(() => current.value !== null && draft.value !== null && JSON.stringify(editable(current.value)) !== JSON.stringify(draft.value))
const usage = computed<number>(() => {
  const today = current.value?.today
  const budget = current.value?.daily_budget

  return today && budget ? Math.min(today.used / budget, 1) : 0
})

let timer: number | undefined

async function load(): Promise<void> {
  try {
    const [engagement, decisions] = await Promise.all([engagementApi.get(props.vaultId), engagementApi.decisions(props.vaultId, undefined, 8)])

    if (!dirty.value) {
      draft.value = editable(engagement)
    }

    current.value = engagement
    recent.value = decisions
  } catch (error) {
    ui.fail(error)
  }
}

async function save(): Promise<void> {
  if (!draft.value) {
    return
  }

  saving.value = true

  try {
    current.value = await engagementApi.update(props.vaultId, draft.value)
    draft.value = editable(current.value)
    ui.notify(t('vaults.engagement.saved', { version: current.value.policy_version }))
  } catch (error) {
    ui.fail(error)
  } finally {
    saving.value = false
  }
}

function budgetInput(event: Event): void {
  if (draft.value) {
    const value = Number((event.target as HTMLInputElement).value)

    draft.value.daily_budget = Number.isFinite(value) && value >= 1 ? Math.round(value) : null
  }
}

const stop = realtime.on('engagement.updated', (message) => {
  if (message.data?.vault_id === props.vaultId) {
    void load()
  }
})

watch(() => props.vaultId, () => {
  draft.value = null
  void load()
}, { immediate: true })

timer = window.setInterval(() => void load(), 30_000)

onBeforeUnmount(() => {
  stop()
  window.clearInterval(timer)
})
</script>

<template>
  <section class="p-engagement" :aria-label="t('vaults.engagement.title')">
    <header>
      <h2>{{ t('vaults.engagement.title') }}</h2>
      <span v-if="current" class="p-engagement__version">{{ t('vaults.engagement.version', { version: current.policy_version }) }}</span>
    </header>

    <p v-if="current" class="p-engagement__now" :class="current.refused_now ? 'is-refused' : 'is-allowed'" role="status">
      <PIcon :name="current.refused_now ? 'stop' : 'check'" :size="13" />
      {{ current.refused_now ? current.refused_now.message : t('vaults.engagement.allowedNow') }}
    </p>

    <template v-if="draft && current">
      <label class="p-engagement__row">
        <span>
          <strong>{{ t('vaults.engagement.active') }}</strong>
          <small>{{ t('vaults.engagement.activeHint') }}</small>
        </span>
        <PToggle v-model="draft.active_testing" :aria-label="t('vaults.engagement.active')" />
      </label>

      <div class="p-engagement__row">
        <span>
          <strong>{{ t('vaults.engagement.budget') }}</strong>
          <small>{{ t('vaults.engagement.used', { used: current.today.used.toLocaleString() }) }}<template v-if="current.daily_budget"> / {{ current.daily_budget.toLocaleString() }}</template></small>
        </span>
        <input class="p-engagement__number" type="number" min="1" :value="draft.daily_budget ?? ''" :placeholder="t('vaults.engagement.noLimit')" :aria-label="t('vaults.engagement.budget')" @input="budgetInput" />
      </div>
      <div v-if="current.daily_budget" class="p-engagement__meter" :aria-hidden="true"><span :style="{ width: `${usage * 100}%` }" /></div>

      <div class="p-engagement__row">
        <span><strong>{{ t('vaults.engagement.timezone') }}</strong></span>
        <select v-model="draft.timezone" class="p-engagement__select" :aria-label="t('vaults.engagement.timezone')">
          <option v-for="zone in zones(draft.timezone)" :key="zone" :value="zone">{{ zone }}</option>
        </select>
      </div>

      <div class="p-engagement__row">
        <span><strong>{{ t('vaults.engagement.dates') }}</strong></span>
        <span class="p-engagement__dates">
          <input v-model="draft.starts_on" type="date" :aria-label="t('vaults.engagement.startsOn')" />
          <span>–</span>
          <input v-model="draft.ends_on" type="date" :aria-label="t('vaults.engagement.endsOn')" />
        </span>
      </div>

      <div class="p-engagement__windows">
        <div class="p-engagement__windows-head">
          <strong>{{ t('vaults.engagement.windows') }}</strong>
          <button type="button" class="p-engagement__add" @click="draft.windows.push(newWindow())">
            <PIcon name="plus" :size="11" /> {{ t('vaults.engagement.addWindow') }}
          </button>
        </div>
        <p v-if="!draft.windows.length" class="p-engagement__empty">{{ t('vaults.engagement.anyTime') }}</p>
        <div v-for="(span, index) in draft.windows" :key="index" class="p-engagement__window">
          <span class="p-engagement__days" role="group" :aria-label="t('vaults.engagement.days')">
            <button
              v-for="day in DAYS"
              :key="day"
              type="button"
              :class="{ 'is-on': span.days.includes(day) }"
              :aria-pressed="span.days.includes(day)"
              @click="draft.windows[index] = toggleDay(span, day)"
            >{{ t(`vaults.engagement.day.${day}`) }}</button>
          </span>
          <input v-model="span.start" type="time" :aria-label="t('vaults.engagement.from')" />
          <span>–</span>
          <input v-model="span.end" type="time" :aria-label="t('vaults.engagement.to')" />
          <button type="button" class="p-engagement__remove" :aria-label="t('vaults.engagement.removeWindow')" @click="draft.windows.splice(index, 1)">
            <PIcon name="close" :size="12" />
          </button>
        </div>
      </div>

      <div class="p-engagement__actions">
        <PButton variant="ghost" size="sm" :disabled="!dirty || saving" @click="draft = editable(current)">{{ t('vaults.engagement.discard') }}</PButton>
        <PButton variant="accent" size="sm" :disabled="!dirty || saving" @click="save">{{ saving ? t('vaults.engagement.saving') : t('vaults.engagement.save') }}</PButton>
      </div>

      <div v-if="recent.length" class="p-engagement__log">
        <strong>{{ t('vaults.engagement.decisions') }}</strong>
        <ul>
          <li v-for="item in recent" :key="item.id" :class="`is-${item.outcome}`">
            <span class="p-engagement__outcome">{{ t(`vaults.engagement.outcome.${item.outcome}`) }}</span>
            <span>{{ item.operation }}</span>
            <code>{{ item.host ?? '—' }}</code>
            <span v-if="item.actor === 'agent'" class="p-engagement__agent">{{ t('vaults.engagement.agent', { id: item.agent_id ?? '?' }) }}</span>
            <time :datetime="item.created_at">{{ formatDateTime(new Date(item.created_at)) }}</time>
            <small v-if="item.message">{{ item.message }}</small>
          </li>
        </ul>
      </div>
    </template>
  </section>
</template>

<style scoped src="./vault-engagement.css"></style>
