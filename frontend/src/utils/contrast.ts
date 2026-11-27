/**
 * WCAG 2.x contrast for design tokens: parse colours, blend translucent
 * ones onto their background, and compute the contrast ratio.
 */

export interface Rgba {
  r: number
  g: number
  b: number
  a: number
}

/**
 * Parse `#rgb`, `#rrggbb` or `rgb()` / `rgba()` into channels.
 *
 * Returns:
 *   The colour, or null for anything else (gradients, `var()`, keywords).
 */
export function parseColor(value: string): Rgba | null {
  const text = value.trim().toLowerCase()
  const hex = /^#([0-9a-f]{3}|[0-9a-f]{6})$/.exec(text)

  if (hex) {
    const digits = hex[1]!.length === 3 ? hex[1]!.split('').map((c) => c + c).join('') : hex[1]!

    return {
      r: parseInt(digits.slice(0, 2), 16),
      g: parseInt(digits.slice(2, 4), 16),
      b: parseInt(digits.slice(4, 6), 16),
      a: 1,
    }
  }

  const rgb = /^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)$/.exec(text)

  if (rgb) {
    return { r: Number(rgb[1]), g: Number(rgb[2]), b: Number(rgb[3]), a: rgb[4] === undefined ? 1 : Number(rgb[4]) }
  }

  return null
}

/**
 * A translucent colour drawn over an opaque background.
 */
export function blend(top: Rgba, bottom: Rgba): Rgba {
  return {
    r: Math.round(top.a * top.r + (1 - top.a) * bottom.r),
    g: Math.round(top.a * top.g + (1 - top.a) * bottom.g),
    b: Math.round(top.a * top.b + (1 - top.a) * bottom.b),
    a: 1,
  }
}

function channel(value: number): number {
  const c = value / 255

  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
}

/**
 * Relative luminance of an opaque colour.
 */
export function luminance(color: Rgba): number {
  return 0.2126 * channel(color.r) + 0.7152 * channel(color.g) + 0.0722 * channel(color.b)
}

/**
 * Contrast ratio between a foreground and an opaque background; a
 * translucent foreground is blended onto the background first.
 */
export function contrastRatio(foreground: Rgba, background: Rgba): number {
  const fg = foreground.a < 1 ? blend(foreground, background) : foreground
  const [light, dark] = [luminance(fg), luminance(background)].sort((x, y) => y - x) as [number, number]

  return (light + 0.05) / (dark + 0.05)
}

/**
 * Custom properties declared in a CSS text, last declaration wins.
 */
export function readTokens(css: string): Record<string, string> {
  const tokens: Record<string, string> = {}

  for (const match of css.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) {
    tokens[match[1]!] = match[2]!.trim()
  }

  return tokens
}
