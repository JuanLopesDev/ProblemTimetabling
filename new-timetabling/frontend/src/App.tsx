import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react'
import { ApiError, api, getAccessToken, setAccessToken } from './api'
import type { ClassGroup, Course, Dashboard, Id, Professor, Resource, ScheduleEntry, Subject, TimeSlot, User } from './types'

const weekdays = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado']
type View = 'dashboard' | 'schedule' | 'courses' | 'professors' | 'subjects' | 'time-slots' | 'class-groups' | 'schedule-entries'
type Store = { courses: Course[]; professors: Professor[]; subjects: Subject[]; slots: TimeSlot[]; groups: ClassGroup[]; entries: ScheduleEntry[] }
const emptyStore: Store = { courses: [], professors: [], subjects: [], slots: [], groups: [], entries: [] }
const labels: Record<View, string> = { dashboard: 'Visão geral', schedule: 'Grade semanal', courses: 'Cursos', professors: 'Professores', subjects: 'Disciplinas', 'time-slots': 'Faixas de horário', 'class-groups': 'Turmas', 'schedule-entries': 'Alocações' }

function errorMessage(error: unknown) { return error instanceof Error ? error.message : 'Ocorreu um erro inesperado.' }
function loadUser(): User | null { try { const data = sessionStorage.getItem('user'); return data ? JSON.parse(data) as User : null } catch { return null } }

export default function App() {
  const [user, setUser] = useState<User | null>(loadUser)
  const [view, setView] = useState<View>('dashboard')
  const [store, setStore] = useState<Store>(emptyStore)
  const [summary, setSummary] = useState<Dashboard | null>(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const refresh = useCallback(async () => {
    if (!getAccessToken()) return
    setLoading(true); setError('')
    try {
      const [courses, professors, subjects, slots, groups, entries, dashboard] = await Promise.all([
        api.get<Course[]>('/courses'), api.get<Professor[]>('/professors'), api.get<Subject[]>('/subjects'),
        api.get<TimeSlot[]>('/time-slots'), api.get<ClassGroup[]>('/class-groups'), api.get<ScheduleEntry[]>('/schedule-entries'),
        api.get<Dashboard>('/dashboard'),
      ])
      setStore({ courses, professors, subjects, slots, groups, entries }); setSummary(dashboard)
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) logout()
      else setError(errorMessage(e))
    } finally { setLoading(false) }
  }, [])
  useEffect(() => { void refresh() }, [refresh])
  function logout() { setAccessToken(''); sessionStorage.removeItem('user'); setUser(null); setStore(emptyStore); setSummary(null) }
  function authenticated(userInfo: User, token: string) { setAccessToken(token); sessionStorage.setItem('user', JSON.stringify(userInfo)); setUser(userInfo) }
  if (!user) return <Login onAuthenticated={authenticated} />

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-orb">O</span><span>Orbe <b>Acadêmica</b></span></div>
      <p className="section-label">PLANEJAMENTO</p>
      <Nav view={view} change={setView} />
      <div className="sidebar-user"><span>{user.name.slice(0, 1).toUpperCase()}</span><div><b>{user.name}</b><small>{user.role}</small></div></div>
      <button className="nav-button logout" onClick={logout}>↪ Sair</button>
    </aside>
    <main>
      <header className="topbar"><div><p className="eyebrow">GESTÃO ACADÊMICA</p><h1>{labels[view]}</h1></div><div className="api-state"><i className={error ? 'offline' : loading ? 'waiting' : 'online'} />{error ? 'API indisponível' : loading ? 'Sincronizando…' : 'API conectada'}<button aria-label="Atualizar dados" onClick={() => void refresh()}>↻</button></div></header>
      {error && <div className="alert danger"><b>Não foi possível sincronizar.</b> {error}<button onClick={() => void refresh()}>Tentar novamente</button></div>}
      {message && <div className="alert success">{message}<button onClick={() => setMessage('')}>×</button></div>}
      {view === 'dashboard' && <DashboardView summary={summary} store={store} go={setView} />}
      {view === 'schedule' && <Schedule store={store} onChange={() => void refresh()} notify={setMessage} />}
      {['courses', 'professors', 'subjects', 'time-slots', 'class-groups', 'schedule-entries'].includes(view) && <Management resource={view as Resource} store={store} onChange={() => void refresh()} notify={setMessage} />}
    </main>
  </div>
}

