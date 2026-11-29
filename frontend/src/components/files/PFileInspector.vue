<script setup lang="ts">
/**
 * What is known about the open file: type as read from its bytes, size,
 * SHA-256 (verified against the stored content on request), where it
 * came from and who wrote it, the findings and reports it is attached to
 * as evidence, and its revisions. A past revision is made current again
 * as a new revision, after a confirmation in place.
 */

import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { attachmentsApi, filesApi } from '@/api/resources'
import type { FileAttachment, FileRevision, FileVerify, VaultFile } from '@/api/fileTypes'
import { useOpenObject } from '@/composables/useOpenObject'
import { t } from '@/i18n'
import { formatDateTime } from '@/i18n/format'
import { useFilesStore } from '@/stores/files'
import { useNoteFoldersStore } from '@/stores/noteFolders'
import { useUiStore } from '@/stores/ui'
import { formatBytes } from '@/utils/format'
import { utcDate } from '@/utils/files/kinds'
import { folderPath } from '@/utils/notes/folders'

interface Props {
  file: VaultFile
}

const props = defineProps<Props>()

const files = useFilesStore()
const folders = useNoteFoldersStore()
const ui = useUiStore()
const openObject = useOpenObject()
const router = useRouter()

type Source = 'upload' | 'created' | 'duplicate' | 'note'

const SOURCES: Source[] = ['upload', 'created', 'duplicate', 'note']

const revisions = ref<FileRevision[]>([])
const attachedTo = ref<FileAttachment[]>([])
const verified = ref<FileVerify | null>(null)
const checking = ref<boolean>(false)
const restoring = ref<number | null>(null)

const facts = computed<{ label: string; value: string; mono?: boolean }[]>(() => [
  { label: t('files.inspector.type'), value: `${t(`files.kind.${props.file.kind}`)} · ${props.file.mime}` },
  { label: t('files.inspector.size'), value: `${formatBytes(props.file.size)} (${props.file.size.toLocaleString()} B)` },
  { label: t('files.inspector.folder'), value: folderPath(folders.folders, props.file.folder_id) || t('files.place.unfiled') },
  { label: t('files.inspector.source'), value: [source(props.file.source), props.file.origin].filter(Boolean).join(' · ') },
  { label: t('files.inspector.creator'), value: who(props.file.creator, props.file.creator_agent_id) },
  { label: t('files.inspector.lastWriter'), value: who(props.file.actor, props.file.agent_id) },
  { label: t('files.inspector.created'), value: when(props.file.created_at) },
  { label: t('files.inspector.updated'), value: when(props.file.updated_at) },
  { label: t('files.inspector.id'), value: `file:${props.file.id}`, mono: true },
])

/**
 * How a file came to be, in words; an unknown source as written.
 */
function source(value: string): string {
  return SOURCES.includes(value as Source) ? t(`files.source.${value as Source}`) : value
}

function who(actor: string, agent: number | null): string {
  return actor === 'agent' ? t('files.inspector.agent', { id: agent ?? '?' }) : t('files.inspector.you')
}

function when(value: string | null): string {
  return value ? formatDateTime(utcDate(value)) : '—'
}

async function loadRevisions(): Promise<void> {
  try {
    revisions.value = await filesApi.revisions(props.file.vault_id, props.file.id)
  } catch (error) {
    ui.fail(error)
  }
}

async function loadAttachments(): Promise<void> {
  attachedTo.value = await attachmentsApi.ofFile(props.file.vault_id, props.file.id).catch(() => [])
}

/**
 * Open the finding or report an attachment belongs to.
 */
function openAttached(item: FileAttachment): void {
  if (item.kind === 'finding') {
    openObject('finding', item.object_id)
  } else {
    void router.push({ path: '/reports', query: { report: String(item.object_id) } })
  }
}

