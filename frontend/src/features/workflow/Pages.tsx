import { useEffect, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { useAuth } from '../auth/AuthContext'
import { get, localDate, post } from '../../lib/api'
import { button, card, ErrorNotice, Field, input, PageHeader, secondaryButton } from '../../components/UI'
import { EmptyState } from '../../components/ui/EmptyState'
import { FileUpload } from '../../components/ui/FileUpload'
import { SearchInput } from '../../components/ui/SearchInput'
import { Toast } from '../../components/ui/Toast'
import { Wizard } from '../../components/ui/Wizard'
import type { Equipment, Passport } from '../../types'
import { ProofPanel } from './ClaimsPage'

type SupplierPart = { id: number; name: string; manufacturer: string; oem_number: string; serial: string; mine: string | null; equipment: string | null }
type Offer = { id: number; supplier: string; passport_id: number; part_name: string; manufacturer: string; oem_number: string; serial: string; warranty_hours: number; instructions_name: string; selected: boolean }
type PartRequest = { id: number; equipment_id: number; equipment_code: string; equipment_name: string; mine: string; name: string; description: string; status: 'OPEN' | 'CONNECTED'; created_at: string; offers: Offer[] }
type MeterRow = { id: number; recorded_on: string; meter_hours: number }
type MeterEquipment = Equipment & { readings: MeterRow[] }
type WorkRow = { id: number; kind: 'REPAIR' | 'INSPECTION'; performed_on: string; meter_hours: number; description: string }
type Supplied = { passport_id: number; label_evidence_id: number | null; serial: string; part_name: string; mine: string; equipment_code: string; equipment_name: string; installed_on: string; removed_on: string | null; start_meter: number; current_meter: number; hours_used: number; warranty_hours: number | null; offer_id: number | null; readings: { recorded_on: string; meter_hours: number }[]; work: WorkRow[] }

export function EquipmentPage() {
  const [equipment, setEquipment] = useState<Equipment[]>([])
  const [parts, setParts] = useState<Passport[]>([])
  const [error, setError] = useState('')
  function refresh() { Promise.all([get<Equipment[]>('/api/equipment/'), get<Passport[]>('/api/passports/')]).then(([machines, units]) => { setEquipment(machines); setParts(units) }).catch(e => setError(e.message)) }
  useEffect(refresh, [])
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError('')
    const form = event.currentTarget; const data = new FormData(form)
    try { await post('/api/equipment/', { code: data.get('code'), name: data.get('name') }); form.reset(); refresh() }
    catch (e) { setError((e as Error).message) }
  }
  return <><PageHeader title="Миний техник" description="Эхлээд техникээ бүртгэнэ. Дараа нь тухайн техникт хэрэгтэй сэлбэгийн хүсэлт илгээнэ." /><ErrorNotice error={error} />
    <form onSubmit={create} className={card + ' mb-6 grid gap-4 p-5 sm:grid-cols-[1fr_1fr_auto] sm:items-end'}><Field label="Техникийн код" name="code" /><Field label="Техникийн нэр" name="name" /><button className={button}>Техник бүртгэх</button></form>
    <div className="grid gap-4 md:grid-cols-2">{equipment.map(machine => {
      const installed = parts.filter(part => part.status === 'INSTALLED' && part.equipment_code === machine.code)
      return <section key={machine.id} className={card + ' p-5'}><h2 className="text-lg font-semibold">{machine.code} · {machine.name}</h2><p className="mt-1 text-sm text-muted">Сүүлийн мотоцаг: {machine.meter_hours?.toLocaleString() ?? 'Бүртгээгүй'}</p><h3 className="mt-4 border-t border-border pt-4 text-sm font-semibold">Холбогдсон сэлбэг</h3>{installed.length ? installed.map(part => <p key={part.id} className="mt-2 text-sm">{part.part_name} · {part.serial} · {part.supplier}</p>) : <p className="mt-2 text-sm text-muted">Одоогоор байхгүй.</p>}<Link className={button + ' mt-5'} to={'/requests?equipment=' + machine.id}>Энэ техникт сэлбэг хүсэх</Link></section>
    })}{equipment.length === 0 && <p className={card + ' p-6 text-sm text-muted'}>Техник бүртгэсний дараа энд харагдана.</p>}</div>
  </>
}

