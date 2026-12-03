import { useEffect, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { useAuth } from '../auth/AuthContext'
import { get, localDate, post } from '../../lib/api'
import { button, card, ErrorNotice, Field, input, PageHeader, secondaryButton } from '../../components/UI'
import { EmptyState } from '../../components/ui/EmptyState'
import { Toast } from '../../components/ui/Toast'
import type { Passport } from '../../types'

type Claim = {
  id: number; passport_id: number; equipment_id: number | null; serial: string; part_name: string; mine: string; supplier: string;
  failed_on: string; meter_hours: number; description: string; evidence_id: number;
  status: 'SUBMITTED' | 'ACCEPTED' | 'REJECTED'; decision_reason: string; offer_id: number | null;
  warranty: { within_terms: boolean; hours_used: number; hours_remaining: number | null };
  assessment: { pm_status: string; warranty_status?: string };
}
type Proof = { id: number; kind: 'INSTALL' | 'CLAIM' | 'DECISION'; record_id: number; digest: string; content_match: boolean; chain_status: string; chain_id: number | null; tx_hash: string; created_by: string; created_at: string }

export function ProofPanel({ passportId, claimId }: { passportId: number; claimId?: number }) {
  const [proofs, setProofs] = useState<Proof[]>([])
  const [results, setResults] = useState<Record<number, Proof & { uploaded_file_match?: boolean }>>({})
  const [error, setError] = useState('')
  useEffect(() => { get<Proof[]>('/api/proofs/?passport_id=' + passportId).then(setProofs).catch(e => setError(e.message)) }, [passportId])
  async function verify(event: FormEvent<HTMLFormElement>, id: number) {
    event.preventDefault(); setError('')
    try {
      const result = await post<Proof & { uploaded_file_match?: boolean }>('/api/proofs/' + id + '/verify/', new FormData(event.currentTarget))
      setResults(current => ({ ...current, [id]: result }))
    } catch (e) { setError((e as Error).message) }
  }
  const labels = { INSTALL: 'Сэлбэг холбосон', CLAIM: 'Эвдрэл мэдэгдсэн', DECISION: 'Шийдвэр гаргасан' }
  const visible = claimId ? proofs.filter(proof => proof.kind === 'INSTALL' || proof.record_id === claimId) : proofs
  return <details className="mt-4 border-t border-border pt-3"><summary className="cursor-pointer font-medium">Баримтын баталгаажуулалт ({visible.length})</summary><div className="mt-3 space-y-3"><ErrorNotice error={error} />{visible.map(proof => {
    const result = results[proof.id] || proof
    return <form key={proof.id} onSubmit={event => verify(event, proof.id)} className="rounded-lg bg-surface p-3 text-sm">
      <p className="font-semibold">{labels[proof.kind]}</p>
      <p className="mt-1 text-xs text-muted">Бүртгэсэн: {proof.created_by} · {new Date(proof.created_at).toLocaleString('mn-MN')}</p>
      <p className="mt-1 break-all text-xs text-muted">SHA-256: {proof.digest}</p>
      <p className="mt-2">Системийн баримт: <b>{result.content_match ? 'Дотоод hash таарч байна' : 'Таарахгүй'}</b></p>
      <p>Blockchain: <b>{result.chain_status === 'CONFIRMED' ? 'Баталгаажсан' : result.chain_status === 'NOT_ANCHORED' ? 'Сүлжээнд бичигдээгүй' : result.chain_status === 'PENDING' ? 'Батлагдахыг хүлээж байна' : result.chain_status === 'MISMATCH' ? 'Transaction таарахгүй' : result.chain_status === 'WRONG_NETWORK' ? 'Сүлжээ таарахгүй' : 'Шалгаж чадсангүй'}</b></p>
      {proof.tx_hash && <p className="mt-1 break-all text-xs">Transaction ID: {proof.chain_id === 11155111 ? <a className="text-primary underline" target="_blank" rel="noreferrer" href={'https://sepolia.etherscan.io/tx/' + proof.tx_hash}>{proof.tx_hash}</a> : proof.tx_hash}</p>}
      {proof.kind !== 'DECISION' && <label className="mt-3 block">Зурагтай дахин тулгах<input type="file" name="file" accept="image/*" className={input} /></label>}
      {'uploaded_file_match' in result && <p className="mt-2 font-medium">Оруулсан зураг: {result.uploaded_file_match ? 'Таарч байна' : 'Таарахгүй'}</p>}
      <button className={secondaryButton + ' mt-3'}>Шалгах</button>
    </form>
  })}{visible.length === 0 && <p className="text-sm text-muted">Энэ бүртгэлд баталгаажуулалт үүсээгүй байна.</p>}</div></details>
}

export function ClaimsPage() {
  const { user } = useAuth()
  const mine = user?.organization.kind === 'MINE'
  const [params] = useSearchParams()
  const claimId = Number(params.get('claim'))
  const [claims, setClaims] = useState<Claim[]>([])
  const [parts, setParts] = useState<Passport[]>([])
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')
  function refresh() { get<Claim[]>('/api/claims/').then(setClaims).catch(e => setError(e.message)) }
  useEffect(() => {
    refresh()
    if (mine) get<Passport[]>('/api/passports/').then(setParts).catch(e => setError(e.message))
  }, [mine])
  useEffect(() => {
    if (claimId && claims.some(claim => claim.id === claimId)) document.getElementById('claim-' + claimId)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [claimId, claims])
  async function submitClaim(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError('')
    const form = event.currentTarget
    try { await post('/api/claims/', new FormData(form)); form.reset(); refresh(); setToast('Эвдрэлийн хүсэлтийг нийлүүлэгчид илгээлээ.') }
    catch (e) { setError((e as Error).message) }
  }
  async function decide(event: FormEvent<HTMLFormElement>, id: number) {
    event.preventDefault(); setError('')
    try { await post('/api/claims/' + id + '/decision/', Object.fromEntries(new FormData(event.currentTarget))); refresh(); setToast('Шийдвэрийг уурхайд илгээлээ.') }
    catch (e) { setError((e as Error).message) }
  }
  async function remove(event: FormEvent<HTMLFormElement>, passportId: number) {
    event.preventDefault(); setError('')
    try {
      await post('/api/passports/' + passportId + '/remove/', new FormData(event.currentTarget))
      get<Passport[]>('/api/passports/').then(setParts).catch(e => setError(e.message))
      setToast('Эвдэрсэн сэлбэгийг техникээс салгалаа.')
    } catch (e) { setError((e as Error).message) }
  }
  return <>
    <PageHeader title="Сэлбэгийн эвдрэл" description={mine ? 'Техникт холбогдсон сэлбэгийн эвдрэлийг зураг, мотоцагтай мэдэгдэнэ.' : 'Уурхайгаас ирсэн эвдрэлийн хүсэлтийг баримттай нь шалгаж шийдвэрлэнэ.'} />
    <ErrorNotice error={error} />
    {mine && <form onSubmit={submitClaim} className={card + ' mb-6 grid gap-4 p-5 sm:grid-cols-2'}><h2 className="font-semibold sm:col-span-2">Эвдрэл мэдэгдэх</h2><Field label="Эвдэрсэн сэлбэг" name="passport_id"><option value="">Сонгох</option>{parts.filter(part => part.status === 'INSTALLED').map(part => <option key={part.id} value={part.id}>{part.part_name} · {part.serial} · {part.equipment_code}</option>)}</Field><Field label="Эвдэрсэн өдөр" name="failed_on" type="date" defaultValue={localDate()} /><Field label="Техникийн нийт мотоцаг" name="meter_hours" type="number" min={0} /><Field label="Эвдрэлийн зураг" name="photo" type="file" accept="image/*" /><label className="block text-sm font-medium sm:col-span-2">Эвдрэлийн тайлбар<textarea className={input} name="description" rows={3} required /></label><button className={button + ' sm:col-span-2'} disabled={!parts.some(part => part.status === 'INSTALLED')}>Нийлүүлэгчид мэдэгдэх</button></form>}
    <div className="space-y-4">{claims.map(claim => <section key={claim.id} id={'claim-' + claim.id} className={card + ' scroll-mt-24 p-5'}>
      <div className="flex flex-wrap justify-between gap-2"><h2 className="font-semibold">{claim.part_name} · {claim.serial}</h2><span className="text-sm font-semibold">{claim.status === 'SUBMITTED' ? 'Шийдвэр хүлээж байна' : claim.status === 'ACCEPTED' ? 'Зөвшөөрсөн' : 'Татгалзсан'}</span></div>
      <p className="mt-1 text-sm text-muted">{claim.mine} · {claim.supplier} · {claim.failed_on} · {claim.meter_hours.toLocaleString()} цаг</p>
      <p className="mt-3 text-sm">{claim.description}</p><p className="mt-2 text-sm">Мэдэгдэх үеийн баталгаа: <b>{claim.assessment.warranty_status ? claim.assessment.warranty_status === 'WITHIN' ? 'Хугацаанд багтсан' : 'Хугацаа хэтэрсэн' : 'Хуучин бүртгэлд байхгүй'}</b> · Ажилласан {claim.warranty.hours_used.toLocaleString()} цаг</p>
      <a className="mt-2 inline-block text-sm text-primary underline" href={'/api/documents/' + claim.evidence_id + '/download/'} target="_blank" rel="noreferrer">Эвдрэлийн зураг харах</a>
      {!mine && claim.offer_id && <Link className="ml-4 inline-block text-sm text-primary underline" to={'/supplied?offer=' + claim.offer_id}>Мотоцаг, засварын түүх харах</Link>}
      {claim.status !== 'SUBMITTED' && <p className="mt-3 rounded-lg bg-surface p-3 text-sm"><b>Шийдвэрийн шалтгаан:</b> {claim.decision_reason}</p>}
      {mine && claim.status !== 'SUBMITTED' && parts.some(part => part.id === claim.passport_id && part.status === 'INSTALLED') && <details className="mt-4 border-t border-border pt-3"><summary className="cursor-pointer font-medium">Эвдэрсэн сэлбэгийг салгах</summary><form onSubmit={event => remove(event, claim.passport_id)} className="mt-3 grid gap-3 sm:grid-cols-2"><Field label="Салгасан өдөр" name="removed_on" type="date" defaultValue={localDate()} /><Field label="Техникийн нийт мотоцаг" name="meter_hours" type="number" min={claim.meter_hours} /><Field label="Тоолуур эсвэл салгалтын зураг" name="photo" type="file" accept="image/*" /><Field label="Салгасан шалтгаан" name="reason" /><button className={button + ' sm:col-span-2'}>Сэлбэг салгах</button></form></details>}
      {mine && claim.status === 'ACCEPTED' && <Link className="mt-3 inline-block text-sm text-primary underline" to={claim.equipment_id ? '/requests?equipment=' + claim.equipment_id : '/requests'}>Орлуулах сэлбэгийн хүсэлт үүсгэх</Link>}
      {!mine && claim.status === 'SUBMITTED' && <form onSubmit={event => decide(event, claim.id)} className="mt-4 grid gap-3 border-t border-border pt-4 sm:grid-cols-2"><Field label="Шийдвэр" name="decision"><option value="ACCEPTED">Зөвшөөрөх</option><option value="REJECTED">Татгалзах</option></Field><Field label="Шалтгаан" name="reason" /><button className={button + ' sm:col-span-2'}>Шийдвэр илгээх</button></form>}
      <ProofPanel passportId={claim.passport_id} claimId={claim.id} />
    </section>)}{claims.length === 0 && <div className={card}><EmptyState title="Эвдрэлийн хүсэлт байхгүй" description={mine ? 'Эвдрэл гарсан бол дээрээс сэлбэгээ сонгож мэдэгдэнэ.' : 'Уурхай эвдрэл мэдэгдэхэд энд харагдана.'} /></div>}</div>
    {toast && <Toast message={toast} onClose={() => setToast('')} />}
  </>
}
