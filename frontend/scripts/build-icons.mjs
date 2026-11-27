/**
 * Render Phantom's raster brand assets from the torii geometry used by
 * `PToriiMark.vue` and `public/favicon.svg`, with no dependencies.
 *
 * Writes into `public/`:
 *   favicon.ico              16, 32 and 48 px (PNG-in-ICO)
 *   icon-192.png, icon-512.png
 *   icon-maskable-512.png    extra padding for the maskable safe zone
 *   apple-touch-icon.png     180 px
 *   og.png                   1200×630 social preview
 *
 * Run with `npm run icons` after changing the mark.
 */

import { writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { crc32, deflateSync } from 'node:zlib'

const OUT = join(dirname(fileURLToPath(import.meta.url)), '..', 'public')

const ACCENT  = [0xf0, 0x55, 0x3a]
const SHEET   = [0x0b, 0x0b, 0x0b]
const GROUND  = [0x00, 0x00, 0x00]
const HAIR    = [0x24, 0x24, 0x24]
const SAMPLES = 4

/**
 * Points of a cubic Bézier from p0 to p3, without p0.
 */
function cubic(p0, p1, p2, p3, steps = 32) {
  const points = []

  for (let i = 1; i <= steps; i += 1) {
    const t = i / steps
    const u = 1 - t

    points.push([
      u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
      u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1],
    ])
  }

  return points
}

/**
 * The torii as polygons in the 24-unit viewBox.
 */
const TORII = [
  [
    [1.2, 3.6],
    ...cubic([1.2, 3.6], [8.4, 5.1], [15.6, 5.1], [22.8, 3.6]),
    [22.2, 6.2],
    ...cubic([22.2, 6.2], [15.4, 7.5], [8.6, 7.5], [1.8, 6.2]),
  ],
  [[3.2, 9.4], [20.8, 9.4], [20.8, 11.3], [3.2, 11.3]],
  [[5.6, 6.9], [7.8, 6.9], [8.1, 22], [5.2, 22]],
  [[16.2, 6.9], [18.4, 6.9], [18.8, 22], [15.9, 22]],
]

function inPolygon(x, y, polygon) {
  let inside = false

  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i, i += 1) {
    const [xi, yi] = polygon[i]
    const [xj, yj] = polygon[j]

    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) {
      inside = !inside
    }
  }

  return inside
}

function inRoundRect(x, y, left, top, width, height, radius) {
  const cx = Math.min(Math.max(x, left + radius), left + width - radius)
  const cy = Math.min(Math.max(y, top + radius), top + height - radius)

  return x >= left && x <= left + width && y >= top && y <= top + height && (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2
}

/**
 * An RGBA canvas painted layer by layer with supersampled coverage.
 */
function canvas(width, height) {
  const data = new Float32Array(width * height * 4)

  function paint(color, alpha, covers) {
    for (let py = 0; py < height; py += 1) {
      for (let px = 0; px < width; px += 1) {
        let hits = 0

        for (let sy = 0; sy < SAMPLES; sy += 1) {
          for (let sx = 0; sx < SAMPLES; sx += 1) {
            if (covers(px + (sx + 0.5) / SAMPLES, py + (sy + 0.5) / SAMPLES)) {
              hits += 1
            }
          }
        }

        if (!hits) {
          continue
        }

        const a = (hits / (SAMPLES * SAMPLES)) * alpha
        const at = (py * width + px) * 4
        const under = data[at + 3]
        const out = a + under * (1 - a)

        for (let c = 0; c < 3; c += 1) {
          data[at + c] = out ? (color[c] * a + data[at + c] * under * (1 - a)) / out : 0
        }

        data[at + 3] = out
      }
    }
  }

  function mark(left, top, size) {
    const scale = size / 24

    paint(ACCENT, 1, (x, y) => TORII.some((polygon) => inPolygon((x - left) / scale, (y - top) / scale, polygon)))
  }

  function png() {
    const raw = Buffer.alloc((width * 4 + 1) * height)

    for (let y = 0; y < height; y += 1) {
      raw[y * (width * 4 + 1)] = 0

      for (let x = 0; x < width * 4; x += 1) {
        raw[y * (width * 4 + 1) + 1 + x] = Math.round(Math.min(1, Math.max(0, x % 4 === 3 ? data[y * width * 4 + x] : data[y * width * 4 + x] / 255)) * 255)
      }
    }

    const header = Buffer.alloc(13)

    header.writeUInt32BE(width, 0)
    header.writeUInt32BE(height, 4)
    header.set([8, 6, 0, 0, 0], 8)

    return Buffer.concat([
      Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
      chunk('IHDR', header),
      chunk('IDAT', deflateSync(raw, { level: 9 })),
      chunk('IEND', Buffer.alloc(0)),
    ])
  }

  return { paint, mark, png }
}

function chunk(type, body) {
  const head = Buffer.alloc(8)
  const tail = Buffer.alloc(4)

  head.writeUInt32BE(body.length, 0)
  head.write(type, 4, 'ascii')
  tail.writeUInt32BE(crc32(Buffer.concat([head.subarray(4), body])) >>> 0, 0)

  return Buffer.concat([head, body, tail])
}

/**
 * The app icon: the mark on a dark rounded tile. `inset` is the padding
 * around the mark as a fraction of the tile.
 */
function appIcon(size, inset = 0.15) {
  const icon = canvas(size, size)
  const pad = size * inset

  icon.paint(SHEET, 1, (x, y) => inRoundRect(x, y, 0, 0, size, size, size * 0.225))
  icon.mark(pad, pad, size - pad * 2)

  return icon.png()
}

function maskableIcon(size) {
  const icon = canvas(size, size)
  const pad = size * 0.24

  icon.paint(SHEET, 1, () => true)
  icon.mark(pad, pad, size - pad * 2)

  return icon.png()
}

function socialPreview() {
  const image = canvas(1200, 630)

  image.paint(GROUND, 1, () => true)
  image.paint(HAIR, 1, (x, y) => inRoundRect(x, y, 40, 40, 1120, 550, 28))
  image.paint(SHEET, 1, (x, y) => inRoundRect(x, y, 41, 41, 1118, 548, 27))
  image.mark(435, 150, 330)

  return image.png()
}

/**
 * An ICO file holding PNG images, which every current browser reads.
 */
function ico(images) {
  const header = Buffer.alloc(6 + images.length * 16)

  header.writeUInt16LE(0, 0)
  header.writeUInt16LE(1, 2)
  header.writeUInt16LE(images.length, 4)

  let offset = header.length

  images.forEach(({ size, data }, index) => {
    const at = 6 + index * 16

    header.writeUInt8(size >= 256 ? 0 : size, at)
    header.writeUInt8(size >= 256 ? 0 : size, at + 1)
    header.writeUInt16LE(1, at + 4)
    header.writeUInt16LE(32, at + 6)
    header.writeUInt32LE(data.length, at + 8)
    header.writeUInt32LE(offset, at + 12)

    offset += data.length
  })

  return Buffer.concat([header, ...images.map((image) => image.data)])
}

const outputs = {
  'favicon.ico':           ico([16, 32, 48].map((size) => ({ size, data: appIcon(size, 0.1) }))),
  'icon-192.png':          appIcon(192),
  'icon-512.png':          appIcon(512),
  'icon-maskable-512.png': maskableIcon(512),
  'apple-touch-icon.png':  maskableIcon(180),
  'og.png':                socialPreview(),
}

for (const [name, data] of Object.entries(outputs)) {
  writeFileSync(join(OUT, name), data)
  console.log(`${name.padEnd(24)} ${data.length.toLocaleString()} bytes`)
}