function Login({ onAuthenticated }: { onAuthenticated: (user: User, token: string) => void }) {
  const [email, setEmail] = useState(''); const [password, setPassword] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  async function submit(event: FormEvent) { event.preventDefault(); setBusy(true); setError(''); try { const result = await api.login(email, password); onAuthenticated(result.user, result.accessToken) } catch (e) { setError(errorMessage(e)) } finally { setBusy(false) } }
  return <div className="login-page"><section className="login-copy"><span className="brand-orb">O</span><p className="eyebrow">ORBE ACADÊMICA</p><h1>Planejamento com clareza, semana após semana.</h1><p>Organize pessoas, disciplinas e horários em um só ambiente.</p></section><form className="login-card" onSubmit={submit}><p className="eyebrow">ACESSO SEGURO</p><h2>Entrar na plataforma</h2><label>E-mail<input type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} required /></label><label>Senha<input type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} required /></label>{error && <p className="field-error">{error}</p>}<button className="primary" disabled={busy}>{busy ? 'Autenticando…' : 'Entrar'}</button></form></div>
}

function Nav({ view, change }: { view: View; change: (view: View) => void }) {
  const items: [View, string, string][] = [['dashboard', '⌂', 'Visão geral'], ['schedule', '▦', 'Grade semanal'], ['courses', '◈', 'Cursos'], ['subjects', '▤', 'Disciplinas'], ['professors', '♙', 'Professores'], ['time-slots', '◷', 'Faixas de horário'], ['class-groups', '◉', 'Turmas'], ['schedule-entries', '＋', 'Alocações']]
  return <nav>{items.map(([id, icon, label]) => <button key={id} onClick={() => change(id)} className={view === id ? 'nav-button selected' : 'nav-button'}><span>{icon}</span>{label}</button>)}</nav>
}

function DashboardView({ summary, store, go }: { summary: Dashboard | null; store: Store; go: (view: View) => void }) {
  const cards = [['Cursos', summary?.courses ?? store.courses.length, '◈', 'courses'], ['Disciplinas', summary?.subjects ?? store.subjects.length, '▤', 'subjects'], ['Professores', summary?.professors ?? store.professors.length, '♙', 'professors'], ['Aulas alocadas', summary?.scheduleEntries ?? store.entries.length, '▦', 'schedule']] as const
  return <section className="content"><div className="intro"><div><h2>Seu campus em movimento</h2><p>Acompanhe os cadastros e mantenha a grade acadêmica organizada.</p></div><button className="primary" onClick={() => go('schedule')}>Abrir grade semanal →</button></div><div className="stats">{cards.map(([label, value, icon, target]) => <button className="stat-card" key={label} onClick={() => go(target)}><span>{icon}</span><div><small>{label}</small><strong>{value.toString().padStart(2, '0')}</strong></div><em>→</em></button>)}</div><section className="insight"><div><p className="eyebrow">PRÓXIMO PASSO</p><h2>Pronto para distribuir as aulas?</h2><p>Cadastre faixas de horário e turmas antes de criar novas alocações.</p></div><button className="secondary" onClick={() => go('time-slots')}>Gerenciar faixas</button></section></section>
}

