import { useEffect, useState, type ReactNode } from 'react'
import { Link, NavLink } from 'react-router'
import { Bell, LayoutDashboard, Menu, Truck, Package, ClipboardList, Gauge, Wrench, History, LogOut, X, TriangleAlert } from 'lucide-react'
import { useAuth } from '../features/auth/AuthContext'
import { get, post } from '../lib/api'

type OfferNotification = { id: number; url: string; message: string; created_at: string; read: boolean }

export default function AppShell({ children }: { children: ReactNode }) {
  const { user, signOut } = useAuth()
  const [open, setOpen] = useState(false)
  const [notifications, setNotifications] = useState<OfferNotification[]>([])
  const [showNotifications, setShowNotifications] = useState(false)
  const [notificationError, setNotificationError] = useState('')
  const mine = user?.organization.kind === 'MINE'
  useEffect(() => {
    const load = () => get<OfferNotification[]>('/api/offer-notifications/').then(items => { setNotifications(items); setNotificationError('') }).catch(() => setNotificationError('Мэдэгдэл ачаалж чадсангүй.'))
    load()
    const timer = window.setInterval(load, 30000)
    return () => window.clearInterval(timer)
  }, [user?.id])
  function openNotification(item: OfferNotification) {
    setShowNotifications(false)
    if (!item.read) post('/api/offer-notifications/' + item.id + '/read/', {}).then(() =>
      setNotifications(current => current.map(row => row.id === item.id ? { ...row, read: true } : row))).catch(() => setNotificationError('Мэдэгдлийг уншсан гэж тэмдэглэж чадсангүй.'))
  }
  const links = [
    { to: '/', label: 'Хянах самбар', icon: LayoutDashboard },
    ...(mine ? [
      { to: '/equipment', label: 'Миний техник', icon: Truck },
      { to: '/requests', label: 'Сэлбэгийн хүсэлт', icon: ClipboardList },
      { to: '/claims', label: 'Эвдрэл', icon: TriangleAlert },
      { to: '/meters', label: 'Мотоцаг', icon: Gauge },
      { to: '/work', label: 'Засвар, үзлэг', icon: Wrench },
    ] : [
      { to: '/parts', label: 'Миний сэлбэг', icon: Package },
      { to: '/requests', label: 'Уурхайн хүсэлтүүд', icon: ClipboardList },
      { to: '/claims', label: 'Эвдрэл', icon: TriangleAlert },
      { to: '/supplied', label: 'Нийлүүлсэн түүх', icon: History },
    ]),
  ]
  return <div className="min-h-screen">
    <header className="sticky top-0 z-30 flex h-[68px] items-center justify-between border-b border-border bg-white px-4 md:px-8">
      <div className="flex items-center gap-8"><Link to="/" className="text-xl font-black tracking-tight text-navy">Gear<span className="text-primary">Proof</span></Link>
        <nav className="hidden h-[68px] items-center gap-1 lg:flex">{links.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => 'relative flex h-full items-center gap-2 px-3 text-sm font-medium ' + (isActive ? 'text-navy after:absolute after:inset-x-0 after:bottom-0 after:h-[3px] after:bg-primary' : 'text-muted hover:text-navy')}><Icon size={16} />{label}</NavLink>)}</nav>
      </div>
      <div className="flex items-center gap-4"><div className="relative"><button type="button" onClick={() => setShowNotifications(!showNotifications)} aria-label="Мэдэгдэл" aria-expanded={showNotifications} className="relative rounded-lg p-2 hover:bg-surface"><Bell size={19} />{notifications.some(item => !item.read) && <span className="absolute -right-1 -top-1 rounded-full bg-primary px-1.5 text-[10px] font-bold text-white">{notifications.filter(item => !item.read).length}</span>}</button>{showNotifications && <div className="absolute right-0 top-11 z-50 w-[min(22rem,calc(100vw-2rem))] rounded-xl border border-border bg-white p-3 shadow-xl"><h2 className="border-b border-border px-2 pb-3 font-semibold">Мэдэгдэл</h2>{notificationError && <p role="alert" className="px-2 py-2 text-sm text-red-700">{notificationError}</p>}<div className="max-h-80 overflow-y-auto">{notifications.length ? notifications.map(item => <Link key={item.id} to={item.url} onClick={() => openNotification(item)} className={'block border-b border-border px-2 py-3 text-sm hover:bg-surface ' + (!item.read ? 'font-semibold' : 'text-muted')}><p>{item.message}</p><time className="mt-1 block text-xs text-muted">{new Date(item.created_at).toLocaleString('mn-MN')}</time></Link>) : <p className="px-2 py-5 text-sm text-muted">Мэдэгдэл алга.</p>}</div></div>}</div><div className="hidden text-right sm:block"><p className="text-sm font-semibold">{user?.username}</p><p className="text-xs text-muted">{user?.organization.name}</p></div><span className="hidden rounded-full bg-orange-50 px-3 py-1 text-xs font-semibold text-primary sm:inline">{mine ? 'Уурхай' : 'Нийлүүлэгч'}</span><button onClick={signOut} title="Гарах" className="hidden rounded-lg p-2 hover:bg-surface sm:block"><LogOut size={18} /></button></div>
      <button className="lg:hidden" onClick={() => setOpen(!open)} aria-label="Цэс">{open ? <X /> : <Menu />}</button>
    </header>
    {open && <nav className="border-b border-border bg-white p-4 lg:hidden">{links.map(({ to, label, icon: Icon }) => <Link key={to} to={to} onClick={() => setOpen(false)} className="flex items-center gap-2 rounded-lg px-3 py-3 text-sm hover:bg-surface"><Icon size={17} />{label}</Link>)}<button onClick={signOut} className="flex items-center gap-2 px-3 py-3 text-sm"><LogOut size={17} />Гарах</button></nav>}
    <main className="mx-auto max-w-[1280px] px-4 py-7 md:px-8">{children}</main>
  </div>
}
