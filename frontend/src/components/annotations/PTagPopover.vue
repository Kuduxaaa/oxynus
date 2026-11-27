<script setup lang="ts">
/**
 * Tag popover for one or more annotated objects: captured requests by
 * default, or targets and findings with `kind`.
 *
 * The trigger is the default slot. Toggling a tag adds it to, or removes
 * it from, every target in one batch request; creating a tag creates it
 * in the vault and adds it at once. `open` is bound with `v-model` so the
 * `T` shortcut can open it.
 */

import { computed, ref } from 'vue'
import PTagPicker from './PTagPicker.vue'
import type { Annotation, AnnotationKind, TagColor } from '@/api/annotationTypes'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { useAnnotationsStore } from '@/stores/annotations'
import { useUiStore } from '@/stores/ui'

interface Props {
  targets: { id: number; tag_ids: number[] }[]
  kind?:   AnnotationKind
  align?:  'start' | 'center' | 'end'
  side?:   'top' | 'bottom' | 'left' | 'right'
}

const props = withDefaults(defineProps<Props>(), {
  kind:  'flow',
  align: 'start',
  side:  'bottom',
})

const emit = defineEmits<{ changed: [annotations: Annotation[]] }>()

const open = defineModel<boolean>('open', { default: false })

const annotations = useAnnotationsStore()
const ui = useUiStore()

const busy = ref<boolean>(false)

const ids = computed<number[]>(() => props.targets.map((target) => target.id))

async function run(action: () => Promise<void>): Promise<void> {
  busy.value = true

  try {
    await action()
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
  }
}

function toggle(tagId: number, add: boolean): void {
  void run(async () => emit('changed', await annotations.retag(ids.value, add ? [tagId] : [], add ? [] : [tagId], props.kind)))
}

function create(name: string, color: TagColor): void {
  void run(async () => {
    const tag = await annotations.createTag(name, color)

    emit('changed', await annotations.retag(ids.value, [tag.id], [], props.kind))
  })
}
</script>

<template>
  <Popover v-model:open="open">
    <PopoverTrigger as-child>
      <slot />
    </PopoverTrigger>

    <PopoverContent :align="align" :side="side" class="p-0">
      <PTagPicker :targets="targets" :busy="busy" @toggle="toggle" @create="create" />
    </PopoverContent>
  </Popover>
</template>
