/**
 * Compression and digests that the browser provides offline:
 * CompressionStream / DecompressionStream for gzip, zlib deflate and raw
 * deflate, and WebCrypto for the SHA family. Decompression output is
 * capped so a small bomb cannot exhaust memory.
 */

import { concat, toHex } from './bytes'

export type Compression = 'gzip' | 'deflate' | 'deflate-raw'

export type Sha = 'SHA-1' | 'SHA-256' | 'SHA-384' | 'SHA-512'

export const MAX_INFLATED = 16 * 1024 * 1024

async function pipe(input: Uint8Array, stream: TransformStream<Uint8Array, Uint8Array>, cap: number): Promise<Uint8Array> {
  const reader = new Blob([input as BlobPart]).stream().pipeThrough(stream).getReader()
  const parts: Uint8Array[] = []

  let size = 0

  for (;;) {
    const { done, value } = await reader.read()

    if (done) {
      break
    }

    size += value.length

    if (size > cap) {
      await reader.cancel()
      throw new Error(`Output larger than ${Math.round(cap / 1024 / 1024)} MiB, stopped`)
    }

    parts.push(value)
  }

  return concat(parts)
}

export async function compress(input: Uint8Array, format: Compression): Promise<Uint8Array> {
  return pipe(input, new CompressionStream(format) as unknown as TransformStream<Uint8Array, Uint8Array>, Number.MAX_SAFE_INTEGER)
}

/**
 * Decompress, with a clear message when the bytes are not in that format.
 */
export async function decompress(input: Uint8Array, format: Compression): Promise<Uint8Array> {
  try {
    return await pipe(input, new DecompressionStream(format) as unknown as TransformStream<Uint8Array, Uint8Array>, MAX_INFLATED)
  } catch (error) {
    if (error instanceof Error && error.message.startsWith('Output larger')) {
      throw error
    }

    throw new Error(`Not ${format === 'gzip' ? 'gzip' : format === 'deflate' ? 'zlib deflate' : 'raw deflate'} data`)
  }
}

export async function sha(input: Uint8Array, algorithm: Sha): Promise<string> {
  return toHex(new Uint8Array(await crypto.subtle.digest(algorithm, input as BufferSource)))
}