function Schedule({ store, onChange, notify }: { store: Store; onChange: () => void; notify: (message: string) => void }) {
  const [query, setQuery] = useState(''); const [courseId, setCourseId] = useState(''); const [modal, setModal] = useState(false)
  const shown = useMemo(() => store.entries.filter(entry => { const group = store.groups.find(x => x.id === entry.classGroupId); const subject = store.subjects.find(x => x.id === group?.subjectId); const professor = store.professors.find(x => x.id === group?.professorId); const text = `${group?.name} ${subject?.name} ${professor?.name}`.toLocaleLowerCase('pt-BR'); return (!courseId || subject?.courseId === courseId) && (!query || text.includes(query.toLocaleLowerCase('pt-BR'))) }), [store, courseId, query])
  const times = [...store.slots].sort((a,b) => a.startTime.localeCompare(b.startTime)).filter((slot, index, array) => index === array.findIndex(x => x.startTime === slot.startTime && x.endTime === slot.endTime))
  return <section className="content"><div className="page-actions"><div><h2>Horários da semana</h2><p>Visualização consolidada das aulas programadas.</p></div><button className="primary" onClick={() => setModal(true)}>＋ Nova alocação</button></div><div className="filters"><input aria-label="Buscar alocações" value={query} onChange={e => setQuery(e.target.value)} placeholder="Buscar disciplina, turma ou professor…" /><select value={courseId} onChange={e => setCourseId(e.target.value)}><option value="">Todos os cursos</option>{store.courses.map(course => <option value={course.id} key={course.id}>{course.name}</option>)}</select><button className="text-button" onClick={() => { setQuery(''); setCourseId('') }}>Limpar filtros</button></div><div className="schedule"><div className="schedule-head"><span>HORÁRIO</span>{weekdays.slice(0, 5).map(day => <span key={day}>{day.toUpperCase()}</span>)}</div>{times.map(time => <div className="schedule-row" key={`${time.startTime}-${time.endTime}`}><div className="time"><b>{time.startTime.slice(0, 5)}</b><small>{time.endTime.slice(0, 5)}</small></div>{[1,2,3,4,5].map(day => <div className="schedule-cell" key={day}>{shown.filter(entry => { const slot = store.slots.find(s => s.id === entry.timeSlotId); return slot?.weekday === day && slot.startTime === time.startTime && slot.endTime === time.endTime }).map(entry => <ClassCard key={entry.id} entry={entry} store={store} onRemoved={onChange} notify={notify} />)}</div>)}</div>)}</div>{!times.length && <Empty title="Sua grade começa aqui" description="Cadastre faixas de horário para organizar a semana." />}{modal && <Editor resource="schedule-entries" store={store} close={() => setModal(false)} saved={() => { setModal(false); onChange(); notify('Alocação criada com sucesso.') }} />}</section>
}

function ClassCard({ entry, store, onRemoved, notify }: { entry: ScheduleEntry; store: Store; onRemoved: () => void; notify: (message: string) => void }) { const group = store.groups.find(x => x.id === entry.classGroupId); const subject = store.subjects.find(x => x.id === group?.subjectId); const professor = store.professors.find(x => x.id === group?.professorId); async function remove() { if (!confirm('Remover esta alocação?')) return; try { await api.remove('schedule-entries', entry.id); onRemoved(); notify('Alocação removida.') } catch (e) { notify(errorMessage(e)) } } return <article className="class-card"><button aria-label="Remover alocação" onClick={() => void remove()}>×</button><b>{subject?.name || 'Disciplina indisponível'}</b><span>{group?.name}</span><small>{professor?.name}</small></article> }

