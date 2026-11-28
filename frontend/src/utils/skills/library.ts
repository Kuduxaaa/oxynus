/**
 * One way to call either skill library: the global one (`null`) or a
 * vault's view of it. Reads go to the library the page shows; changes go
 * to the library a skill lives in (`homeOf`), since a vault's view also
 * lists the global and built-in skills.
 */

import { API_BASE } from '@/api/http'
import { skillsApi, vaultSkillsApi } from '@/api/resources'
import type {
  Skill, SkillCategory, SkillDiff, SkillLibrary, SkillPage, SkillQuery, SkillScope, SkillSuggestContext, SkillSuggestion,
  SkillSummary, SkillUsage, SkillValidation, SkillVersion, SkillVersionSummary,
} from '@/api/skillTypes'

export interface SkillLibraryApi {
  list:       (query?: SkillQuery) => Promise<SkillPage>
  categories: () => Promise<SkillCategory[]>
  get:        (id: string, scope?: SkillScope) => Promise<Skill>
  create:     (markdown: string) => Promise<Skill>
  save:       (id: string, markdown: string) => Promise<Skill>
  remove:     (id: string) => Promise<unknown>
  setEnabled: (id: string, enabled: boolean, scope?: SkillScope) => Promise<Skill>
  copy:       (id: string, scope?: SkillScope) => Promise<Skill>
  validate:   (markdown: string) => Promise<SkillValidation>
  import:     (markdown: string, replace?: boolean) => Promise<Skill>
  versions:   (id: string, scope?: SkillScope) => Promise<SkillVersionSummary[]>
  version:    (id: string, number: number, scope?: SkillScope) => Promise<SkillVersion>
  diff:       (id: string, from: number, to?: number, scope?: SkillScope) => Promise<SkillDiff>
  restore:    (id: string, number: number) => Promise<Skill>
  exportUrl:  (id: string, scope?: SkillScope) => string
  suggest:    (context: SkillSuggestContext) => Promise<{ items: SkillSuggestion[] }>
  usage:      (conversationId: number) => Promise<SkillUsage[]>
}

/**
 * The query that reads one layer of a skill (ids are slugs, safe in a path).
 */
function layer(scope?: SkillScope): string {
  return scope ? `?scope=${scope}` : ''
}

const GLOBAL: SkillLibraryApi = {
  ...skillsApi,
  setEnabled: (id, enabled, scope) => (enabled ? skillsApi.enable(id, scope) : skillsApi.disable(id, scope)),
  exportUrl:  (id, scope) => `${API_BASE}/skills/${id}/export` + layer(scope),
}

/**
 * The calls of one library.
 */
export function skillLibrary(library: SkillLibrary): SkillLibraryApi {
  if (library === null) {
    return GLOBAL
  }

  const vault = vaultSkillsApi

  return {
    list:       (query) => vault.list(library, query),
    categories: () => vault.categories(library),
    get:        (id, scope) => vault.get(library, id, scope),
    create:     (markdown) => vault.create(library, markdown),
    save:       (id, markdown) => vault.save(library, id, markdown),
    remove:     (id) => vault.remove(library, id),
    setEnabled: (id, enabled, scope) => (enabled ? vault.enable(library, id, scope) : vault.disable(library, id, scope)),
    copy:       (id, scope) => vault.copy(library, id, scope),
    validate:   (markdown) => vault.validate(library, markdown),
    import:     (markdown, replace) => vault.import(library, markdown, replace),
    versions:   (id, scope) => vault.versions(library, id, scope),
    version:    (id, number, scope) => vault.version(library, id, number, scope),
    diff:       (id, from, to, scope) => vault.diff(library, id, from, to, scope),
    restore:    (id, number) => vault.restore(library, id, number),
    suggest:    (context) => vault.suggest(library, context),
    usage:      (conversationId) => vault.usage(library, conversationId),
    exportUrl:  (id, scope) => `${API_BASE}/vaults/${library}/skills/${id}/export` + layer(scope),
  }
}

/**
 * The library a skill lives in, where its changes are saved: its vault
 * for a vault skill, the global library otherwise.
 */
export function homeOf(skill: Pick<SkillSummary, 'scope' | 'vault_id'>): SkillLibrary {
  return skill.scope === 'vault' ? skill.vault_id : null
}

/**
 * Whether the user may edit a skill's content (built-in skills are read-only).
 */
export function editable(skill: Pick<SkillSummary, 'scope' | 'read_only'>): boolean {
  return skill.scope !== 'builtin' && !skill.read_only
}
