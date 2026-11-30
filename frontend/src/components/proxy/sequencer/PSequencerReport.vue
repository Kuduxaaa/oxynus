<script setup lang="ts">
/**
 * One Sequencer report: the verdict and its reason first, the estimated
 * effective bits against what the sample could show, the sample's shape,
 * effective bits by character position as a bar per position, the FIPS
 * 140-2 bit tests (or why they did not run), and the limits of what
 * statistics can show.
 */

import { computed } from 'vue'
import type { SequencerReport } from '@/api/types'

interface Props {
  report: SequencerReport
}

const props = defineProps<Props>()

const VERDICTS: Record<SequencerReport['verdict'], string> = {
  insufficient: 'Not enough tokens',
  weak:         'Weak',
  reasonable:   'Reasonable',
  strong:       'Strong',
}

const ceiling = computed<number>(() => Math.max(1, ...props.report.positions.map((item) => item.bits)))
</script>

<template>
  <section class="p-seq-report" :class="`is-${report.verdict}`" aria-label="Sequencer report">
    <div class="p-seq-report__verdict" role="status">
      <strong>{{ VERDICTS[report.verdict] }}</strong>
      <p>{{ report.summary }}</p>
    </div>

    <dl class="p-seq-report__facts">
      <div><dt>Effective bits</dt><dd>{{ report.estimated_bits.toLocaleString() }}</dd></div>
      <div><dt>Sample could show</dt><dd>{{ report.bit_limit.toLocaleString() }}</dd></div>
      <div><dt>Tokens</dt><dd>{{ report.samples.toLocaleString() }}</dd></div>
      <div><dt>Duplicates</dt><dd>{{ report.duplicates.toLocaleString() }}</dd></div>
      <div><dt>Length</dt><dd>{{ report.min_length === report.max_length ? report.min_length : `${report.min_length}–${report.max_length}` }}</dd></div>
      <div><dt>Alphabet</dt><dd>{{ report.alphabet }}</dd></div>
      <div v-if="report.flows_read !== null"><dt>Flows read</dt><dd>{{ report.flows_read.toLocaleString() }}</dd></div>
    </dl>

    <div v-if="report.positions.length" class="p-seq-report__positions">
      <h3>Effective bits by position</h3>
      <div class="p-seq-report__bars" role="img" :aria-label="`Effective bits for ${report.positions.length} positions`">
        <span
          v-for="item in report.positions"
          :key="item.position"
          :style="{ height: `${Math.max(2, (item.bits / ceiling) * 100)}%` }"
          :title="`Position ${item.position + 1}: ${item.bits} bits, ${item.distinct} characters seen`"
        />
      </div>
    </div>

    <div class="p-seq-report__fips">
      <h3>FIPS 140-2 bit tests</h3>
      <p v-if="report.fips_note" class="p-seq-report__note">{{ report.fips_note }}</p>
      <table v-else>
        <tbody>
          <tr v-for="test in report.fips" :key="test.name">
            <th scope="row">{{ test.name }}</th>
            <td :class="test.passed ? 'is-pass' : 'is-fail'">{{ test.passed ? 'pass' : 'fail' }}</td>
            <td class="p-seq-report__value">{{ test.value }}</td>
            <td class="p-seq-report__bounds">{{ test.bounds }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="p-seq-report__limits">
      <h3>What this cannot show</h3>
      <ul>
        <li v-for="line in report.limitations" :key="line">{{ line }}</li>
      </ul>
    </div>
  </section>
</template>

<style scoped src="./sequencer-report.css"></style>