export function SupplierPartsPage() {
  const [parts, setParts] = useState<SupplierPart[]>([])
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')
  function refresh() { get<SupplierPart[]>('/api/supplier-parts/').then(setParts).catch(e => setError(e.message)) }
  useEffect(refresh, [])
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError('')
    const form = event.currentTarget; const data = Object.fromEntries(new FormData(form))
    try { await post('/api/supplier-parts/', data); form.reset(); refresh(); setToast('Сэлбэг бүртгэгдлээ.') }
    catch (e) { setError((e as Error).message) }
  }
  return <><PageHeader title="Миний сэлбэг" description="Санал болгох сэлбэгээ серийн дугаартай нь бүртгэнэ." /><ErrorNotice error={error} />
    <form onSubmit={create} className={card + ' mb-6 grid gap-4 p-5 sm:grid-cols-2'}><Field label="Сэлбэгийн нэр" name="name" /><Field label="Үйлдвэрлэгч" name="manufacturer" /><Field label="OEM дугаар" name="oem_number" /><Field label="Серийн дугаар" name="serial" /><button className={button}>Сэлбэг бүртгэх</button></form>
    <div className={card + ' overflow-x-auto'}><table className="w-full text-left text-sm"><thead className="bg-surface text-muted"><tr><th className="p-4">Сэлбэг</th><th className="p-4">OEM</th><th className="p-4">Серийн дугаар</th><th className="p-4">Төлөв</th></tr></thead><tbody>{parts.map(part => <tr key={part.id} className="border-t border-border"><td className="p-4">{part.name}</td><td className="p-4">{part.oem_number || '—'}</td><td className="p-4">{part.serial}</td><td className="p-4">{part.equipment ? part.mine + ' · ' + part.equipment : part.mine ? part.mine + ' нөөцөд' : 'Чөлөөтэй'}</td></tr>)}</tbody></table>{parts.length === 0 && <p className="p-6 text-sm text-muted">Сэлбэг бүртгээгүй байна.</p>}</div>{toast && <Toast message={toast} onClose={() => setToast('')} />}
  </>
}

