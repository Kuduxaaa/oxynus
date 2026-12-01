<script setup lang="ts">
/**
 * How a vault shows in the vault column: a preview tile, a colour from
 * a small set (or none), and a photo uploaded from this computer, which
 * is cropped square and scaled down before it is sent. For an existing
 * vault, "Use the program's picture" takes the picture of the program
 * linked to it. Used by the New vault form and by Change appearance.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import { SWATCHES, initials, squarePicture } from '@/utils/vaultAvatar'

const props = defineProps<{
  name:     string
  color:    string | null
  picture:  string | null
  program?: boolean
}>()

const emit = defineEmits<{
  'update:color':   [color: string | null]
  'update:picture': [picture: string | null]
  program:          []
}>()

const input = ref<HTMLInputElement | null>(null)
const failed = ref<string | null>(null)

const letters = computed<string>(() => initials(props.name || '?'))

async function pick(event: Event): Promise<void> {
  const file = (event.target as HTMLInputElement).files?.[0]

  failed.value = null

  if (!file) {
    return
  }

  try {
    emit('update:picture', await squarePicture(file))
  } catch {
    failed.value = 'This file could not be read as an image.'
  } finally {
    (event.target as HTMLInputElement).value = ''
  }
}
</script>

<template>
  <div class="p-vault-look">
    <span class="p-vault-look__tile" :style="{ background: picture ? undefined : (color ?? undefined) }" :class="{ 'has-color': color && !picture }" aria-hidden="true">
      <img v-if="picture" :src="picture" alt="">
      <template v-else>{{ letters }}</template>
    </span>

    <div class="p-vault-look__controls">
      <div class="p-vault-look__swatches" role="radiogroup" aria-label="Colour">
        <button type="button" role="radio" class="p-vault-look__swatch is-none" :aria-checked="color === null" aria-label="No colour" @click="emit('update:color', null)" />
        <button
          v-for="swatch in SWATCHES"
          :key="swatch"
          type="button"
          role="radio"
          class="p-vault-look__swatch"
          :style="{ background: swatch }"
          :aria-checked="color === swatch"
          :aria-label="`Colour ${swatch}`"
          @click="emit('update:color', swatch)"
        />
      </div>

      <div class="p-vault-look__actions">
        <PButton size="sm" @click="input?.click()">{{ picture ? 'Replace photo' : 'Upload photo' }}</PButton>
        <PButton v-if="program" size="sm" variant="ghost" @click="emit('program')">Use the program's picture</PButton>
        <PButton v-if="picture" size="sm" variant="ghost" @click="emit('update:picture', null)">Remove photo</PButton>
        <input ref="input" type="file" accept="image/png,image/jpeg,image/webp,image/gif" class="sr-only" tabindex="-1" aria-hidden="true" @change="pick">
      </div>

      <p v-if="failed" class="p-vault-look__error" role="alert">{{ failed }}</p>
    </div>
  </div>
</template>

<style scoped>
.p-vault-look {
  display: flex;
  align-items: center;
  gap: 16px;
}

.p-vault-look__tile {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 56px;
  height: 56px;
  overflow: hidden;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 600;
  color: var(--fg-muted);
}

.p-vault-look__tile.has-color {
  box-shadow: none;
  color: #fff;
}

.p-vault-look__tile img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.p-vault-look__controls {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}

.p-vault-look__swatches {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.p-vault-look__swatch {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  box-shadow: inset 0 0 0 1px rgb(0 0 0 / 15%);
}

.p-vault-look__swatch.is-none {
  background:
    linear-gradient(135deg, transparent 45%, var(--fg-faint) 45%, var(--fg-faint) 55%, transparent 55%),
    var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-vault-look__swatch[aria-checked='true'] {
  box-shadow: 0 0 0 2px var(--bg), 0 0 0 4px var(--fg);
}

.p-vault-look__swatch:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 3px;
}

.p-vault-look__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.p-vault-look__error {
  margin: 0;
  font-size: 12px;
  color: var(--err);
}
</style>