async function verify(): Promise<void> {
  checking.value = true

  try {
    verified.value = await filesApi.verify(props.file.vault_id, props.file.id)
  } catch (error) {
    ui.fail(error)
  } finally {
    checking.value = false
  }
}

async function restore(number: number): Promise<void> {
  restoring.value = null

  const file = await filesApi.restoreRevision(props.file.vault_id, props.file.id, number).catch((error) => {
    ui.fail(error)

    return null
  })

  if (file) {
    files.replace(file)
    ui.notify(t('files.inspector.restored', { number }))
  }
}

watch(() => [props.file.id, props.file.revision], () => {
  verified.value = null
  restoring.value = null
  void loadRevisions()
  void loadAttachments()
}, { immediate: true })
</script>

<template>
  <aside class="p-file-inspector" :aria-label="t('files.inspector.label')">
    <section>
      <h3>{{ t('files.inspector.details') }}</h3>
      <dl>
        <template v-for="fact in facts" :key="fact.label">
          <dt>{{ fact.label }}</dt>
          <dd :class="{ 'is-mono': fact.mono }">{{ fact.value }}</dd>
        </template>
      </dl>

      <p v-if="file.flags.length" class="p-file-inspector__flags">
        <PIcon name="shield" :size="12" />
        {{ file.flags.join(', ') }}
      </p>
    </section>

    <section>
      <h3>{{ t('files.inspector.checksum') }}</h3>
      <code class="p-file-inspector__hash">{{ file.sha256 }}</code>
      <div class="p-file-inspector__verify">
        <PButton variant="secondary" size="sm" :disabled="checking" @click="verify">
          {{ checking ? t('files.inspector.verifying') : t('files.inspector.verify') }}
        </PButton>
        <span v-if="verified" :class="verified.ok ? 'is-ok' : 'is-bad'" role="status">
          {{ verified.ok ? t('files.inspector.intact') : t('files.inspector.mismatch') }}
        </span>
      </div>
    </section>

    <section v-if="attachedTo.length">
      <h3>{{ t('files.attached.attachedTo') }} <span>{{ attachedTo.length }}</span></h3>
      <ul class="p-file-inspector__attached">
        <li v-for="item in attachedTo" :key="item.id">
          <button type="button" @click="openAttached(item)">
            <PIcon :name="item.kind === 'finding' ? 'shield' : 'file'" :size="12" />
            <span>{{ item.object_label ?? `${item.kind} ${item.object_id}` }}</span>
            <em v-if="item.revision !== null">{{ t('files.attached.revision', { number: item.revision }) }}</em>
          </button>
        </li>
      </ul>
    </section>

    <section>
      <h3>{{ t('files.inspector.revisions') }} <span>{{ revisions.length }}</span></h3>
      <ol class="p-file-inspector__revisions">
        <li v-for="item in revisions" :key="item.id" :class="{ 'is-current': item.current }">
          <div class="p-file-inspector__rev-head">
            <strong>#{{ item.number }}</strong>
            <span>{{ when(item.created_at) }}</span>
          </div>
          <div class="p-file-inspector__rev-meta">
            {{ formatBytes(item.size) }} · {{ who(item.actor, item.agent_id) }}<template v-if="item.message"> · {{ item.message }}</template>
          </div>

          <span v-if="item.current" class="p-file-inspector__current">{{ t('files.inspector.current') }}</span>
          <template v-else-if="file.state !== 'trashed'">
            <span v-if="restoring === item.number" class="p-file-inspector__ask">
              {{ t('files.inspector.restoreAsk') }}
              <button type="button" @click="restore(item.number)">{{ t('files.inspector.restore') }}</button>
              <button type="button" @click="restoring = null">{{ t('files.browser.keep') }}</button>
            </span>
            <button v-else type="button" class="p-file-inspector__restore" @click="restoring = item.number">{{ t('files.inspector.restore') }}</button>
          </template>
        </li>
      </ol>
    </section>
  </aside>
</template>

<style scoped src="./file-inspector.css"></style>
