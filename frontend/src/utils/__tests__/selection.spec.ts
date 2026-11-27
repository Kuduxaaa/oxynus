import { describe, expect, it } from 'vitest'
import { classifySelection } from '../selection'

describe('classifySelection', () => {
  it.each([
    ['https://api.example.com/v2/users?id=1', 'url', 'api.example.com'],
    ['wss://ws.chatgpt.com/p8/ws', 'url', 'ws.chatgpt.com'],
    ['"https://cdn.example.org/a.js",', 'url', 'cdn.example.org'],
    ['api.example.com', 'host', 'api.example.com'],
    ['API.Example.COM:8443', 'host', 'api.example.com'],
    ['*.example.com', 'host', '*.example.com'],
    ['10.0.0.12', 'host', '10.0.0.12'],
    ['10.0.0.12:8080', 'host', '10.0.0.12'],
  ])('recognises %s', (text, kind, host) => {
    expect(classifySelection(text)).toMatchObject({ kind, host })
  })

  it.each([
    ['hello world'],
    ['password'],
    ['example'],
    ['999.1.1.1'],
    ['ftp://files.example.com/x'],
    ['line one\nline two.com'],
    ['cert.pem'],
    ['app.min.js'],
    ['index.php'],
  ])('treats %s as plain text', (text) => {
    expect(classifySelection(text)).toMatchObject({ kind: 'text', host: null })
  })

  it('keeps the exact selected text', () => {
    expect(classifySelection('  api.example.com  ').text).toBe('  api.example.com  ')
  })
})
