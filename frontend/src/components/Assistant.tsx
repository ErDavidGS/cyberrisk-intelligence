import {useEffect, useRef, useState} from 'react'
import {Bot, Mic, MicOff, Send, Volume2, X} from 'lucide-react'
import Markdown from 'react-markdown'
import {api, jsonBody} from '../services/api'
import {useI18n} from '../locales/Preferences'
import {Err, Panel} from './Panel'

type SpeechEvent = {results: ArrayLike<ArrayLike<{transcript: string}>>}
type Recognition = {
  lang: string; continuous: boolean; interimResults: boolean
  onresult: ((event: SpeechEvent) => void) | null
  onerror: ((event: {error: string}) => void) | null
  onend: (() => void) | null
  start: () => void; stop: () => void; abort: () => void
}
type SpeechWindow = Window & {SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition}
type Message = {role: 'user' | 'assistant'; content: string; provider?: string; mode?: string; locale: string}

const suggestions = [
  'Resume los riesgos prioritarios registrados.',
  '¿Qué activos tienen vulnerabilidades incluidas en KEV?',
  'Explica las diferencias entre EPSS y KEV.',
]

export default function Assistant() {
  const {t, language, locale} = useI18n()
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [channel, setChannel] = useState<'text' | 'voice'>('text')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [speechError, setSpeechError] = useState('')
  const [listening, setListening] = useState(false)
  const recognition = useRef<Recognition | null>(null)
  const log = useRef<HTMLDivElement>(null)
  const composer = useRef<HTMLTextAreaElement>(null)
  const launcher = useRef<HTMLButtonElement>(null)
  const speech = window as SpeechWindow
  const RecognitionClass = speech.SpeechRecognition ?? speech.webkitSpeechRecognition
  const synth = speech.speechSynthesis

  useEffect(() => () => { recognition.current?.abort(); synth?.cancel() }, [synth])
  useEffect(() => { if (log.current) log.current.scrollTop = log.current.scrollHeight }, [messages, busy, open])
  useEffect(() => { if (open) composer.current?.focus() }, [open])
  useEffect(() => { recognition.current?.abort(); synth?.cancel() }, [locale, synth])

  function close() {
    recognition.current?.abort()
    recognition.current = null
    setListening(false)
    synth?.cancel()
    setOpen(false)
    launcher.current?.focus()
  }

  function listen() {
    if (listening) {recognition.current?.stop(); return}
    if (!RecognitionClass || !window.isSecureContext) return
    const device = new RecognitionClass()
    device.lang = locale
    device.continuous = false
    device.interimResults = false
    device.onresult = event => {
      if (recognition.current !== device) return
      const transcript = Array.from(event.results, result => result[0].transcript).join(' ').trim()
      if (transcript) {setInput(transcript.slice(0, 3000)); setChannel('voice'); composer.current?.focus()}
    }
    device.onerror = event => {
      if (recognition.current !== device || event.error === 'aborted') return
      setSpeechError(['not-allowed', 'service-not-allowed'].includes(event.error) ? 'Permiso de micrófono denegado.' :
        event.error === 'no-speech' ? 'No se detectó voz.' : 'No se pudo transcribir. Comprueba tu micrófono o escribe la consulta.')
    }
    device.onend = () => {
      if (recognition.current === device) {recognition.current = null; setListening(false)}
    }
    setSpeechError('')
    recognition.current = device
    try {device.start(); setListening(true)} catch {
      recognition.current = null
      setSpeechError('No se pudo transcribir. Comprueba tu micrófono o escribe la consulta.')
    }
  }

  function speak(message: Message) {
    if (!synth || !window.SpeechSynthesisUtterance) {setSpeechError('Síntesis de voz no disponible.'); return}
    synth.cancel()
    const plain = message.content.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/[*_`#]/g, '')
    const speech = new SpeechSynthesisUtterance(plain)
    speech.lang = message.locale
    speech.onerror = event => {if (!['canceled', 'interrupted'].includes(event.error)) setSpeechError('Síntesis de voz no disponible.')}
    synth.speak(speech)
  }

  async function send(question = input, inputChannel = channel) {
    const trimmed = question.trim()
    if (busy || listening || trimmed.length < 3) return
    setBusy(true)
    setError('')
    setInput('')
    setChannel('text')
    setMessages(previous => [...previous, {role: 'user', content: trimmed, locale}])
    try {
      const result = await api('/api/v1/ai/chat', {method: 'POST', body: jsonBody({question: trimmed, channel: inputChannel, language})})
      setMessages(previous => [...previous, {role: 'assistant', content: result.answer, provider: result.provider, mode: result.mode, locale}])
    } catch (failure) {
      setInput(trimmed)
      setChannel(inputChannel)
      setError((failure as Error).message)
    } finally {setBusy(false)}
  }

  const unavailable = !RecognitionClass ? 'El navegador no admite reconocimiento de voz. Puedes escribir tu consulta.' :
    !window.isSecureContext ? 'El micrófono requiere HTTPS o acceso mediante localhost.' : ''

  return <>
    <button ref={launcher} className="chat-launcher primary" aria-expanded={open} aria-controls="cyberrisk-assistant"
      aria-label="CyberRisk Assistant" title="CyberRisk Assistant"
      onClick={() => open ? close() : setOpen(true)}><Bot size={22}/></button>
    {open && <aside id="cyberrisk-assistant" className="chat-float" aria-label="CyberRisk Assistant" onKeyDown={event => {if (event.key === 'Escape') close()}}>
      <Panel title="CyberRisk Assistant" actions={<button type="button" aria-label={t('Cerrar')} onClick={close}><X size={16}/></button>}>
        <div className="chat-log" ref={log} role="log" aria-live="polite">
          {!messages.length && <div className="suggestions">{suggestions.map(question =>
            <button key={question} disabled={busy || listening} onClick={() => send(t(question), 'text')}>{t(question)}</button>)}</div>}
          {messages.map((message, index) => <article className={'bubble ' + message.role} key={index}>
            <small>{message.role === 'user' ? t('CONSULTA') : message.mode === 'generative' ? t('Modelo generativo') + ' · ' + message.provider : t('Motor de reglas')}</small>
            {message.role === 'assistant' ? <>
              <Markdown skipHtml disallowedElements={['img']} components={{a: ({children}) => <span>{children}</span>}}>{message.content}</Markdown>
              <button type="button" className="small" title={t('Escuchar respuesta')} aria-label={t('Escuchar respuesta')} onClick={() => speak(message)}><Volume2 size={15}/></button>
            </> : <pre>{message.content}</pre>}
          </article>)}
          {busy && <p role="status">{t('Preparando respuesta…')}</p>}
        </div>
        <form className="chat-composer" onSubmit={event => {event.preventDefault(); void send()}}>
          <textarea ref={composer} rows={2} maxLength={3000} aria-label={t('Mensaje')} placeholder={t('Escribe una consulta…')}
            value={input} onChange={event => {setInput(event.target.value); if (!event.target.value) setChannel('text')}}
            onKeyDown={event => {if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {event.preventDefault(); void send()}}}/>
          <button type="submit" className="primary" aria-label={t('Enviar')} disabled={busy || listening || input.trim().length < 3}><Send size={17}/></button>
        </form>
        <div className="chat-controls">
          <button type="button" aria-pressed={listening} disabled={!!unavailable || busy} onClick={listen}>
            {listening ? <MicOff size={15}/> : <Mic size={15}/>} {t(listening ? 'Escuchando…' : 'Micrófono')}
          </button>
          <button type="button" disabled={!synth} onClick={() => synth?.cancel()}>{t('Detener audio')}</button>
          <button type="button" disabled={busy} onClick={() => {synth?.cancel(); setMessages([]); setInput(''); setError(''); setChannel('text')}}>{t('Limpiar conversación')}</button>
        </div>
        {unavailable && <p className="chat-hint">{t(unavailable)}</p>}
        <Err value={error || t(speechError)}/>
      </Panel>
    </aside>}
  </>
}
