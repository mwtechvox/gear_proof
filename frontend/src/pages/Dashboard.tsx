import { Link } from 'react-router'
import { useAuth } from '../features/auth/AuthContext'
import { button, card, PageHeader } from '../components/UI'

export default function Dashboard() {
  const { user } = useAuth()
  const mine = user?.organization.kind === 'MINE'
  const steps = mine ? [
    { to: '/equipment', number: '1', title: 'Техник бүртгэх', text: 'Өөрийн техникийг код, нэрээр нь бүртгэнэ.' },
    { to: '/requests', number: '2', title: 'Сэлбэг хүсэх', text: 'Ямар техникт ямар сэлбэг хэрэгтэйг бүх нийлүүлэгчид илгээнэ.' },
    { to: '/meters', number: '3', title: 'Мотоцаг бүртгэх', text: 'Санал сонгож сэлбэг холбосны дараа техникийн мотоцагийг хөтөлнө.' },
    { to: '/work', number: '4', title: 'Засвар, үзлэг', text: 'Техник тус бүрийн засвар болон үзлэгийн түүхийг бүртгэнэ.' },
  ] : [
    { to: '/parts', number: '1', title: 'Сэлбэг бүртгэх', text: 'Сэлбэгийн нэр, OEM, серийн дугаарыг оруулна.' },
    { to: '/requests', number: '2', title: 'Хүсэлтэд санал өгөх', text: 'Уурхайн нээлттэй хүсэлтэд сэлбэг, баталгааны мотоцаг, PDF заавраа илгээнэ.' },
    { to: '/supplied', number: '3', title: 'Нийлүүлсэн түүх', text: 'Техникт холбогдсон сэлбэгийн мотоцаг, засвар, үзлэгийг харна.' },
  ]
  return <><PageHeader title={mine ? 'Уурхайн хянах самбар' : 'Нийлүүлэгчийн хянах самбар'} description="Ажлаа дарааллаар нь үргэлжлүүлнэ." />
    <div className="grid gap-4 md:grid-cols-2">{steps.map(step => <section key={step.to} className={card + ' p-6'}><div className="flex items-start gap-4"><span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-orange-50 font-bold text-primary">{step.number}</span><div><h2 className="font-semibold">{step.title}</h2><p className="mt-2 text-sm text-muted">{step.text}</p><Link className={button + ' mt-4'} to={step.to}>Нээх</Link></div></div></section>)}</div>
  </>
}
