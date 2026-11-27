<script setup lang="ts">
/**
 * Reviewer comments: on the open section, on the whole report, or all of
 * them. Add one (Ctrl/Cmd+Enter posts), resolve or reopen, delete (asked
 * in place). Comments an agent wrote are marked; resolved ones are
 * hidden unless shown. Comments can be added to a final report too.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import type { Report, ReportSection } from '@/api/reportTypes'
import { useReportReviewStore } from '@/stores/reportReview'
import { useUiStore } from '@/stores/ui'
import { fmtRel } from '@/utils/time'

interface Props {
  report:  Report
  section: ReportSection | null
}

const props = defineProps<Props>()

type Scope = 'section' | 'report' | 'all'

const review = useReportReviewStore()
const ui = useUiStore()

const scope = ref<Scope>(props.section ? 'section' : 'report')
const draft = ref<string>('')
const posting = ref<boolean>(false)
const showResolved = ref<boolean>(false)
const confirming = ref<number | null>(null)

const scopes = computed(() => [
  ...(props.section ? [{ value: 'section' as const, label: 'Section' }] : []),
  { value: 'report' as const, label: 'Report' },
  { value: 'all' as const, label: 'All' },
])

const titles = computed(() => new Map(props.report.sections.map((section) => [section.id, section.title])))

const inScope = computed(() => review.comments.filter((comment) => {
  if (scope.value === 'section') return comment.section_id === props.section?.id
  if (scope.value === 'report') return comment.section_id === null
  return true
}))

const shown = computed(() => inScope.value.filter((comment) => showResolved.value || !comment.resolved))
const resolvedCount = computed<number>(() => inScope.value.filter((comment) => comment.resolved).length)
const target = computed<string>(() => (scope.value === 'section' && props.section ? `“${props.section.title}”` : 'the whole report'))

watch(() => props.section?.id, (id) => {
  if (id === undefined && scope.value === 'section') {
    scope.value = 'report'
  }
})

async function post(): Promise<void> {
  const body = draft.value.trim()

  if (!body || posting.value) {
    return
  }

  posting.value = true

  try {
    await review.addComment(body, scope.value === 'section' && props.section ? props.section.id : null)
    draft.value = ''
  } catch (failure) {
    ui.fail(failure)
  } finally {
    posting.value = false
  }
}

function act(run: Promise<void>): void {
  run.catch(ui.fail)
}
</script>

<template>
  <div class="p-comments">
    <PSegmented v-model="scope" :options="scopes" label="Comments on" />

    <form class="p-comments__new" @submit.prevent="post">
      <textarea
        v-model="draft"
        rows="3"
        maxlength="10000"
        :placeholder="`Comment on ${target}…`"
        :aria-label="`Comment on ${target}`"
        @keydown.enter.ctrl.prevent="post"
        @keydown.enter.meta.prevent="post"
      />
      <div class="p-comments__row">
        <span>Ctrl+Enter</span>
        <PButton type="submit" variant="secondary" :disabled="!draft.trim() || posting">{{ posting ? 'Posting…' : 'Comment' }}</PButton>
      </div>
    </form>

    <p v-if="!shown.length" class="p-comments__empty">
      {{ resolvedCount ? 'Every comment here is resolved.' : 'No comments yet. Reviewers and agents leave notes here before the report is final.' }}
    </p>

    <ul class="p-comments__list">
      <li v-for="comment in shown" :key="comment.id" class="p-comments__item" :class="{ 'is-resolved': comment.resolved }">
        <div class="p-comments__meta">
          <strong>{{ comment.author === 'agent' ? 'Agent' : 'You' }}</strong>
          <em v-if="comment.author === 'agent'" class="p-comments__badge">AI</em>
          <span v-if="scope === 'all'" class="p-comments__where">{{ comment.section_id === null ? 'Report' : titles.get(comment.section_id) ?? 'Section' }}</span>
          <time v-if="comment.created_at" :datetime="comment.created_at" :title="new Date(comment.created_at).toLocaleString()">{{ fmtRel(new Date(comment.created_at)) }}</time>
        </div>

        <p class="p-comments__body">{{ comment.body }}</p>

        <div class="p-comments__actions">
          <template v-if="confirming === comment.id">
            <span>Delete this comment?</span>
            <button type="button" @click="confirming = null">Keep</button>
            <button type="button" class="is-danger" @click="(confirming = null, act(review.removeComment(comment.id)))">Delete</button>
          </template>
          <template v-else>
            <button type="button" @click="act(review.changeComment(comment.id, { resolved: !comment.resolved }))">{{ comment.resolved ? 'Reopen' : 'Resolve' }}</button>
            <button type="button" @click="confirming = comment.id">Delete</button>
          </template>
        </div>
      </li>
    </ul>

    <button v-if="resolvedCount" type="button" class="p-comments__toggle" @click="showResolved = !showResolved">
      {{ showResolved ? 'Hide resolved' : `Show ${resolvedCount} resolved` }}
    </button>
  </div>
</template>

<style scoped src="./comments.css"></style>