function OfferWizard({ request, parts, reservedIds, onClose, onCreated, onOffered }: {
  request: PartRequest; parts: SupplierPart[]; reservedIds: number[]; onClose: () => void;
  onCreated: (part: SupplierPart) => void; onOffered: () => void;
}) {
  const [step, setStep] = useState(0)
  const [creating, setCreating] = useState(false)
  const [search, setSearch] = useState('')
  const [partId, setPartId] = useState<number | null>(null)
  const [warrantyHours, setWarrantyHours] = useState('')
  const [instructions, setInstructions] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const available = parts.filter(part => !part.mine && !part.equipment && !reservedIds.includes(part.id))
  const visible = available.filter(part => (part.name + ' ' + part.oem_number + ' ' + part.serial).toLowerCase().includes(search.toLowerCase()))
  const chosen = parts.find(part => part.id === partId)

  async function createPart(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(''); setBusy(true)
    const form = event.currentTarget
    try {
      const part = await post<SupplierPart>('/api/supplier-parts/', Object.fromEntries(new FormData(form)))
      onCreated(part); setPartId(part.id); setCreating(false); setStep(1)
    } catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }
  function next() {
    setError('')
    if (step === 0 && !partId) { setError('Сэлбэг сонгох эсвэл шинээр бүртгэнэ үү.'); return }
    if (step === 1 && (!Number.isInteger(Number(warrantyHours)) || Number(warrantyHours) < 1 || !instructions || !instructions.name.toLowerCase().endsWith('.pdf'))) { setError('Баталгааны мотоцаг болон PDF зааврыг оруулна уу.'); return }
    setStep(step + 1)
  }
  async function submit() {
    if (!partId || !instructions) return
    setBusy(true); setError('')
    const data = new FormData()
    data.append('passport_id', String(partId))
    data.append('warranty_hours', warrantyHours)
    data.append('instructions', instructions)
    try { await post('/api/part-requests/' + request.id + '/offers/', data); onOffered() }
    catch (e) { setError((e as Error).message) }
    finally { setBusy(false) }
  }

  return <Wizard title={request.name + ' · ' + request.equipment_code} steps={['Сэлбэг сонгох', 'Баталгаа ба PDF', 'Хянаж илгээх']} step={step} busy={busy} error={error} onClose={onClose} onBack={() => { setError(''); setStep(step - 1) }} onNext={next} onSubmit={submit}>
    {step === 0 && <div className="space-y-4">
      <div className="flex gap-2"><button type="button" className={!creating ? button : secondaryButton} onClick={() => { setCreating(false); setError('') }}>Бүртгэлтэй сэлбэг</button><button type="button" className={creating ? button : secondaryButton} onClick={() => { setCreating(true); setPartId(null); setError('') }}>+ Шинэ сэлбэг бүртгэх</button></div>
      {creating ? <form onSubmit={createPart} className="grid gap-4 rounded-lg border border-border p-4 sm:grid-cols-2"><Field label="Сэлбэгийн нэр" name="name" /><Field label="Үйлдвэрлэгч" name="manufacturer" /><Field label="OEM дугаар" name="oem_number" /><Field label="Серийн дугаар" name="serial" /><button className={button + ' sm:col-span-2'} disabled={busy}>Сэлбэг үүсгээд сонгох</button></form>
        : <><SearchInput value={search} onChange={event => setSearch(event.target.value)} onClear={() => setSearch('')} placeholder="Нэр, OEM, серийн дугаараар хайх" />
          <div className="max-h-64 space-y-2 overflow-y-auto">{visible.map(part => <button key={part.id} type="button" onClick={() => { setPartId(part.id); setError('') }} className={'w-full rounded-lg border p-3 text-left text-sm ' + (partId === part.id ? 'border-primary bg-orange-50' : 'border-border hover:bg-surface')}><span className="font-semibold">{part.name}</span><span className="ml-2 text-muted">OEM {part.oem_number} · {part.serial}</span></button>)}{visible.length === 0 && <EmptyState title="Сэлбэг олдсонгүй" description="Эндээс шинэ сэлбэг бүртгээд саналаа үргэлжлүүлж болно." />}</div>
        </>}
    </div>}
    {step === 1 && <div className="space-y-5"><p className="text-sm text-muted">Сонгосон сэлбэг: <b className="text-navy">{chosen?.name} · {chosen?.serial}</b></p><label className="block text-sm font-medium">Баталгааны мотоцаг<input className={input} type="number" min={1} required value={warrantyHours} onChange={event => setWarrantyHours(event.target.value)} /></label><div><p className="mb-2 text-sm font-medium">Зааварчилгаа (PDF)</p><FileUpload accept="application/pdf,.pdf" file={instructions} onChange={setInstructions} /></div></div>}
    {step === 2 && <div className="space-y-3 rounded-lg bg-surface p-4 text-sm"><p><b>Уурхай:</b> {request.mine}</p><p><b>Техник:</b> {request.equipment_code} · {request.equipment_name}</p><p><b>Хэрэгтэй сэлбэг:</b> {request.name}</p><p><b>Санал болгох сэлбэг:</b> {chosen?.name} · OEM {chosen?.oem_number} · {chosen?.serial}</p><p><b>Баталгаа:</b> {Number(warrantyHours).toLocaleString()} мотоцаг</p><p><b>PDF заавар:</b> {instructions?.name}</p></div>}
  </Wizard>
}

