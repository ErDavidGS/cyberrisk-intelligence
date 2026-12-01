import {act} from 'react'
import {createRoot, type Root} from 'react-dom/client'
import {afterEach, beforeEach, expect, it, vi} from 'vitest'
import Assistant from './Assistant'
import {PreferencesControls, PreferencesProvider} from '../locales/Preferences'
import {api} from '../services/api'

vi.mock('../services/api', () => ({api: vi.fn(), jsonBody: JSON.stringify}))

let root: Root
let host: HTMLDivElement
const systemTheme = new EventTarget() as MediaQueryList
let systemDark = true
Object.defineProperty(systemTheme, 'matches', {get: () => systemDark})

function render(content: React.ReactNode) {
  act(() => root.render(<PreferencesProvider>{content}</PreferencesProvider>))
}

function button(name: string) {
  const target = Array.from(host.querySelectorAll('button')).find(el => (el.getAttribute('aria-label') ?? el.textContent?.trim()) === name)
  if (!target) throw new Error('Button missing: ' + name)
  return target
}

function click(name: string) {
  act(() => button(name).click())
}

function changeLanguage(value: 'es' | 'en') {
  const select = host.querySelector('select')!
  act(() => {
    select.value = value
    select.dispatchEvent(new Event('change', {bubbles: true}))
  })
}

function type(text: string) {
  const composer = host.querySelector('textarea')!
  act(() => {
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value')!.set!.call(composer, text)
    composer.dispatchEvent(new Event('input', {bubbles: true}))
  })
}

beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true)
  vi.stubGlobal('matchMedia', () => systemTheme)
  vi.stubGlobal('isSecureContext', true)
  systemDark = true
  vi.mocked(api).mockReset()
  host = document.createElement('div')
  document.body.appendChild(host)
  root = createRoot(host)
})

afterEach(() => {
  act(() => root.unmount())
  host.remove()
  vi.unstubAllGlobals()
})

it('uses the system theme until the visitor selects and persists a preference', () => {
  render(<PreferencesControls/>)
  expect(document.documentElement.dataset.theme).toBe('dark')
  act(() => {
    systemDark = false
    systemTheme.dispatchEvent(new Event('change'))
  })
  expect(document.documentElement.dataset.theme).toBe('light')
  click('Tema · Oscuro')
  expect(document.documentElement.dataset.theme).toBe('dark')
  expect(localStorage.getItem('cyberrisk.theme')).toBe('dark')
  act(() => root.unmount())
  root = createRoot(host)
  render(<PreferencesControls/>)
  expect(document.documentElement.dataset.theme).toBe('dark')
})

it('updates language labels and restores the English selection after remount', () => {
  render(<PreferencesControls/>)
  expect(document.documentElement.lang).toBe('es')
  changeLanguage('en')
  expect(document.documentElement.lang).toBe('en')
  expect(host.querySelector('select')?.getAttribute('aria-label')).toBe('Language')
  expect(localStorage.getItem('cyberrisk.language')).toBe('en')
  act(() => root.unmount())
  root = createRoot(host)
  render(<PreferencesControls/>)
  expect(host.querySelector('select')?.value).toBe('en')
})

it('sends typed questions through the real API route with its selected language', async () => {
  vi.mocked(api).mockResolvedValue({answer: 'An example response.', mode: 'deterministic'})
  render(<><PreferencesControls/><Assistant/></>)
  changeLanguage('en')
  click('CyberRisk Assistant')
  type('List open tickets')
  await act(async () => button('Send').click())
  expect(api).toHaveBeenCalledWith('/api/v1/ai/chat', {method:'POST', body:JSON.stringify({question:'List open tickets', channel:'text', language:'en'})})
  expect(host.textContent).toContain('Rule-based engine')
  expect(host.textContent).toContain('An example response.')
})

it('keeps the voice channel after editing a transcribed question', async () => {
  class Recognition {
    onresult?: (event: {results: {transcript: string}[][]}) => void
    onend?: () => void
    start() {
      queueMicrotask(() => {
        this.onresult?.({results: [[{transcript: 'Lista las alertas'}]]})
        this.onend?.()
      })
    }
    abort() { this.onend?.() }
  }
  vi.stubGlobal('SpeechRecognition', Recognition)
  vi.mocked(api).mockResolvedValue({answer: 'Alertas abiertas.', mode:'deterministic'})
  render(<Assistant/>)
  click('CyberRisk Assistant')
  await act(async () => button('Micrófono').click())
  expect(host.querySelector('textarea')?.value).toBe('Lista las alertas')
  type('Lista las alertas abiertas')
  await act(async () => button('Enviar').click())
  expect(api).toHaveBeenCalledWith('/api/v1/ai/chat', {method:'POST', body:JSON.stringify({question:'Lista las alertas abiertas', channel:'voice', language:'es'})})
})

it('restores the unsent question when the API fails and leaves typing available without speech', async () => {
  vi.stubGlobal('SpeechRecognition', undefined)
  vi.stubGlobal('webkitSpeechRecognition', undefined)
  vi.mocked(api).mockRejectedValue(new Error('Error de conexión'))
  render(<Assistant/>)
  click('CyberRisk Assistant')
  expect(button('Micrófono').disabled).toBe(true)
  type('Explica la metodología')
  await act(async () => button('Enviar').click())
  expect(host.querySelector('textarea')?.value).toBe('Explica la metodología')
  expect(host.querySelector('[role=alert]')?.textContent).toContain('Error de conexión')
})