function Management({ resource, store, onChange, notify }: { resource: Resource; store: Store; onChange: () => void; notify: (message: string) => void }) {
  const [search, setSearch] = useState(''); const [editing, setEditing] = useState<Id | 'new' | null>(null)
  const rows = resourceRows(resource, store).filter(row => row.text.toLocaleLowerCase('pt-BR').includes(search.toLocaleLowerCase('pt-BR')))
  const title = labels[resource]
  async function remove(id: Id) { if (!confirm('Excluir este registro? Esta ação pode afetar registros relacionados.')) return; try { await api.remove(resource, id); onChange(); notify('Registro removido.') } catch (e) { notify(errorMessage(e)) } }
  return <section className="content"><div className="page-actions"><div><h2>{title}</h2><p>Dados sincronizados diretamente com a API.</p></div><button className="primary" onClick={() => setEditing('new')}>＋ Novo registro</button></div><div className="filters"><input aria-label={`Buscar em ${title}`} value={search} onChange={e => setSearch(e.target.value)} placeholder={`Buscar em ${title.toLocaleLowerCase('pt-BR')}…`} /></div><div className="table-card"><table><thead><tr>{resourceColumns(resource).map(column => <th key={column}>{column}</th>)}<th aria-label="Ações" /></tr></thead><tbody>{rows.map(row => <tr key={row.id}>{row.cells.map((cell, index) => <td key={index}>{index === 0 ? <b>{cell}</b> : cell}</td>)}<td className="row-actions"><button onClick={() => setEditing(row.id)}>Editar</button><button className="danger-button" onClick={() => void remove(row.id)}>Excluir</button></td></tr>)}</tbody></table>{!rows.length && <Empty title="Nenhum registro encontrado" description="Ajuste a busca ou crie um novo registro." />}</div>{editing && <Editor resource={resource} store={store} id={editing === 'new' ? undefined : editing} close={() => setEditing(null)} saved={() => { setEditing(null); onChange(); notify('Registro salvo com sucesso.') }} />}</section>
}

type Row = { id: Id; cells: string[]; text: string }
function resourceColumns(resource: Resource) { return ({ courses: ['CÓDIGO', 'CURSO'], professors: ['MATRÍCULA', 'PROFESSOR', 'E-MAIL'], subjects: ['CÓDIGO', 'DISCIPLINA', 'CURSO', 'CARGA'], 'time-slots': ['DIA', 'INÍCIO', 'TÉRMINO'], 'class-groups': ['TURMA', 'DISCIPLINA', 'PROFESSOR', 'SEMESTRE'], 'schedule-entries': ['TURMA', 'FAIXA DE HORÁRIO'] } satisfies Record<Resource, string[]>)[resource] }
function resourceRows(resource: Resource, store: Store): Row[] { const course = (id: Id) => store.courses.find(x => x.id === id)?.name || '—'; const subject = (id: Id) => store.subjects.find(x => x.id === id)?.name || '—'; const professor = (id: Id) => store.professors.find(x => x.id === id)?.name || '—'; const group = (id: Id) => store.groups.find(x => x.id === id); const slot = (id: Id) => store.slots.find(x => x.id === id); switch(resource) { case 'courses': return store.courses.map(x => ({id:x.id,cells:[x.code,x.name],text:`${x.code} ${x.name}`})); case 'professors': return store.professors.map(x => ({id:x.id,cells:[x.registration,x.name,x.email],text:`${x.registration} ${x.name} ${x.email}`})); case 'subjects': return store.subjects.map(x => ({id:x.id,cells:[x.code,x.name,course(x.courseId),`${x.workloadHours}h`],text:`${x.code} ${x.name} ${course(x.courseId)}`})); case 'time-slots': return store.slots.map(x => ({id:x.id,cells:[weekdays[x.weekday - 1] || '—',x.startTime.slice(0,5),x.endTime.slice(0,5)],text:`${x.weekday} ${x.startTime} ${x.endTime}`})); case 'class-groups': return store.groups.map(x => ({id:x.id,cells:[x.name,subject(x.subjectId),professor(x.professorId),`${x.semester}º`],text:`${x.name} ${subject(x.subjectId)} ${professor(x.professorId)}`})); case 'schedule-entries': return store.entries.map(x => { const item=group(x.classGroupId); const time=slot(x.timeSlotId); return {id:x.id,cells:[item?.name || '—',time ? `${weekdays[time.weekday-1]} · ${time.startTime.slice(0,5)}–${time.endTime.slice(0,5)}` : '—'],text:`${item?.name} ${time?.startTime}`} }) } }

