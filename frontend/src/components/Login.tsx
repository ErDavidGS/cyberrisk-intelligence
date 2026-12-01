import {useEffect, useState} from 'react'
import {ArrowRight, Lock, Mail, ShieldCheck} from 'lucide-react'
import {useAuth} from '../contexts/AuthContext'
import {PreferencesControls, useI18n} from '../locales/Preferences'
import {api, jsonBody} from '../services/api'

export default function Login() {
  const {t} = useI18n()
  const {signIn} = useAuth()
  const [resetToken, setResetToken] = useState(() => window.location.pathname === '/reset' ? new URLSearchParams(window.location.search).get('token') : null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [recovery, setRecovery] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (resetToken) window.history.replaceState(null, '', '/reset')
  }, [resetToken])

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (resetToken) {
        await api('/api/v1/auth/reset', {method:'POST', body:jsonBody({token:resetToken, new_password:password})}, false)
        setResetToken(null)
        setPassword('')
        window.history.replaceState(null, '', '/')
        setMessage('Contraseña actualizada. Inicia sesión con tu nueva contraseña.')
      } else if (recovery) {
        await api('/api/v1/auth/recover', {method:'POST', body:jsonBody({email})}, false)
        setMessage('Si la cuenta existe y el correo de recuperación está configurado, recibirás un enlace.')
      } else {
        await signIn(email, password)
      }
    } catch (failure) {setError((failure as Error).message)} finally {setBusy(false)}
  }

  function toggleRecovery() {
    if (resetToken) {
      setResetToken(null)
      window.history.replaceState(null, '', '/')
    } else {setRecovery(!recovery)}
    setError('')
    setMessage('')
  }

  const action = resetToken ? 'Cambiar contraseña' : recovery ? 'Enviar enlace de recuperación' : 'Acceder a la plataforma'
  const heading = resetToken ? action : recovery ? 'Recuperación de acceso' : 'Centro de control de ciberseguridad'
  return <main className="login"><section className="login-card">
    <PreferencesControls/>
    <div className="logo-big"><ShieldCheck size={28}/> CYBERRISK <span>INTELLIGENCE</span></div>
    <h1>{t(heading)}</h1>
    <p className="muted">{t('Radar de explotación activa · CISA KEV · FIRST EPSS')}</p>
    <form onSubmit={submit}>
      {!resetToken && <label>{t('Correo electrónico')}<div className="field-icon"><Mail size={16}/>
        <input type="email" autoComplete="username" required value={email} onChange={event => setEmail(event.target.value)}/>
      </div></label>}
      {!recovery && <label>{t('Contraseña')}<div className="field-icon"><Lock size={16}/>
        <input type="password" autoComplete={resetToken ? 'new-password' : 'current-password'} required value={password}
          minLength={resetToken ? 12 : undefined} maxLength={128} onChange={event => setPassword(event.target.value)}/>
      </div></label>}
      {error && <div className="error" role="alert">{t(error)}</div>}
      {message && <div className="success" role="status">{t(message)}</div>}
      <button className="primary full" disabled={busy} type="submit">{t(busy ? 'Procesando...' : action)} <ArrowRight size={17}/></button>
    </form>
    <button className="link-btn" onClick={toggleRecovery}>{t(recovery || resetToken ? 'Volver al inicio de sesión' : '¿Olvidaste tu contraseña?')}</button>
    <div className="login-footer">{t('Control de acceso basado en roles y sesiones protegidas')}</div>
  </section></main>
}
