<script setup lang="ts">
/**
 * Top of a vault's overview: its name, program domain, platform and
 * program link, and the actions that start research in it. Deleting the
 * vault asks for a second, explicit click in place.
 */

import { ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PPlatformGlyph from '@/components/molecules/PPlatformGlyph.vue'
import type { Vault } from '@/types'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

interface Props {
  vault: Vault
}

const props = defineProps<Props>()

const ui = useUiStore()
const vaults = useVaultsStore()

const confirming = ref<boolean>(false)
const deleting = ref<boolean>(false)

watch(() => props.vault.id, () => {
  confirming.value = false
})

async function remove(): Promise<void> {
  const name = props.vault.name

  deleting.value = true

  try {
    await vaults.remove(props.vault.id)
    ui.notify(`Vault ${name} deleted`)
  } catch (error) {
    ui.fail(error)
  } finally {
    deleting.value = false
    confirming.value = false
  }
}
</script>

<template>
  <header class="p-vault-hero">
    <div class="p-vault-hero__identity">
      <span class="p-vault-hero__glyph"><PPlatformGlyph :platform="vault.platform" /></span>

      <div class="p-vault-hero__text">
        <h1>{{ vault.name }}</h1>
        <p>
          <span class="p-vault-hero__domain">{{ vault.target_domain }}</span>
          <span class="p-vault-hero__dot" />
          <span>{{ vault.platform.toLowerCase() }}</span>
          <template v-if="vault.program_url">
            <span class="p-vault-hero__dot" />
            <a :href="vault.program_url" target="_blank" rel="noopener noreferrer">
              Program page <PIcon name="external" :size="11" />
            </a>
          </template>
        </p>
      </div>
    </div>

    <div class="p-vault-hero__actions">
      <Transition name="p-vault-hero-swap" mode="out-in">
        <div v-if="confirming" key="confirm" class="p-vault-hero__confirm">
          <span>Deletes every target, scan, finding, capture and payload in it.</span>
          <PButton variant="ghost" :disabled="deleting" @click="confirming = false">Cancel</PButton>
          <button type="button" class="p-vault-hero__danger" :disabled="deleting" @click="remove">Delete vault</button>
        </div>

        <div v-else key="actions" class="p-vault-hero__buttons">
          <PButton variant="ghost" @click="confirming = true">Delete</PButton>
          <PButton variant="secondary" @click="ui.open('scan')">
            <template #icon><PIcon name="scan" :size="12" /></template>
            Run scan
          </PButton>
          <PButton variant="primary" @click="ui.open('target')">
            <template #icon><PIcon name="plus" :size="12" /></template>
            Add target
          </PButton>
        </div>
      </Transition>
    </div>
  </header>
</template>

<style scoped>
.p-vault-hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.p-vault-hero__identity {
  display: flex;
  align-items: center;
  gap: 16px;
  min-width: 0;
}

.p-vault-hero__glyph {
  width: 46px;
  height: 46px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-4);
  background: var(--surface-3);
  box-shadow:
    inset 0 0 0 1px var(--line),
    inset 0 1px 0 var(--sheen-strong);
}

.p-vault-hero__glyph :deep(.p-platform-glyph) {
  width: 100%;
  height: 100%;
  background: transparent;
}

.p-vault-hero__glyph :deep(svg) {
  width: 20px;
  height: 20px;
}

.p-vault-hero__text {
  min-width: 0;
}

.p-vault-hero__text h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-vault-hero__text p {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--fg-subtle);
}

.p-vault-hero__domain {
  font-family: var(--font-mono);
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-vault-hero__dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--fg-faint);
}

.p-vault-hero__text a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--fg-muted);
  transition: color var(--dur-fast) var(--ease);
}

.p-vault-hero__text a:hover {
  color: var(--fg);
}

.p-vault-hero__buttons,
.p-vault-hero__confirm {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-vault-hero__confirm span {
  max-width: 260px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--fg-subtle);
}

.p-vault-hero__danger {
  height: 30px;
  padding: 0 12px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--on-solid);
  background: var(--danger-solid);
  transition: background-color var(--dur-fast) var(--ease);
}

.p-vault-hero__danger:hover:not(:disabled) {
  background: var(--danger-solid-hover);
}

.p-vault-hero-swap-enter-active,
.p-vault-hero-swap-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease-out);
}

.p-vault-hero-swap-enter-from,
.p-vault-hero-swap-leave-to {
  opacity: 0;
  transform: translateX(6px);
}

@media (max-width: 639.98px) {
  .p-vault-hero {
    gap: 14px;
  }

  .p-vault-hero__identity {
    gap: 12px;
  }

  .p-vault-hero__glyph {
    width: 38px;
    height: 38px;
  }

  .p-vault-hero__text h1 {
    font-size: 24px;
  }

  .p-vault-hero__buttons {
    width: 100%;
  }

  .p-vault-hero__buttons > :last-child {
    margin-left: auto;
  }
}
</style>
