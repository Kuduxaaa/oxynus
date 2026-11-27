<script setup lang="ts">
/**
 * Proxy settings: getting a browser connected, where the proxy listens,
 * and the interception CA certificate.
 *
 * The listening interface and port are saved on the backend, which
 * restarts a running listener on the new address (and keeps the old one if
 * the new address cannot be bound). Unsaved changes raise a save bar from
 * the bottom. In a Docker deployment the bind address is fixed by the
 * container and the listener card is read-only. Only the CA's public
 * certificate is exported; the private key never leaves the backend.
 */

import { computed, onMounted, ref, watch } from 'vue'
import PButton from '../atoms/PButton.vue'
import PIcon from '../atoms/PIcon.vue'
import { proxyApi } from '@/api/resources'
import type { ProxySettings } from '@/api/types'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

const LOOPBACK = new Set(['127.0.0.1', '::1', 'localhost'])

const proxy = useProxyStore()
const ui = useUiStore()
const vaults = useVaultsStore()

const settings = ref<ProxySettings | null>(null)
const loadError = ref<string | null>(null)
const host = ref<string>('')
const port = ref<number>(8080)
const saving = ref<boolean>(false)
const toggling = ref<boolean>(false)

const address = computed<string>(() => (proxy.status ? `${proxy.status.host}:${proxy.status.port}` : '—'))

const portError = computed<string | null>(() =>
  Number.isInteger(port.value) && port.value >= 1 && port.value <= 65535 ? null : 'Port must be between 1 and 65535',
)

const dirty = computed<boolean>(() =>
  Boolean(settings.value && (host.value !== settings.value.host || port.value !== settings.value.port)),
)

const exposedChoice = computed<boolean>(() => Boolean(host.value) && !LOOPBACK.has(host.value))

const steps = computed(() => [
  {
    done:  proxy.capturingHere,
    title: 'Capture into this vault',
    text:  proxy.capturingHere ? `Traffic is recorded into ${vaults.active?.name ?? 'this vault'}.` : 'Start the proxy so traffic is recorded here.',
  },
  {
    done:  null,
    title: `Set the browser proxy to ${address.value}`,
    text:  'Use it for both HTTP and HTTPS, or use a proxy extension such as FoxyProxy.',
  },
  {
    done:  null,
    title: 'Trust the Phantom CA',
    text:  'Install the certificate below so HTTPS can be read.',
  },
])

watch(settings, (value) => {
  if (value) {
    host.value = value.host
    port.value = value.port
  }
})

onMounted(load)

async function load(): Promise<void> {
  loadError.value = null

  try {
    settings.value = await proxyApi.settings()
  } catch (error) {
    loadError.value = error instanceof Error ? error.message : 'Could not load proxy settings'
  }
}

async function save(): Promise<void> {
  if (portError.value || !dirty.value) {
    return
  }

  saving.value = true

  try {
    settings.value = await proxyApi.saveSettings({ host: host.value, port: port.value })
    await proxy.loadStatus()
    ui.notify(proxy.status?.running ? 'Proxy restarted on the new address' : 'Proxy address saved')
  } catch (error) {
    ui.fail(error)
  } finally {
    saving.value = false
  }
}

function discard(): void {
  if (settings.value) {
    host.value = settings.value.host
    port.value = settings.value.port
  }
}

function step(delta: number): void {
  port.value = Math.min(65535, Math.max(1, (Number.isFinite(port.value) ? port.value : 8080) + delta))
}

async function copyAddress(): Promise<void> {
  try {
    await navigator.clipboard.writeText(address.value)
    ui.notify('Copied proxy address')
  } catch (error) {
    ui.fail(error)
  }
}

async function toggleCapture(): Promise<void> {
  toggling.value = true

  try {
    await proxy.togglePause()
  } catch (error) {
    ui.fail(error)
  } finally {
    toggling.value = false
  }
}
</script>

