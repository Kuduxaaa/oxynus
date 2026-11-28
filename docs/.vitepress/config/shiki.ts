import type { ThemeRegistration } from 'shiki'

/**
 * Kuro code theme, taken from the interface's HTTP and body syntax colours
 * (frontend/src/styles/syntax.css): quiet structure, readable values and
 * the warm keyword tone instead of a stock editor palette.
 */
const palette = {
  fg      : '#ededed',
  muted   : '#a3a3a3',
  faint   : '#858585',
  key     : '#c9b8f0',
  string  : '#a9d4b3',
  number  : '#e8b878',
  keyword : '#f0907c',
  type    : '#b4a5e6',
  ground  : '#0a0a0a',
}

export const kuroCode: ThemeRegistration = {
  name   : 'kuro',
  type   : 'dark',
  colors : {
    'editor.background' : palette.ground,
    'editor.foreground' : palette.fg,
  },
  tokenColors: [
    {
      scope    : ['comment', 'punctuation.definition.comment'],
      settings : { foreground: palette.faint, fontStyle: 'italic' },
    },
    {
      scope    : ['punctuation', 'meta.brace', 'punctuation.separator', 'punctuation.terminator'],
      settings : { foreground: palette.faint },
    },
    {
      scope    : ['string', 'string.quoted', 'string.template', 'markup.inline.raw'],
      settings : { foreground: palette.string },
    },
    {
      scope    : ['constant.numeric', 'constant.language', 'constant.character', 'constant.other', 'support.constant'],
      settings : { foreground: palette.number },
    },
    {
      scope    : ['keyword', 'storage', 'storage.type', 'storage.modifier', 'keyword.control', 'keyword.operator.new', 'entity.name.tag'],
      settings : { foreground: palette.keyword },
    },
    {
      scope    : ['keyword.operator', 'keyword.operator.assignment'],
      settings : { foreground: palette.muted },
    },
    {
      scope    : ['entity.name.function', 'support.function', 'meta.function-call', 'variable.function'],
      settings : { foreground: palette.fg, fontStyle: '' },
    },
    {
      scope    : ['entity.name.type', 'entity.name.class', 'support.type', 'support.class', 'entity.other.inherited-class'],
      settings : { foreground: palette.type },
    },
    {
      scope    : ['support.type.property-name', 'meta.object-literal.key', 'entity.name.tag.yaml', 'variable.other.property', 'entity.other.attribute-name', 'meta.mapping.key'],
      settings : { foreground: palette.key },
    },
    {
      scope    : ['variable', 'variable.parameter', 'variable.other'],
      settings : { foreground: palette.fg },
    },
    {
      scope    : ['variable.language', 'variable.other.constant'],
      settings : { foreground: palette.number },
    },
    {
      scope    : ['markup.heading', 'entity.name.section'],
      settings : { foreground: palette.fg, fontStyle: 'bold' },
    },
    {
      scope    : ['markup.inserted'],
      settings : { foreground: palette.string },
    },
    {
      scope    : ['markup.deleted'],
      settings : { foreground: palette.keyword },
    },
    {
      scope    : ['markup.italic'],
      settings : { fontStyle: 'italic' },
    },
    {
      scope    : ['markup.bold'],
      settings : { fontStyle: 'bold' },
    },
  ],
}