export function RequestsPage() {
  const { user } = useAuth()
  const mine = user?.organization.kind === 'MINE'
  const [params] = useSearchParams()
  const requestId = Number(params.get('request'))
  const [equipment, setEquipment] = useState<Equipment[]>([])
  const [parts, setParts] = useState<SupplierPart[]>([])
  const [requests, setRequests] = useState<PartRequest[]>([])
  const [wizardRequest, setWizardRequest] = useState<PartRequest | null>(null)
  const [selectedOffer, setSelectedOffer] = useState<number | null>(null)
  const [toast, setToast] = useState('')
  const [error, setError] = useState('')
  function refresh() { get<PartRequest[]>('/api/part-requests/').then(setRequests).catch(e => setError(e.message)) }
  useEffect(() => {
    refresh()
    if (mine) get<Equipment[]>('/api/equipment/').then(setEquipment).catch(e => setError(e.message))
    else get<SupplierPart[]>('/api/supplier-parts/').then(setParts).catch(e => setError(e.message))
  }, [mine])
  useEffect(() => {
    if (requestId && requests.some(item => item.id === requestId)) document.getElementById('request-' + requestId)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [requestId, requests])
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError('')
    const form = event.currentTarget
    try { await post('/api/part-requests/', Object.fromEntries(new FormData(form))); form.reset(); refresh(); setToast('Сэлбэгийн хүсэлтийг бүх нийлүүлэгчид илгээлээ.') }
    catch (e) { setError((e as Error).message) }
  }
  async function select(event: FormEvent<HTMLFormElement>, id: number) {
    event.preventDefault(); setError('')
    try { await post('/api/supplier-offers/' + id + '/select/', new FormData(event.currentTarget)); setSelectedOffer(null); refresh(); setToast('Саналыг сонгож техникт сэлбэг холболоо.') }
    catch (e) { setError((e as Error).message) }
  }
  const reservedIds = requests.filter(item => item.status === 'OPEN').flatMap(item => item.offers.map(reply => reply.passport_id))
  return <>
    <PageHeader title={mine ? 'Сэлбэгийн хүсэлт' : 'Уурхайн хүсэлтүүд'} description={mine ? 'Техникт хэрэгтэй сэлбэгээ бичнэ. Бүх нийлүүлэгч саналаа ирүүлнэ.' : 'Нээлттэй хүсэлтэд бүртгэлтэй эсвэл шинээр үүсгэсэн сэлбэгээр санал өгнө.'} />
    <ErrorNotice error={error} />
    {mine && <form onSubmit={create} className={card + ' mb-6 space-y-4 p-5'}><h2 className="font-semibold">Шинэ хүсэлт</h2><Field key={equipment.length} label="Хэрэгтэй техник" name="equipment_id" defaultValue={params.get('equipment') || ''}><option value="">Сонгох</option>{equipment.map(machine => <option key={machine.id} value={machine.id}>{machine.code} · {machine.name}</option>)}</Field><Field label="Хэрэгтэй сэлбэг" name="name" /><label className="block text-sm font-medium">Нэмэлт тайлбар<textarea className={input} name="description" rows={3} /></label><button className={button} disabled={equipment.length === 0}>Бүх нийлүүлэгчид илгээх</button>{equipment.length === 0 && <p className="text-sm text-muted">Эхлээд <Link className="text-primary" to="/equipment">техникээ бүртгэнэ</Link>.</p>}</form>}
    <div className="space-y-5">{requests.map(item => <section key={item.id} id={'request-' + item.id} className={card + ' scroll-mt-24 p-5'}>
      <div className="flex flex-wrap justify-between gap-3"><div><h2 className="text-lg font-semibold">{item.name}</h2><p className="mt-1 text-sm text-muted">{item.mine} · {item.equipment_code} · {item.equipment_name}</p></div><span className="text-sm font-medium">{item.status === 'OPEN' ? 'Нээлттэй' : 'Техникт холбосон'}</span></div>
      {item.description && <p className="mt-3 text-sm">{item.description}</p>}
      {mine ? <div className="mt-4 space-y-3 border-t border-border pt-4"><h3 className="font-semibold">Нийлүүлэгчийн саналууд ({item.offers.length})</h3>{item.offers.length === 0 && <EmptyState title="Одоогоор санал ирээгүй" description="Нийлүүлэгч саналаа илгээхэд энд харагдана." />}{item.offers.map(reply => <div key={reply.id} className="rounded-lg border border-border p-4 text-sm"><div className="flex flex-wrap justify-between gap-2"><p className="font-semibold">{reply.supplier} · {reply.part_name}</p>{reply.selected && <span className="font-semibold text-emerald-700">Сонгосон</span>}</div><p className="mt-2">OEM: {reply.oem_number || '—'} · Серийн дугаар: {reply.serial}</p><p>Баталгаа: {reply.warranty_hours.toLocaleString()} мотоцаг</p><a className="mt-2 inline-block text-primary" href={'/api/supplier-offers/' + reply.id + '/instructions/'} target="_blank" rel="noreferrer">PDF заавар: {reply.instructions_name}</a>{item.status === 'OPEN' && <div className="mt-3"><button className={secondaryButton} onClick={() => setSelectedOffer(selectedOffer === reply.id ? null : reply.id)}>Энэ саналыг сонгох</button>{selectedOffer === reply.id && <form onSubmit={event => select(event, reply.id)} className="mt-4 grid gap-4 border-t border-border pt-4 sm:grid-cols-2"><Field label="Техникт холбосон өдөр" name="installed_on" type="date" defaultValue={localDate()} /><Field label="Техникийн одоогийн мотоцаг" name="meter_hours" type="number" min={equipment.find(machine => machine.id === item.equipment_id)?.meter_hours ?? 0} defaultValue={equipment.find(machine => machine.id === item.equipment_id)?.meter_hours ?? 0} /><Field label="Шошгон дээрх серийн дугаар" name="confirmed_serial" /><Field label="Серийн шошгын зураг" name="label_photo" type="file" accept="image/*" /><button className={button + ' sm:col-span-2'}>Саналыг сонгож техникт холбох</button></form>}</div>}{reply.selected && <ProofPanel passportId={reply.passport_id} />}</div>)}</div>
      : <div className="mt-4 border-t border-border pt-4"><div className="flex flex-wrap items-center justify-between gap-3"><p className="text-sm text-muted">{item.offers.length ? 'Таны илгээсэн санал: ' + item.offers.map(reply => reply.part_name + ' · ' + reply.serial).join(', ') : 'Та энэ хүсэлтэд санал илгээгээгүй байна.'}</p>{item.status === 'OPEN' && <button className={button} onClick={() => setWizardRequest(item)}>+ Санал өгөх</button>}</div></div>}
    </section>)}{requests.length === 0 && <div className={card}><EmptyState title={mine ? 'Хүсэлт бүртгээгүй байна' : 'Нээлттэй хүсэлт алга'} description={mine ? 'Техникээ сонгож шинэ хүсэлт илгээнэ.' : 'Уурхай хүсэлт илгээхэд энд харагдана.'} /></div>}</div>
    {wizardRequest && <OfferWizard request={wizardRequest} parts={parts} reservedIds={reservedIds} onClose={() => setWizardRequest(null)} onCreated={part => setParts(current => [part, ...current])} onOffered={() => { setWizardRequest(null); refresh(); setToast('Саналыг уурхайд илгээлээ.') }} />}
    {toast && <Toast message={toast} onClose={() => setToast('')} />}
  </>
}