<template>
  <div class="p-settings">
    <div class="p-settings__column">
      <section class="p-settings__card">
        <header class="p-settings__head">
          <span class="p-settings__icon"><PIcon name="globe" :size="16" /></span>
          <div>
            <h2>Connect a browser</h2>
            <p>Three steps and the history starts filling in.</p>
          </div>
        </header>

        <div class="p-settings__address">
          <div>
            <span class="p-settings__caption">Proxy address</span>
            <span class="p-settings__value">{{ address }}</span>
          </div>

          <PButton size="sm" variant="secondary" @click="copyAddress">
            <template #icon><PIcon name="copy" :size="12" /></template>Copy
          </PButton>
        </div>

        <ol class="p-settings__steps">
          <li v-for="(item, index) in steps" :key="item.title" :class="{ 'is-done': item.done }">
            <span class="p-settings__step">
              <PIcon v-if="item.done" name="check" :size="12" />
              <template v-else>{{ index + 1 }}</template>
            </span>

            <div>
              <strong>{{ item.title }}</strong>
              <p>{{ item.text }}</p>
            </div>

            <PButton
              v-if="index === 0"
              size="sm"
              :variant="proxy.capturingHere ? 'ghost' : 'accent'"
              :disabled="toggling || !vaults.active"
              @click="toggleCapture"
            >
              {{ proxy.capturingHere ? 'Stop' : 'Start capture' }}
            </PButton>
          </li>
        </ol>
      </section>

      <section class="p-settings__card">
        <header class="p-settings__head">
          <span class="p-settings__icon"><PIcon name="proxy" :size="16" /></span>
          <div>
            <h2>Listener</h2>
            <p>Where the proxy accepts connections. Loopback keeps it private to this machine.</p>
          </div>
        </header>

        <div v-if="loadError" class="p-settings__error">
          {{ loadError }}
          <PButton size="sm" variant="ghost" @click="load">Try again</PButton>
        </div>

        <div v-else-if="!settings" class="p-settings__skeleton">
          <div v-for="line in 3" :key="line" class="phantom-skeleton" />
        </div>

        <template v-else>
          <div class="p-settings__label">Interface</div>

          <div class="p-settings__options" role="radiogroup" aria-label="Listening interface">
            <button
              v-for="item in settings.interfaces"
              :key="item.address"
              type="button"
              role="radio"
              class="p-settings__option"
              :class="{ 'is-on': host === item.address }"
              :aria-checked="host === item.address"
              :disabled="!settings.configurable"
              @click="host = item.address"
            >
              <span class="p-settings__radio" />
              <span class="p-settings__option-text">
                <strong>{{ item.label }}</strong>
                <code>{{ item.address }}</code>
              </span>
              <span v-if="!LOOPBACK.has(item.address)" class="p-settings__tag">Network</span>
            </button>
          </div>

          <div class="p-settings__label">Port</div>

          <div class="p-settings__port">
            <button type="button" aria-label="Decrease port" :disabled="!settings.configurable" @click="step(-1)">−</button>
            <input
              v-model.number="port"
              type="number"
              min="1"
              max="65535"
              inputmode="numeric"
              aria-label="Port"
              :disabled="!settings.configurable"
            />
            <button type="button" aria-label="Increase port" :disabled="!settings.configurable" @click="step(1)">+</button>
          </div>

          <p v-if="portError" class="p-settings__error">{{ portError }}</p>

          <Transition name="p-settings__fade">
            <p v-if="exposedChoice" class="p-settings__warn">
              <PIcon name="lock" :size="14" />
              Devices on this network will be able to route traffic through Phantom and read
              decrypted HTTPS. Use this only on networks you trust.
            </p>
          </Transition>

          <p v-if="!settings.configurable" class="p-settings__note">
            This deployment fixes the listening address (for example inside Docker). Change it in
            the deployment configuration.
          </p>
        </template>
      </section>

      <section class="p-settings__card">
        <header class="p-settings__head">
          <span class="p-settings__icon"><PIcon name="lock" :size="16" /></span>
          <div>
            <h2>CA certificate</h2>
            <p>
              Phantom signs certificates for the sites you visit with its own authority. Trust it in
              your browser or system store to inspect HTTPS. Only the public certificate is
              exported; the private key stays on the backend.
            </p>
          </div>
        </header>

        <div class="p-settings__ca">
          <a v-if="proxy.status?.ca_cert_url" class="p-settings__download" :href="proxy.status.ca_cert_url" download>
            <PIcon name="lock" :size="14" />
            Download phantom-ca.pem
          </a>

          <span class="p-settings__hint">Firefox: Settings → Certificates → Import. Chrome / system: open the file and trust it for websites.</span>
        </div>
      </section>
    </div>

    <Transition name="p-settings__bar">
      <div v-if="dirty" class="p-settings__savebar" role="region" aria-label="Unsaved changes">
        <span>
          Listen on <code>{{ host }}:{{ port }}</code>
        </span>
        <PButton variant="ghost" :disabled="saving" @click="discard">Discard</PButton>
        <PButton variant="accent" :disabled="Boolean(portError) || saving" @click="save">
          {{ saving ? 'Applying…' : proxy.status?.running ? 'Apply and restart' : 'Save' }}
        </PButton>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.p-settings {
  position: relative;
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.p-settings__column {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-width: 760px;
  margin: 0 auto;
  padding: 28px 28px 120px;
}

.p-settings__card {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 20px 22px 22px;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow:
    inset 0 0 0 1px var(--line),
    inset 0 1px 0 rgba(255, 255, 255, 0.03);
}

.p-settings__head {
  display: flex;
  gap: 14px;
}

.p-settings__icon {
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-3);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg-muted);
}

