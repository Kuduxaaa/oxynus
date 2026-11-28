<script setup lang="ts">
/**
 * The open file: where it sits (back to that place), its name and marks,
 * the actions it allows, the viewer its type calls for (text in place,
 * images and PDF from the sandboxed content route, a hex view for the
 * rest) and the inspector. A Markdown file that is a research note also
 * opens in Notes, where it has backlinks, tags and live preview. Every
 * action is also on the ⋯ menu; rename (or double click the name) and a
 * final delete happen in the header. Escape goes back to the list.
 */

import { computed, nextTick, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { DropdownMenu, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import type { VaultFile } from '@/api/fileTypes'
import { useFileActions } from '@/composables/useFileActions'
import { t } from '@/i18n'
import { useFilesStore } from '@/stores/files'
import { useNoteFoldersStore } from '@/stores/noteFolders'
import { contentUrl, kindIcon, viewerFor } from '@/utils/files/kinds'
import { fileMenu, type FileAction } from '@/utils/menus/file'
import { folderPath } from '@/utils/notes/folders'
import PFileHexView from './PFileHexView.vue'
import PFileInspector from './PFileInspector.vue'
import PFileTextView from './PFileTextView.vue'

interface Props {
  file: VaultFile
}

const props = defineProps<Props>()

const files = useFilesStore()
const folders = useNoteFoldersStore()
const actions = useFileActions()

const viewer = computed(() => viewerFor(props.file))
const inline = computed<string>(() => contentUrl(props.file.vault_id, props.file.id, true) + `&v=${props.file.version}`)
const items = computed(() => fileMenu(props.file).filter((item) => item.id !== 'open'))
const back = computed<string>(() => (typeof files.place === 'number'
  ? folderPath(folders.folders, files.place)
  : t(`files.place.${files.place}`)))

const editing = ref<boolean>(false)
const purging = ref<boolean>(false)
const draft = ref<string>('')
const field = ref<HTMLInputElement | null>(null)

async function startRename(): Promise<void> {
  draft.value = props.file.name
  editing.value = true
  await nextTick()
  field.value?.select()
}

async function finish(save: boolean): Promise<void> {
  if (!editing.value) {
    return
  }

  const name = draft.value.trim()

  editing.value = false

  if (save && name && name !== props.file.name) {
    await files.update(props.file.id, { name })
  }
}

async function purge(): Promise<void> {
  purging.value = false
  await files.purge([props.file.id])
}

/**
 * Escape goes back to the list, except from a field, where it belongs to the field.
 */
function leave(event: KeyboardEvent): void {
  const target = event.target as HTMLElement

  if (!['TEXTAREA', 'INPUT'].includes(target.tagName)) {
    void files.open(null)
  }
}

function run(action: FileAction): void {
  if (action === 'rename') {
    void startRename()
  } else if (action === 'purge') {
    purging.value = true
  } else {
    actions.run(action, props.file)
  }
}
</script>

<template>
  <div class="p-file-open" @keydown.esc="leave">
    <header class="p-file-open__head">
      <button type="button" class="p-file-open__back" @click="files.open(null)">
        <PIcon name="chevron-right" :size="12" class="is-back" />
        {{ back }}
      </button>

      <div class="p-file-open__title">
        <PIcon :name="kindIcon(file.kind)" :size="18" />
        <input
          v-if="editing"
          ref="field"
          v-model="draft"
          class="p-file-open__rename"
          maxlength="255"
          :aria-label="t('files.row.rename')"
          @keydown.enter.prevent="finish(true)"
          @keydown.esc.stop.prevent="finish(false)"
          @blur="finish(true)"
        />
        <h1 v-else :title="file.name" @dblclick="file.state !== 'trashed' && startRename()">{{ file.name }}</h1>
        <span v-if="file.state !== 'active'" class="p-file-open__state">{{ t(`files.state.${file.state}`) }}</span>
        <span v-if="file.quarantined" class="p-file-open__state is-warn">{{ t('files.row.quarantined') }}</span>
      </div>

      <div v-if="purging" class="p-file-open__actions" role="alert">
        <span class="p-file-open__ask">{{ t('files.row.purgeConfirm') }}</span>
        <PButton variant="accent" size="sm" @click="purge">{{ t('menus.file.purge') }}</PButton>
        <PButton variant="ghost" size="sm" @click="purging = false">{{ t('files.browser.keep') }}</PButton>
      </div>

      <div v-else class="p-file-open__actions">
        <PButton v-if="file.note_id !== null" variant="secondary" size="sm" @click="actions.run('notes', file)">
          <template #icon><PIcon name="note" :size="12" /></template>
          {{ t('menus.file.openInNotes') }}
        </PButton>
        <PButton variant="secondary" size="sm" @click="actions.download(file)">
          <template #icon><PIcon name="download" :size="12" /></template>
          {{ t('menus.file.download') }}
        </PButton>

        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <button type="button" class="p-file-open__more" :aria-label="t('files.open.more')" :title="t('files.open.more')">
              <PIcon name="more" :size="15" />
            </button>
          </DropdownMenuTrigger>
          <PObjectMenu variant="dropdown" :items="items" :label="file.name" @pick="run" />
        </DropdownMenu>
      </div>
    </header>

    <div class="p-file-open__body">
      <div class="p-file-open__view">
        <PFileTextView v-if="viewer === 'text' || viewer === 'markdown'" :file="file" />
        <div v-else-if="viewer === 'image'" class="p-file-open__image">
          <img :src="inline" :alt="file.name" />
        </div>
        <iframe v-else-if="viewer === 'pdf'" class="p-file-open__pdf" :src="inline" :title="file.name" referrerpolicy="no-referrer" />
        <PFileHexView v-else :file="file" />
      </div>

      <PFileInspector :file="file" />
    </div>
  </div>
</template>

<style scoped>
.p-file-open {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  padding: 18px 32px 24px;
}

.p-file-open__head {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  grid-template-areas: 'back back' 'title actions';
  gap: 6px 16px;
  align-items: center;
  padding-bottom: 16px;
}

.p-file-open__back {
  grid-area: back;
  justify-self: start;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 6px 2px 2px;
  border-radius: var(--r-1);
  font-size: 12px;
  color: var(--fg-faint);
}

.p-file-open__back:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-file-open__back .is-back {
  transform: rotate(180deg);
}

.p-file-open__title {
  grid-area: title;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  color: var(--fg-muted);
}

.p-file-open__title h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--fg);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-file-open__rename {
  flex: 1;
  min-width: 0;
  height: 32px;
  padding: 0 8px;
  border: 0;
  border-radius: var(--r-1);
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 600;
  color: var(--fg);
}

.p-file-open__ask {
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-file-open__state {
  flex-shrink: 0;
  padding: 2px 7px;
  border-radius: 5px;
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 11px;
  font-weight: 500;
  color: var(--fg-faint);
}

.p-file-open__state.is-warn {
  color: var(--warn);
  box-shadow: inset 0 0 0 1px var(--warn);
}

.p-file-open__actions {
  grid-area: actions;
  display: flex;
  align-items: center;
  gap: 6px;
}

.p-file-open__more {
  display: inline-grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: var(--r-1);
  color: var(--fg-muted);
}

.p-file-open__more:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-file-open__body {
  display: flex;
  flex: 1;
  min-height: 0;
  gap: 0;
}

.p-file-open__view {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
  min-height: 0;
  padding-right: 24px;
}

.p-file-open__image {
  flex: 1;
  display: grid;
  place-items: center;
  min-height: 0;
  padding: 16px;
  border-radius: var(--r-3);
  background:
    conic-gradient(var(--bg-sunken) 25%, var(--bg) 0 50%, var(--bg-sunken) 0 75%, var(--bg) 0) 0 0 / 16px 16px;
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: auto;
}

.p-file-open__image img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.p-file-open__pdf {
  flex: 1;
  width: 100%;
  border: 0;
  border-radius: var(--r-3);
  box-shadow: inset 0 0 0 1px var(--line);
  background: var(--bg-sunken);
}

@media (max-width: 1100px) {
  .p-file-open__body {
    flex-direction: column;
    overflow-y: auto;
  }

  .p-file-open__view {
    min-height: 420px;
    padding-right: 0;
  }
}
</style>
