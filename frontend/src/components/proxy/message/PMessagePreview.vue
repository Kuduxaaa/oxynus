<script setup lang="ts">
/**
 * Preview mode of the message viewer: an image, or HTML rendered in a
 * sandboxed frame with scripts, forms and same-origin access all off.
 * A loaded image reports its natural dimensions.
 */

interface Props {
  isImage:     boolean
  imageSource: string
  html:        string
}

defineProps<Props>()

const emit = defineEmits<{ dimensions: [value: string] }>()

function onLoad(event: Event): void {
  const image = event.target as HTMLImageElement

  emit('dimensions', `${image.naturalWidth} × ${image.naturalHeight} px`)
}
</script>

<template>
  <div class="p-message__preview">
    <img v-if="isImage" :src="imageSource" alt="Response image preview" class="p-message__image" @load="onLoad" />
    <iframe
      v-else
      class="p-message__frame"
      sandbox=""
      referrerpolicy="no-referrer"
      :srcdoc="html"
      title="Sandboxed HTML preview"
    />
  </div>
</template>

<style scoped>
.p-message__preview {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  overflow: auto;
  background:
    repeating-conic-gradient(rgba(255, 255, 255, 0.03) 0 25%, transparent 0 50%) 0 0 / 16px 16px;
}

.p-message__image {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: var(--r-1);
}

.p-message__frame {
  width: 100%;
  height: 100%;
  border: 0;
  border-radius: var(--r-2);
  background: #fff;
}
</style>