.p-settings__head h2 {
  margin: 2px 0 0;
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
}

.p-settings__head p {
  margin: 4px 0 0;
  font-size: 13px;
  line-height: 1.55;
  color: var(--fg-subtle);
  text-wrap: pretty;
}

.p-settings__address {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 14px 14px 18px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-settings__address > div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.p-settings__caption {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-settings__value {
  font-family: var(--font-mono);
  font-size: 18px;
  color: var(--fg);
}

.p-settings__steps {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-settings__steps li {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 6px;
  border-radius: var(--r-2);
}

.p-settings__steps li > div {
  flex: 1;
  min-width: 0;
}

.p-settings__steps strong {
  font-size: 13px;
  font-weight: 500;
  color: var(--fg);
}

.p-settings__steps p {
  margin: 2px 0 0;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-settings__step {
  width: 24px;
  height: 24px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--fg-subtle);
  transition:
    background-color var(--dur) var(--ease),
    color var(--dur) var(--ease);
}

.is-done .p-settings__step {
  background: rgba(134, 199, 154, 0.16);
  box-shadow: none;
  color: var(--ok);
}

.p-settings__label {
  margin-bottom: -8px;
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-muted);
}

.p-settings__options {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 8px;
}

.p-settings__option {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  text-align: left;
  transition:
    box-shadow var(--dur) var(--ease),
    background-color var(--dur) var(--ease),
    transform var(--dur-fast) var(--ease-out);
}

.p-settings__option:hover:not(:disabled) {
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-settings__option:active:not(:disabled) {
  transform: scale(0.99);
}

.p-settings__option:disabled {
  cursor: default;
  opacity: 0.7;
}

.p-settings__option.is-on {
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px var(--accent-strong);
}

.p-settings__radio {
  position: relative;
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  border-radius: 50%;
  box-shadow: inset 0 0 0 1.5px var(--line-strong);
  transition: box-shadow var(--dur) var(--ease);
}

.p-settings__radio::after {
  content: '';
  position: absolute;
  inset: 4px;
  border-radius: 50%;
  background: var(--accent);
  transform: scale(0);
  transition: transform var(--dur) var(--ease-out);
}

.is-on .p-settings__radio {
  box-shadow: inset 0 0 0 1.5px var(--accent);
}

.is-on .p-settings__radio::after {
  transform: scale(1);
}

.p-settings__option-text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.p-settings__option-text strong {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-settings__option-text code {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-subtle);
}

.p-settings__tag {
  flex-shrink: 0;
  padding: 2px 7px;
  border-radius: 6px;
  background: var(--sev-medium-bg);
  font-size: 10.5px;
  font-weight: 500;
  color: var(--warn);
}

.p-settings__port {
  display: inline-flex;
  align-items: center;
  width: 180px;
  height: 40px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: hidden;
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-settings__port:focus-within {
  box-shadow:
    inset 0 0 0 1px var(--focus),
    0 0 0 3px var(--accent-soft);
}

.p-settings__port button {
  width: 40px;
  height: 100%;
  font-size: 16px;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-settings__port button:hover:not(:disabled) {
  color: var(--fg);
  background: var(--hover);
}

.p-settings__port input {
  flex: 1;
  min-width: 0;
  height: 100%;
  border: 0;
  outline: none;
  background: transparent;
  text-align: center;
  font-family: var(--font-mono);
  font-size: 14px;
  color: var(--fg);
  appearance: textfield;
}

.p-settings__port input::-webkit-inner-spin-button,
.p-settings__port input::-webkit-outer-spin-button {
  appearance: none;
  margin: 0;
}

.p-settings__warn {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  margin: 0;
  padding: 12px 14px;
  border-radius: var(--r-3);
  background: var(--sev-medium-bg);
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--warn);
}

.p-settings__note,
.p-settings__hint {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-faint);
}

.p-settings__error {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-size: 12.5px;
  color: var(--err);
}

.p-settings__skeleton {
  display: grid;
  gap: 10px;
}

.p-settings__skeleton > * {
  height: 44px;
  border-radius: var(--r-3);
}

.p-settings__ca {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.p-settings__download {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 36px;
  padding: 0 16px;
  border-radius: var(--r-3);
  background: var(--fg);
  font-size: 13px;
  font-weight: 600;
  color: var(--bg);
  transition:
    transform var(--dur-fast) var(--ease-out),
    opacity var(--dur-fast) var(--ease);
}

.p-settings__download:hover {
  opacity: 0.9;
}

.p-settings__download:active {
  transform: scale(0.97);
}

.p-settings__hint {
  flex: 1;
  min-width: 220px;
}

.p-settings__savebar {
  position: sticky;
  bottom: 18px;
  display: flex;
  align-items: center;
  gap: 10px;
  width: fit-content;
  margin: -96px auto 18px;
  padding: 8px 8px 8px 18px;
  border-radius: var(--r-full);
  background: rgba(24, 24, 24, 0.9);
  backdrop-filter: blur(16px) saturate(140%);
  -webkit-backdrop-filter: blur(16px) saturate(140%);
  box-shadow: var(--shadow-floating);
  font-size: 13px;
  color: var(--fg-muted);
}

.p-settings__savebar span {
  margin-right: 8px;
}

.p-settings__savebar code {
  font-family: var(--font-mono);
  color: var(--fg);
}

.p-settings__bar-enter-active {
  transition:
    opacity 220ms var(--ease-out),
    transform 320ms cubic-bezier(0.34, 1.4, 0.64, 1);
}

.p-settings__bar-leave-active {
  transition:
    opacity 140ms var(--ease),
    transform 140ms var(--ease);
}

.p-settings__bar-enter-from,
.p-settings__bar-leave-to {
  opacity: 0;
  transform: translateY(16px);
}

.p-settings__fade-enter-active,
.p-settings__fade-leave-active {
  transition: opacity var(--dur) var(--ease);
}

.p-settings__fade-enter-from,
.p-settings__fade-leave-to {
  opacity: 0;
}
</style>