export function MetersPage() {
  const [equipment, setEquipment] = useState<MeterEquipment[]>([])
  const [error, setError] = useState('')
  function refresh() { get<MeterEquipment[]>('/api/meters/').then(setEquipment).catch(e => setError(e.message)) }
  useEffect(refresh, [])
  async function save(event: FormEvent<HTMLFormElement>, id: number) {
    event.preventDefault(); setError('')
    const form = event.currentTarget
    try { await post('/api/meters/' + id + '/', Object.fromEntries(new FormData(form))); form.reset(); refresh() }
    catch (e) { setError((e as Error).message) }
  }
  return <><PageHeader title="Мотоцаг" description="Техник бүрийн нийт мотоцагийг бүртгэнэ. Нийлүүлсэн сэлбэгийн ажилласан цаг үүнээс тооцогдоно." /><ErrorNotice error={error} />
    <section className={card + ' mb-6 grid gap-4 p-5 text-sm sm:grid-cols-2'}><div><p className="text-muted">Нийт техник</p><p className="text-2xl font-bold">{equipment.length}</p></div><div><p className="text-muted">Мотоцагийн бүртгэл</p><p className="text-2xl font-bold">{equipment.reduce((sum, machine) => sum + machine.readings.length, 0)}</p></div></section>
    <div className="space-y-5">{equipment.map(machine => <section key={machine.id} className={card + ' p-5'}><h2 className="font-semibold">{machine.code} · {machine.name}</h2><p className="mt-1 text-sm text-muted">Сүүлийн мотоцаг: {machine.meter_hours?.toLocaleString() ?? 'Бүртгээгүй'}</p><form onSubmit={event => save(event, machine.id)} className="mt-4 grid gap-4 border-t border-border pt-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end"><Field label="Огноо" name="recorded_on" type="date" defaultValue={localDate()} /><Field label="Нийт мотоцаг" name="meter_hours" type="number" min={machine.meter_hours ?? 0} defaultValue={machine.meter_hours ?? 0} /><button className={button}>Бүртгэх</button></form><details className="mt-4"><summary className="cursor-pointer text-sm font-medium">Түүх ({machine.readings.length})</summary><div className="mt-3 space-y-2 text-sm">{machine.readings.map(row => <p key={row.id}>{row.recorded_on} · {row.meter_hours.toLocaleString()} цаг</p>)}</div></details></section>)}{equipment.length === 0 && <p className={card + ' p-6 text-sm text-muted'}>Эхлээд техникээ бүртгэнэ.</p>}</div>
  </>
}