function Editor({ resource, store, id, close, saved }: { resource: Resource; store: Store; id?: Id; close: () => void; saved: () => void }) {
  const existing = id ? ({ courses: store.courses, professors: store.professors, subjects: store.subjects, 'time-slots': store.slots, 'class-groups': store.groups, 'schedule-entries': store.entries }[resource].find(item => item.id === id)) : undefined
  const [data, setData] = useState<Record<string, string>>(() => Object.fromEntries(Object.entries(existing || {}).filter(([key]) => key !== 'id').map(([key, value]) => [key, String(value)])))
  const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  const fields = editorFields(resource, store)
  function change(key: string, value: string) { setData(current => ({ ...current, [key]: value })) }
  async function submit(event: FormEvent) { event.preventDefault(); setBusy(true); setError(''); const payload: Record<string, unknown> = {}; fields.forEach(field => payload[field.key] = field.type === 'number' ? Number(data[field.key]) : data[field.key]); try { id ? await api.update(resource, id, payload) : await api.create(resource, payload); saved() } catch (e) { setError(errorMessage(e)) } finally { setBusy(false) } }
  return <div className="modal-backdrop" role="presentation"><form className="modal" onSubmit={submit}><header><div><p className="eyebrow">{id ? 'EDIÇÃO' : 'NOVO CADASTRO'}</p><h2>{id ? 'Atualizar registro' : 'Adicionar registro'}</h2></div><button type="button" aria-label="Fechar" onClick={close}>×</button></header>{fields.map(field => <label key={field.key}>{field.label}{field.options ? <select value={data[field.key] || ''} onChange={e => change(field.key, e.target.value)} required><option value="" disabled>Selecione…</option>{field.options.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}</select> : <input type={field.type || 'text'} value={data[field.key] || ''} min={field.type === 'number' ? 1 : undefined} onChange={e => change(field.key, e.target.value)} required />}</label>)}{error && <p className="field-error">{error}</p>}<footer><button type="button" className="secondary" onClick={close}>Cancelar</button><button className="primary" disabled={busy}>{busy ? 'Salvando…' : 'Salvar'}</button></footer></form></div>
}
type Field = { key: string; label: string; type?: string; options?: { value: string; label: string }[] }
function editorFields(resource: Resource, store: Store): Field[] { const choices = (rows: {id:Id}[], text: (value: never) => string) => rows.map(value => ({value:value.id,label:text(value as never)})); switch(resource) { case 'courses': return [{key:'name',label:'Nome do curso'},{key:'code',label:'Código do curso'}]; case 'professors': return [{key:'name',label:'Nome completo'},{key:'email',label:'E-mail',type:'email'},{key:'registration',label:'Matrícula'}]; case 'subjects': return [{key:'name',label:'Nome da disciplina'},{key:'code',label:'Código'},{key:'workloadHours',label:'Carga horária (horas)',type:'number'},{key:'courseId',label:'Curso',options:choices(store.courses, x => (x as Course).name)}]; case 'time-slots': return [{key:'weekday',label:'Dia da semana',options:weekdays.map((label,index)=>({value:String(index+1),label}))},{key:'startTime',label:'Início',type:'time'},{key:'endTime',label:'Término',type:'time'}]; case 'class-groups': return [{key:'name',label:'Identificação da turma'},{key:'subjectId',label:'Disciplina',options:choices(store.subjects,x=>(x as Subject).name)},{key:'professorId',label:'Professor',options:choices(store.professors,x=>(x as Professor).name)},{key:'semester',label:'Semestre',type:'number'}]; case 'schedule-entries': return [{key:'classGroupId',label:'Turma',options:choices(store.groups,x=>{const group=x as ClassGroup; return `${group.name} · ${store.subjects.find(s=>s.id===group.subjectId)?.name || ''}`})},{key:'timeSlotId',label:'Faixa de horário',options:choices(store.slots,x=>{const slot=x as TimeSlot; return `${weekdays[slot.weekday-1]} · ${slot.startTime.slice(0,5)}–${slot.endTime.slice(0,5)}`})}] } }
function Empty({ title, description }: { title: string; description: string }) { return <div className="empty"><span>◌</span><b>{title}</b><p>{description}</p></div> }
