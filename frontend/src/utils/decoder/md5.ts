/**
 * MD5 (RFC 1321) on bytes, for identifying values in research: WebCrypto
 * does not offer it. Not for any security purpose.
 */

const SHIFTS = [
  7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22,
  5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20,
  4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
  6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21,
]

const CONSTANTS = Array.from({ length: 64 }, (_, index) => Math.floor(Math.abs(Math.sin(index + 1)) * 2 ** 32) >>> 0)

function rotate(value: number, count: number): number {
  return (value << count) | (value >>> (32 - count))
}

/**
 * MD5 digest of the bytes as lowercase hex.
 */
export function md5(input: Uint8Array): string {
  const length = input.length
  const padded = new Uint8Array((((length + 8) >>> 6) + 1) * 64)

  padded.set(input)
  padded[length] = 0x80

  const view = new DataView(padded.buffer)

  view.setUint32(padded.length - 8, (length * 8) >>> 0, true)
  view.setUint32(padded.length - 4, Math.floor(length / 0x20000000), true)

  let a0 = 0x67452301
  let b0 = 0xefcdab89
  let c0 = 0x98badcfe
  let d0 = 0x10325476

  for (let block = 0; block < padded.length; block += 64) {
    let a = a0
    let b = b0
    let c = c0
    let d = d0

    for (let step = 0; step < 64; step += 1) {
      let f: number
      let g: number

      if (step < 16) {
        f = (b & c) | (~b & d)
        g = step
      } else if (step < 32) {
        f = (d & b) | (~d & c)
        g = (5 * step + 1) % 16
      } else if (step < 48) {
        f = b ^ c ^ d
        g = (3 * step + 5) % 16
      } else {
        f = c ^ (b | ~d)
        g = (7 * step) % 16
      }

      const next = d

      d = c
      c = b
      b = (b + rotate((a + f + CONSTANTS[step]! + view.getUint32(block + g * 4, true)) | 0, SHIFTS[step]!)) | 0
      a = next
    }

    a0 = (a0 + a) | 0
    b0 = (b0 + b) | 0
    c0 = (c0 + c) | 0
    d0 = (d0 + d) | 0
  }

  const out = new DataView(new ArrayBuffer(16))

  out.setUint32(0, a0, true)
  out.setUint32(4, b0, true)
  out.setUint32(8, c0, true)
  out.setUint32(12, d0, true)

  return Array.from(new Uint8Array(out.buffer), (byte) => byte.toString(16).padStart(2, '0')).join('')
}