export function WorkPage() {
  const [equipment, setEquipment] = useState<Equipment[]>([])
  const [selected, setSelected] = useState<number | null>(null)
  const [rows, setRows] = useState<WorkRow[]>([])
  const [error, setError] = useState('')
  function loadWork(id: number) { get<WorkRow[]>('/api/work/?equipment_id=' + id).then(setRows).catch(e => setError(e.message)) }
  useEffect(() => { get<Equipment[]>('/api/equipment/').then(setEquipment).catch(e => setError(e.message)) }, [])
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError('')
    const form = event.currentTarget
    try { await post('/api/work/', Object.fromEntries(new FormData(form))); form.reset(); if (selected) loadWork(selected); get<Equipment[]>('/api/equipment/').then(setEquipment).catch(e => setError(e.message)) }
    catch (e) { setError((e as Error).message) }
  }
  const machine = equipment.find(item => item.id === selected)
  return <><PageHeader title="Засвар, үзлэг" description="Нэг техникээ сонгоод ажлын төрлийг Засвар эсвэл Үзлэг гэж бүртгэнэ." /><ErrorNotice error={error} />
    <div className="mb-5 flex flex-wrap gap-2">{equipment.map(item => <button key={item.id} className={selected === item.id ? button : secondaryButton} onClick={() => { setSelected(item.id); setRows([]); loadWork(item.id) }}>{item.code} · {item.name}</button>)}</div>
    {machine ? <section className={card + ' p-5'}><h2 className="font-semibold">{machine.code} · {machine.name}</h2><p className="mt-1 text-sm text-muted">Сүүлийн мотоцаг: {machine.meter_hours?.toLocaleString() ?? 'Бүртгээгүй'}</p><form onSubmit={save} className="mt-4 grid gap-4 border-t border-border pt-4 sm:grid-cols-2"><input type="hidden" name="equipment_id" value={machine.id} /><Field label="Ажлын төрөл" name="kind"><option value="REPAIR">Засвар</option><option value="INSPECTION">Үзлэг</option></Field><Field label="Хийсэн өдөр" name="performed_on" type="date" defaultValue={localDate()} /><Field label="Техникийн мотоцаг" name="meter_hours" type="number" min={machine.meter_hours ?? 0} defaultValue={machine.meter_hours ?? 0} /><label className="block text-sm font-medium sm:col-span-2">Хийсэн ажил<textarea className={input} name="description" rows={3} required /></label><button className={button}>Ажил бүртгэх</button></form><h3 className="mt-6 border-t border-border pt-4 font-semibold">Энэ техникийн түүх</h3><div className="mt-3 space-y-3 text-sm">{rows.map(row => <div key={row.id} className="rounded-lg bg-surface p-3"><b>{row.kind === 'REPAIR' ? 'Засвар' : 'Үзлэг'}</b> · {row.performed_on} · {row.meter_hours.toLocaleString()} цаг<p className="mt-1">{row.description}</p></div>)}{rows.length === 0 && <p className="text-muted">Бүртгэл байхгүй.</p>}</div></section> : <p className={card + ' p-6 text-sm text-muted'}>Техникээ сонгоно уу.</p>}
  </>
}

