import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { useAuth } from '../features/auth/AuthContext'
import { button, ErrorNotice, Field } from '../components/UI'

export default function SignInPage() {
  const { user, signIn } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (user) return <Navigate to="/" replace />
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError('')
    const data = new FormData(event.currentTarget)
    try { await signIn(String(data.get('username')), String(data.get('password'))); navigate(location.state?.from || '/', { replace: true }) }
    catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  return <div className="grid min-h-screen lg:grid-cols-2"><div className="hidden bg-navy p-14 text-white lg:flex lg:flex-col lg:justify-between"><div className="text-2xl font-black">Gear<span className="text-primary">Proof</span></div><div><p className="mb-4 text-sm font-semibold uppercase tracking-[0.25em] text-orange-300">Уурхай ба нийлүүлэгч</p><h1 className="max-w-lg text-5xl font-bold leading-tight">Сэлбэгийн хүсэлт.<br />Техникийн түүх.</h1><p className="mt-6 max-w-md text-base leading-7 text-slate-300">Уурхай хэрэгцээгээ илгээж, нийлүүлэгч саналаа өгнө. Холбогдсон сэлбэгийн мотоцаг, засвар, үзлэгийн түүхийг хамтдаа харна.</p></div><p className="text-sm text-slate-400">GearProof · Сэлбэгийн хамтын бүртгэл</p></div><div className="flex items-center justify-center bg-white px-6 py-12"><div className="w-full max-w-sm"><div className="mb-9 text-2xl font-black text-navy lg:hidden">Gear<span className="text-primary">Proof</span></div><h2 className="text-2xl font-bold">Системд нэвтрэх</h2><p className="mt-2 text-sm text-muted">Байгууллагын хэрэглэгчийн нэр, нууц үгээ оруулна уу.</p><form onSubmit={submit} className="mt-8 space-y-5"><ErrorNotice error={error} /><Field label="Нэвтрэх нэр" name="username" /><Field label="Нууц үг" name="password" type="password" /><button className={button + ' w-full'} disabled={busy}>{busy ? 'Нэвтэрч байна...' : 'Нэвтрэх'}</button></form></div></div></div>
}
