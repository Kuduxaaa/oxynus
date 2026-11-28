/**
 * Publishing the workspace context over the interface's WebSocket
 * (`{"op": "context", ...}`, `docs/design/workspace-context.md`).
 *
 * Updates are debounced (about 300 ms). Each message carries the
 * window's next version; the first one after a (re)connect, a page
 * switch, a `context.resync` or a refused message is a `replace`, the
 * rest `patch` only the parts that changed. A `stale` answer (the server
 * holds a newer version of this window, for example after a reload)
 * moves the version past it and replaces.
 */

import type { ContextReply, WorkspaceContext } from '@/api/bridgeTypes'
import { t } from '@/i18n'
import { contextChange } from './context'

export interface PublisherOptions {
  window:      string
  version:     number
  send:        (frame: Record<string, unknown>) => boolean
  saveVersion: (version: number) => void
  delay?:      number
  schedule?:   (run: () => void, ms: number) => unknown
  cancel?:     (handle: unknown) => void
}

export type PublisherStatus = 'idle' | 'sent' | 'ok' | 'error'

export class ContextPublisher {
  status: PublisherStatus = 'idle'
  error: string | null = null

  private version: number
  private sent: WorkspaceContext | null = null
  private latest: WorkspaceContext | null = null
  private replace = true
  private handle: unknown = null
  private readonly delay: number
  private readonly schedule: (run: () => void, ms: number) => unknown
  private readonly cancel: (handle: unknown) => void

  constructor(private readonly options: PublisherOptions) {
    this.version = options.version
    this.delay = options.delay ?? 300
    this.schedule = options.schedule ?? ((run, ms) => setTimeout(run, ms))
    this.cancel = options.cancel ?? ((handle) => clearTimeout(handle as ReturnType<typeof setTimeout>))
  }

  /**
   * The window's last used version.
   */
  get currentVersion(): number {
    return this.version
  }

  /**
   * A new description of the screen; sent after the debounce.
   */
  update(context: WorkspaceContext): void {
    this.latest = context

    if (this.handle !== null) {
      this.cancel(this.handle)
    }

    this.handle = this.schedule(() => {
      this.handle = null
      this.flush()
    }, this.delay)
  }

  /**
   * The connection (re)opened: the next message replaces, now.
   */
  reconnected(): void {
    this.replace = true
    this.flush()
  }

  /**
   * Send what changed since the last message, if anything.
   */
  flush(): void {
    if (!this.latest) {
      return
    }

    const change = contextChange(this.replace ? null : this.sent, this.latest)

    if (change.kind === 'none') {
      return
    }

    const version = this.version + 1
    const body = change.kind === 'replace' ? { replace: change.context } : { patch: change.patch }
    const delivered = this.options.send({ op: 'context', window: this.options.window, version, ...body })

    if (!delivered) {
      this.replace = true

      return
    }

    this.version = version
    this.sent = this.latest
    this.replace = false
    this.status = 'sent'
    this.options.saveVersion(version)
  }

  /**
   * Handle a `context.ack`, `context.resync` or `context.error` reply.
   */
  reply(type: string, data: ContextReply): void {
    if (data.window !== this.options.window) {
      return
    }

    if (type === 'context.error') {
      this.status = 'error'
      this.error = data.message ?? t('agent.toasts.contextRefused')
      this.replace = true

      return
    }

    if (type === 'context.resync' || (type === 'context.ack' && data.status === 'stale')) {
      this.version = Math.max(this.version, data.version ?? 0)
      this.replace = true
      this.flush()

      return
    }

    this.status = 'ok'
    this.error = null
  }
}