export function SuppliedPage() {
  const [items, setItems] = useState<Supplied[]>([])
  const [error, setError] = useState('')
  const [params] = useSearchParams()
  const offerId = Number(params.get('offer'))
  useEffect(() => { get<Supplied[]>('/api/supplied-history/').then(setItems).catch(e => setError(e.message)) }, [offerId])
  useEffect(() => {
    if (offerId && items.some(item => item.offer_id === offerId)) document.getElementById('offer-' + offerId)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [offerId, items])
  return <>
    <PageHeader title="Нийлүүлсэн сэлбэгийн түүх" description="Техникт холбогдсоноос хойших мотоцаг, засвар, үзлэгийг харна." />
    <ErrorNotice error={error} />
    <div className="space-y-5">{items.map((item, index) => <section key={item.serial + '-' + index} id={item.offer_id ? 'offer-' + item.offer_id : undefined} className={card + ' scroll-mt-24 p-5'}>
      <h2 className="font-semibold">{item.part_name} · {item.serial}</h2>
      <p className="mt-1 text-sm text-muted">{item.mine} · {item.equipment_code} · {item.equipment_name}</p>
      <div className="mt-4 grid gap-3 text-sm sm:grid-cols-3"><p>Холбосон: <b>{item.installed_on}</b></p><p>Ажилласан: <b>{item.hours_used.toLocaleString()} цаг</b></p><p>Баталгаа: <b>{item.warranty_hours?.toLocaleString() ?? '—'} цаг</b></p></div>
      {item.offer_id && <a className="mt-3 inline-block text-sm text-primary" href={'/api/supplier-offers/' + item.offer_id + '/instructions/'} target="_blank" rel="noreferrer">Илгээсэн PDF заавар</a>}
      {item.label_evidence_id && <a className="ml-4 inline-block text-sm text-primary" href={'/api/documents/' + item.label_evidence_id + '/download/'} target="_blank" rel="noreferrer">Холбох үеийн серийн шошгын зураг</a>}
      <div className="mt-5 border-t border-border pt-2">
        <details className="border-b border-border py-3"><summary className="cursor-pointer font-semibold">Мотоцагийн түүх ({item.readings.length})</summary><div className="mt-3 space-y-2 text-sm">{item.readings.length ? item.readings.map((row, i) => <p key={i} className="rounded-lg bg-surface p-3">{row.recorded_on} · {row.meter_hours.toLocaleString()} цаг</p>) : <p className="text-muted">Бүртгэл байхгүй.</p>}</div></details>
        <details className="py-3"><summary className="cursor-pointer font-semibold">Засвар, үзлэг ({item.work.length})</summary><div className="mt-3 space-y-2 text-sm">{item.work.length ? item.work.map((row, i) => <p key={i} className="rounded-lg bg-surface p-3"><b>{row.kind === 'REPAIR' ? 'Засвар' : 'Үзлэг'}</b> · {row.performed_on} · {row.meter_hours.toLocaleString()} цаг · {row.description}</p>) : <p className="text-muted">Бүртгэл байхгүй.</p>}</div></details>
      </div>
      <ProofPanel passportId={item.passport_id} />
    </section>)}{items.length === 0 && <p className={card + ' p-6 text-sm text-muted'}>Техникт холбогдсон сэлбэг одоогоор байхгүй.</p>}</div>
  </>
}
