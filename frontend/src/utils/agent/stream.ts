/**
 * Streaming text assembly. An agent streams a message as deltas
 * (`bridge.delta {message_id, offset, text}`), where `offset` is the
 * length of the text before the piece. Deltas are placed by offset, so a
 * repeated piece is ignored and an overlapping one adds only what is new;
 * a piece past the end means something was missed (`gap`), and the
 * stored message replaces the buffer when the stream completes.
 */

export interface StreamBuffer {
  text: string
  gap:  boolean
}

/**
 * Place one delta in a stream buffer.
 *
 * Args:
 *     buffer: The text assembled so far, or undefined for a new stream.
 *     offset: Length of the text before this piece.
 *     text: The piece.
 *
 * Returns:
 *     The new buffer (the same object when nothing changed).
 */
export function applyDelta(buffer: StreamBuffer | undefined, offset: number, text: string): StreamBuffer {
  const current = buffer ?? { text: '', gap: false }
  const length = current.text.length

  if (offset === length) {
    return { text: current.text + text, gap: current.gap }
  }

  if (offset > length) {
    return current.gap ? current : { text: current.text, gap: true }
  }

  const end = offset + text.length

  if (end <= length) {
    return current
  }

  return { text: current.text + text.slice(length - offset), gap: current.gap }
}

/**
 * The text to show for a message: the live buffer while it streams, the
 * stored content once it is complete.
 */
export function displayText(content: string, streaming: boolean, buffer: StreamBuffer | undefined): string {
  if (!streaming) {
    return content
  }

  return buffer?.text ?? content
}
