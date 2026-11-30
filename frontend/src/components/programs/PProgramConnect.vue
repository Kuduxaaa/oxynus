<script setup lang="ts">
/**
 * Connect a researcher account, or replace an account's token. The
 * credentials are checked with the platform before anything is kept;
 * the token is stored encrypted and never shown again. Phantom only
 * reads through the platform's official researcher API.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PComposer from '@/components/organisms/PComposer.vue'
import type { BountyAccount } from '@/api/bountyTypes'
import { useBountyStore } from '@/stores/bounty'
import { useUiStore } from '@/stores/ui'

interface Props {
  open:     boolean
  account?: BountyAccount | null
}

const props = withDefaults(defineProps<Props>(), { account: null })

const emit = defineEmits<{ 'update:open': [value: boolean]; connected: [account: BountyAccount] }>()

const bounty = useBountyStore()
const ui = useUiStore()

const label = ref<string>('HackerOne')
const username = ref<string>('')
const token = ref<string>('')
const working = ref<boolean>(false)
const problem = ref<string>('')

const replacing = computed<boolean>(() => props.account !== null)
const ready = computed<boolean>(() => Boolean(token.value.trim()) && (replacing.value || Boolean(label.value.trim() && username.value.trim())))

watch(() => props.open, (open) => {
  if (open) {
    token.value = ''
    problem.value = ''
    username.value = props.account?.username ?? ''
  }
})

async function submit(): Promise<void> {
  working.value = true
  problem.value = ''

  try {
    if (props.account) {
      await bounty.replaceToken(props.account.id, token.value.trim())
      ui.notify(`Token replaced for ${props.account.label}`)
    } else {
      const account = await bounty.connect({ provider: 'hackerone', label: label.value.trim(), username: username.value.trim(), token: token.value.trim() })

      ui.notify(`Connected ${account.label}`)
      emit('connected', account)
    }

    token.value = ''
    emit('update:open', false)
  } catch (failure) {
    problem.value = failure instanceof Error ? failure.message : 'The platform refused these credentials'
  } finally {
    working.value = false
  }
}
</script>

<template>
  <PComposer
    :open="open"
    :title="replacing ? `Replace token · ${account?.label}` : 'Connect a HackerOne account'"
    icon="key"
    description="An API token from your HackerOne settings (API Token). Phantom checks it, keeps it encrypted on this machine and only reads: programs, their rules and scopes."
    @update:open="(value) => emit('update:open', value)"
  >
    <form class="p-connect" @submit.prevent="submit">
      <label v-if="!replacing">
        <span>Label</span>
        <input v-model="label" type="text" maxlength="80" autocomplete="off" />
      </label>

      <label v-if="!replacing">
        <span>API username</span>
        <input v-model="username" type="text" maxlength="120" autocomplete="off" spellcheck="false" />
      </label>

      <label>
        <span>API token</span>
        <input v-model="token" type="password" maxlength="500" autocomplete="new-password" spellcheck="false" />
      </label>

      <p v-if="problem" class="p-connect__problem" role="alert">{{ problem }}</p>

      <footer>
        <PButton type="submit" variant="accent" size="md" :disabled="!ready || working">{{ working ? 'Checking…' : replacing ? 'Replace token' : 'Connect' }}</PButton>
      </footer>
    </form>
  </PComposer>
</template>

<style scoped>
.p-connect {
  display: flex;
  flex-direction: column;
  gap: 14px;
  max-width: 440px;
}

.p-connect label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-muted);
}

.p-connect input {
  height: 34px;
  padding: 0 10px;
  border: 0;
  border-radius: var(--r-2);
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font: inherit;
  font-size: 13px;
  color: var(--fg);
}

.p-connect input:focus {
  box-shadow: inset 0 0 0 1px var(--focus);
}

.p-connect__problem {
  margin: 0;
  font-size: 12.5px;
  color: var(--err);
}

.p-connect footer {
  display: flex;
  justify-content: flex-end;
}
</style>
