import React, {createContext,useContext,useEffect,useState} from 'react'
import {api,login,logout,restore} from '../services/api'
import type {User} from '../types/domain'
interface AuthValue {user:User|null;loading:boolean;signIn:(email:string,password:string)=>Promise<void>;signOut:()=>Promise<void>;can:(code:string)=>boolean}
const Context=createContext<AuthValue|null>(null)
export function AuthProvider({children}:{children:React.ReactNode}){
 const [user,setUser]=useState<User|null>(null),[loading,setLoading]=useState(true)
 useEffect(()=>{restore().then(async u=>setUser(u?await api('/api/v1/auth/me'):null)).catch(()=>setUser(null)).finally(()=>setLoading(false))},[])
 const signIn=async(email:string,password:string)=>{await login(email,password);setUser(await api('/api/v1/auth/me'))}
 const signOut=async()=>{await logout();setUser(null)}
 const can=(code:string)=>!!user&&(user.role==='superadmin'||(user.permissions||[]).some(permission => permission === code || permission === '*'))
 return <Context.Provider value={{user,loading,signIn,signOut,can}}>{children}</Context.Provider>
}
export function useAuth(){const value=useContext(Context);if(!value)throw new Error('AuthProvider missing');return value}
