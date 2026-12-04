import { describe, expect, it } from 'vitest'
import { contextSize, filterModels, modelName } from '@/utils/agent/models'

const models = [
  { id: 'deepseek-v4-1-flash-free', label: 'DeepSeek V4.1 Flash Uncensored (web)', context_limit: 524288 },
  { id: 'qwen3-6-27b', label: 'qwen3-6-27b', context_limit: 256000 },
]

describe('modelName', () => {
  it('prefers the provider name and falls back to the id', () => {
    expect(modelName(models[0])).toBe('DeepSeek V4.1 Flash Uncensored (web)')
    expect(modelName(models[1])).toBe('qwen3-6-27b')
    expect(modelName(null, 'gpt-x')).toBe('gpt-x')
  })
})

describe('contextSize', () => {
  it('shortens token counts', () => {
    expect(contextSize(8192)).toBe('8K')
    expect(contextSize(524288)).toBe('524K')
    expect(contextSize(1_000_000)).toBe('1M')
    expect(contextSize(2_500_000)).toBe('2.5M')
    expect(contextSize(null)).toBeNull()
  })
})

describe('filterModels', () => {
  it('matches every word in the name or id', () => {
    expect(filterModels(models, 'flash deep')).toHaveLength(1)
    expect(filterModels(models, '27b')).toEqual([models[1]])
    expect(filterModels(models, '  ')).toHaveLength(2)
  })
})
