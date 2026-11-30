/**
 * The research browser (`docs/guides/research-browser.md`).
 */

export interface BrowserSession {
  vault_id:   number
  pid:        number
  profile:    string
  executable: string
  started_at: string
}

export interface BrowserStatus {
  executable: string | null
  headless:   boolean
  sessions:   BrowserSession[]
  profiles:   number[]
}
