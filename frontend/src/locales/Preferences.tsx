import {createContext, useContext, useEffect, useState} from 'react'
import type {ReactNode} from 'react'
import {Moon, Sun} from 'lucide-react'
import english from './en.json'

export type Language = 'es' | 'en'
type Theme = 'light' | 'dark'
const messages: Record<string, string> = english
export const translate = (language: Language, text: string) => language === 'en' && Object.hasOwn(messages, text) ? messages[text] : text

function saved(key: string) {
  try { return localStorage.getItem(key) } catch { return null }
}

function save(key: string, value: string) {
  try { localStorage.setItem(key, value) } catch { /* The settings still apply to this session. */ }
}

const mediaQuery = '(prefers-color-scheme: dark)'
const preferredTheme = (): Theme => window.matchMedia?.(mediaQuery).matches ? 'dark' : 'light'
const Context = createContext({language: 'es' as Language, theme: 'light' as Theme,
  setLanguage: (_: Language) => {}, setTheme: (_: Theme) => {}})

export function PreferencesProvider({children}: {children: ReactNode}) {
  const [language, setLanguage] = useState<Language>(() => saved('cyberrisk.language') === 'en' ? 'en' : 'es')
  const [choice, setChoice] = useState<Theme | null>(() => {
    const value = saved('cyberrisk.theme')
    return value === 'light' || value === 'dark' ? value : null
  })
  const [system, setSystem] = useState(preferredTheme)
  const theme = choice ?? system

  useEffect(() => {
    const media = window.matchMedia?.(mediaQuery)
    const change = () => setSystem(preferredTheme())
    media?.addEventListener('change', change)
    return () => media?.removeEventListener('change', change)
  }, [])
  useEffect(() => {document.documentElement.dataset.theme = theme}, [theme])
  useEffect(() => {document.documentElement.lang = language}, [language])

  return <Context.Provider value={{language, theme,
    setLanguage: value => {save('cyberrisk.language', value); setLanguage(value)},
    setTheme: value => {save('cyberrisk.theme', value); setChoice(value)},
  }}>{children}</Context.Provider>
}

export function useI18n() {
  const {language} = useContext(Context)
  return {language, locale: language === 'es' ? 'es-PE' : 'en-US', t: (text: string) => translate(language, text)}
}

export function PreferencesControls() {
  const {theme, language, setTheme, setLanguage} = useContext(Context)
  const {t} = useI18n()
  const next = theme === 'dark' ? 'light' : 'dark'
  const title = t('Tema') + ' · ' + t(next === 'light' ? 'Claro' : 'Oscuro')
  return <div className="preferences">
    <select aria-label={t('Idioma')} value={language} onChange={event => setLanguage(event.target.value as Language)}>
      <option value="es">ES</option><option value="en">EN</option>
    </select>
    <button type="button" className="theme-switch" title={title} aria-label={title} onClick={() => setTheme(next)}>
      {theme === 'dark' ? <Sun size={17}/> : <Moon size={17}/>}
    </button>
  </div>
}
