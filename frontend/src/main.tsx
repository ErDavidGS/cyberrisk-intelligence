import React from 'react'
import {createRoot} from 'react-dom/client'
import {AuthProvider} from './contexts/AuthContext'
import App from './App'
import './styles.css'
import './theme.css'
import {PreferencesProvider} from './locales/Preferences'
createRoot(document.getElementById('root')!).render(<React.StrictMode><PreferencesProvider><AuthProvider><App/></AuthProvider></PreferencesProvider></React.StrictMode>)
