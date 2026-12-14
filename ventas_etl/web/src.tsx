import React, {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowUpRight, Bot, CalendarClock, ChartNoAxesCombined, ClipboardList, Database, FileSpreadsheet, House, Settings, ShoppingCart, Sparkles, UploadCloud} from 'lucide-react'
import {ComparisonDashboard, CopilotDialog, Editorial, Mode, downloadReport, clp} from './copilot'
import type {Comparison, Filters, Narrative} from './copilot'
import {emptyFlow, EtlFlow, showStage, suggestMapping} from './etl-flow'
import type {Flow} from './etl-flow'
import './style.css'

const apiRoot = '/api/v1'
const pages = [['/', 'Inicio'], ['/etl', 'ETL de ventas'], ['/analisis', 'Análisis con IA'],
  ['/chat', 'Copiloto'], ['/reportes', 'Reportes'], ['/programaciones', 'Programaciones'],
  ['/configuracion', 'Configuración']]
const moduleIcons = [House, Database, Sparkles, Bot, ClipboardList, CalendarClock, Settings]
const pageTitles = ['ETL de ventas con IA generativa', 'ETL de ventas', 'Análisis con IA generativa',
  'Asistente de ventas IA', 'Reportes de ventas', 'Programaciones', 'Configuración']
const pageDescriptions = ['Explora ventas, órdenes y variaciones por período.', 'Carga, revisa y publica tus archivos Excel.',
  'Genera hallazgos e informes a partir de los datos publicados.', 'Consulta tus ventas y encuentra respuestas en el manual.',
  'Revisa el detalle y descarga reportes con tus filtros.', 'Administra las revalidaciones de tus cargas.',
  'Consulta la configuración de IA, usuarios y auditoría.']
const promptGroups = {
  Ventas: ['¿Cuánto se vendió en noviembre de 2026?', '¿Cuántas órdenes hubo en noviembre de 2026?',
    '¿Cuál fue el ticket promedio?', '¿Cómo se distribuyen las ventas por región?',
    '¿Qué categorías vendieron más?', '¿Qué productos vendieron más?'],
  Comparación: ['Compara noviembre de 2026 con octubre de 2026',
    'Explica la variación de ventas respecto del mes anterior', '¿Y solo en Biobío?', '¿Y en todas las regiones?'],
  Manual: ['ayuda: exportar PDF', 'ayuda: corregir rechazos y duplicados', 'ayuda: publicar un Excel',
    'ayuda: pausar una programación', 'ayuda: configuración de Gemini'],
}
const campos = ['id_venta', 'fecha', 'id_producto', 'categoria', 'region', 'cantidad',
  'precio_unitario_clp', 'id_linea', 'descuento_clp', 'estado']
const dateTime = (value: string) => new Date(value).toLocaleString('es-CL', {timeZone: 'America/Santiago'})
const emptyFilters = {desde: '', hasta: '', region: '', categoria: ''}
const cleanFilters = (value: Filters) => Object.fromEntries(Object.entries(value).filter(([,field]) => field))
const cleanMapping = (value: Record<string,string>) => Object.fromEntries(Object.entries(value).filter(([field,column]) => field !== column))
const normalize = (value: string) => value.toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu, '')
const precedingMonth = (month: string) => {
  const [year, number] = month.split('-').map(Number)
  return `${number === 1 ? year - 1 : year}-${String(number === 1 ? 12 : number - 1).padStart(2,'0')}`
}
let csrf = ''

async function api(path: string, method = 'GET', body?: unknown) {
  const form = body instanceof FormData
  const response = await fetch(apiRoot + path, {
    method, headers: {
      ...(body && !form ? {'Content-Type': 'application/json'} : {}),
      ...(csrf ? {'X-CSRF-Token': csrf} : {})
    },
    body: form ? body : body === undefined ? undefined : JSON.stringify(body)
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Revisa los campos del formulario.')
  }
  return response.json()
}
function Table({columns, rows}: {columns: string[], rows: unknown[][]}) {
  return <div className="table"><table><thead><tr>{columns.map((column, index) =>
    <th key={index} scope="col">{column || 'Sin encabezado'}</th>)}</tr></thead>
    <tbody>{rows.map((row, index) => <tr key={index}>{row.map((value, cell) =>
      <td key={cell}>{String(value ?? '—')}</td>)}</tr>)}</tbody></table></div>
}
function Groups({title, rows}: {title: string, rows: any[]}) {
  const max = Math.max(1, ...rows.map(row => Number(row.ventas)))
  return <section className="card"><h2>{title}</h2>{rows.length ?
    <ul className="groups">{rows.map(row => <li key={row.grupo}>
      <div><span>{row.grupo}</span><strong>{clp(row.ventas)}</strong></div>
      <meter min={0} max={max} value={row.ventas} aria-label={row.grupo}/>
    </li>)}</ul> : <p>Sin ventas para estos filtros.</p>}</section>
}
function Trend({rows}: {rows: {grupo: string, ventas: number}[]}) {
  return <section className="card"><h2>Evolución mensual</h2>
    <canvas aria-hidden="true" className="trend" width={640} height={210} ref={canvas => {
      const ctx = canvas?.getContext('2d')
      if (!ctx) return
      ctx.clearRect(0, 0, 640, 210)
      if (!rows.length) return
      const max = Math.max(1, ...rows.map(row => Number(row.ventas)))
      ctx.font = '13px system-ui'
      for (let tick = 0; tick <= 4; tick++) {
        const y = 174 - 36 * tick
        ctx.strokeStyle = '#e8ddf6'; ctx.lineWidth = 1
        ctx.beginPath(); ctx.moveTo(104, y); ctx.lineTo(624, y); ctx.stroke()
        ctx.fillStyle = '#594974'; ctx.fillText(clp(Math.round(max * tick / 4)), 6, y + 4, 94)
      }
      const points = rows.map((row, index) =>
        [rows.length === 1 ? 352 : 108 + index * 506 / (rows.length - 1), 174 - 144 * Number(row.ventas) / max])
      if (points.length > 1) {
        const gradient = ctx.createLinearGradient(0, 28, 0, 174)
        gradient.addColorStop(0,'#8a4dfc68'); gradient.addColorStop(1,'#c6acf414')
        ctx.beginPath(); ctx.moveTo(points[0][0],174)
        points.forEach(([x,y]) => ctx.lineTo(x,y))
        ctx.lineTo(points[points.length - 1][0],174); ctx.closePath(); ctx.fillStyle = gradient; ctx.fill()
      }
      ctx.strokeStyle = '#7737f0'; ctx.fillStyle = '#7737f0'; ctx.lineWidth = 3
      ctx.beginPath()
      points.forEach(([x,y], index) => index ? ctx.lineTo(x,y) : ctx.moveTo(x,y))
      ctx.stroke()
      points.forEach(([x,y], index) => {
        ctx.beginPath()
        ctx.arc(x, y, 5, 0, 2 * Math.PI)
        ctx.fill()
        if (index % Math.max(1, Math.ceil(rows.length / 6)) === 0 || index === rows.length - 1) {
          ctx.fillStyle = '#594974'; ctx.textAlign = 'center'; ctx.fillText(rows[index].grupo.slice(2), x, 197)
          ctx.fillStyle = '#7737f0'; ctx.textAlign = 'start'
        }
      })
    }}/>
    <details><summary>Valores por mes</summary>
      <Table columns={['Mes','Ventas']} rows={rows.map(row => [row.grupo, clp(row.ventas)])}/>
    </details>
  </section>
}
function Share({title, rows}: {title: string, rows: {grupo: string, ventas: number}[]}) {
  const total = rows.reduce((sum, row) => sum + Number(row.ventas), 0)
  const percentage = new Intl.NumberFormat('es-CL', {style:'percent', maximumFractionDigits:1})
  return <section className="card"><h2>{title}</h2>
    {!total ? <p className="muted">Sin ventas para este período.</p> :
    <div className="share">
      <canvas width={190} height={190} aria-hidden="true" ref={canvas => {
        const ctx = canvas?.getContext('2d')
        if (!ctx) return
        ctx.clearRect(0, 0, 190, 190)
        ctx.lineWidth = 23
        let start = -Math.PI / 2
        rows.forEach((row, index) => {
          const end = start + Number(row.ventas) / (total || 1) * Math.PI * 2
          ctx.strokeStyle = ['#7540d9','#4169d9','#00808b','#c36b17','#a33c76'][index % 5]
          ctx.beginPath()
          ctx.arc(95, 95, 72, start, end)
          ctx.stroke()
          start = end
        })
        ctx.textAlign = 'center'
        ctx.fillStyle = '#201b34'
        ctx.font = 'bold 16px system-ui'
        ctx.fillText(clp(total), 95, 101)
      }}/>
      <ul className="groups share-legend">{rows.map((row, index) => <li key={row.grupo}>
        <div><span className={'share-label share-color-' + index % 5}>{row.grupo}</span>
          <strong>{percentage.format(total ? Number(row.ventas) / total : 0)}</strong></div>
      </li>)}</ul>
    </div>}
  </section>
}
function App() {
  const [user, setUser] = useState<any>(undefined)
  const [page, setPage] = useState(location.pathname)
  const [filters, setFilters] = useState(emptyFilters)
  const [metrics, setMetrics] = useState<any>(null)
  const [options, setOptions] = useState<any>(null)
  const [detail, setDetail] = useState<any[]>([])
  const [tab, setTab] = useState('Resumen')
  const [configTab, setConfigTab] = useState('General')
  const [reportPage, setReportPage] = useState(1)
  const [upload, setUpload] = useState<any>(null)
  const [sheet, setSheet] = useState('')
  const [preview, setPreview] = useState<any>(null)
  const [previewPage, setPreviewPage] = useState(1)
  const [mapping, setMapping] = useState<Record<string,string>>({})
  const [result, setResult] = useState<any>(null)
  const [flow, setFlow] = useState<Flow>(emptyFlow)
  const [selectedFile, setSelectedFile] = useState('')
  const [runs, setRuns] = useState<any[]>([])
  const [insight, setInsight] = useState<any>(null)
  const [month, setMonth] = useState('')
  const [baseMonth, setBaseMonth] = useState('')
  const [comparison, setComparison] = useState<{key: string, data: Comparison} | null>(null)
  const [dimension, setDimension] = useState<'regiones' | 'categorias'>('regiones')
  const [copilot, setCopilot] = useState(false)
  const [copilotFilters, setCopilotFilters] = useState<Filters>(emptyFilters)
  const [explanation, setExplanation] = useState<(Narrative & {comparacion: Comparison}) | null>(null)
  const [loadReview, setLoadReview] = useState<any>(null)
  const [report, setReport] = useState<any>(null)
  const [draft, setDraft] = useState('')
  const [aiMode, setAiMode] = useState('')
  const [question, setQuestion] = useState('')
  const [promptGroup, setPromptGroup] = useState<keyof typeof promptGroups>('Ventas')
  const [chats, setChats] = useState<any[]>([])
  const [schedules, setSchedules] = useState<any[]>([])
  const [schedule, setSchedule] = useState({id: '', run: '', frequency: 'diaria', active: true})
  const [users, setUsers] = useState<any[]>([])
  const [auditEvents, setAuditEvents] = useState<any[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [version, setVersion] = useState(0)
  const editor = ['administrador', 'operador'].includes(user?.role)
  useEffect(() => {
    setAiMode('')
    if (page !== '/configuracion' || !user) return
    let active = true
    api('/ai/status').then(value => { if (active) setAiMode(value.modo) })
      .catch(() => { if (active) setAiMode('desconocido') })
    return () => { active = false }
  }, [page, user])
  const activeFilters = cleanFilters(filters)
  const query = new URLSearchParams(activeFilters).toString()
  const currentMonth = month || options?.hasta?.slice(0, 7) || new Date().toISOString().slice(0,7)
  const previousMonth = baseMonth || precedingMonth(currentMonth)
  const compareBody = {actual: currentMonth + '-01', anterior: previousMonth + '-01',
                       region: filters.region, categoria: filters.categoria}
  const compareKey = new URLSearchParams(compareBody).toString()
  const comparisonData = comparison?.key === compareKey ? comparison.data : null
  const refresh = () => setVersion(value => value + 1)

  function updateUser(account: any) {
    csrf = account?.csrf || ''
    setUser(account)
  }
  function navigate(event: React.MouseEvent<HTMLAnchorElement>, target: string) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    event.preventDefault()
    history.pushState({}, '', target)
    setPage(target)
    setError('')
    setNotice('')
  }
  async function action(operation: () => Promise<void>) {
    setBusy(true)
    setError('')
    setNotice('')
    try { await operation() }
    catch (reason) { setError(String((reason as Error).message)) }
    finally { setBusy(false) }
  }
  function login(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    void action(async () => updateUser(await api('/auth/login', 'POST', Object.fromEntries(data))))
  }
  useEffect(() => {
    api('/auth/me').then(updateUser).catch(() => updateUser(null))
    const back = () => setPage(location.pathname)
    window.addEventListener('popstate', back)
    return () => window.removeEventListener('popstate', back)
  }, [])
  useEffect(() => {
    if (!user) return
    let current = true
    const load = async () => {
      if (['/', '/reportes'].includes(page)) {
        setMetrics(null)
        const [value, all] = await Promise.all([api('/analytics/summary?' + query), api('/analytics/summary')])
        if (current) { setMetrics(value); setOptions(all) }
      }
      if (['/analisis', '/chat'].includes(page)) {
        const all = await api('/analytics/summary')
        if (current) setOptions(all)
      }
      if (page === '/etl' || page === '/programaciones' && editor) {
        const rows = await api('/etl/runs')
        if (current) setRuns(rows)
      }
      if (page === '/programaciones' && editor) {
        const rows = await api('/schedules')
        if (current) setSchedules(rows)
      }
      if (page === '/configuracion' && user.role === 'administrador') {
        const [rows, events] = await Promise.all([api('/users'), api('/audit')])
        if (current) { setUsers(rows); setAuditEvents(events) }
      }
    }
    load().catch(reason => { if (current) setError(reason.message) })
    return () => { current = false }
  }, [page, user, version, query])
  const viewChat = page === '/chat' || copilot
  useEffect(() => {
    if (!viewChat || !user) return
    let current = true
    api('/chat/sessions').then(rows => {
      if (current) setChats(existing => [...existing.filter(row => !rows.some(saved => saved.id === row.id)), ...rows])
    }).catch(reason => { if (current) setError(reason.message) })
    return () => { current = false }
  }, [viewChat, user])
  useEffect(() => {
    if (page !== '/' || !user || !options) return
    let current = true
    api('/analytics/comparison?' + compareKey).then(data => {
      if (current) setComparison({key: compareKey, data})
    }).catch(reason => { if (current) setError(reason.message) })
    return () => { current = false }
  }, [page, user, compareKey, version, Boolean(options)])
  useEffect(() => {
    if (page !== '/reportes' || tab !== 'Detalle' || !user) return
    let current = true
    api('/reports/detail?' + query + '&page=' + reportPage)
      .then(rows => { if (current) setDetail(rows) })
      .catch(reason => { if (current) setError(reason.message) })
    return () => { current = false }
  }, [page, tab, reportPage, query, user])
  const canValidate = campos.slice(0,7).every(field => Boolean(mapping[field]))
  const loadRequest = {upload: upload?.id, hoja: sheet, mapeo: cleanMapping(mapping)}
  async function validateSheet(request: typeof loadRequest) {
    setFlow({step: 3, status: 'running', note: 'Validando formatos, importes y duplicados…'})
    try {
      const data = await showStage(() => api('/etl/validate', 'POST', request))
      setResult(data)
      setFlow({step: 4, status: 'waiting', note: data.aceptadas
        ? `${data.aceptadas} filas listas para publicar. Revisa el resultado antes de confirmar.`
        : 'La validación terminó. Revisa los rechazos y confirma si quieres registrar esta ejecución.'})
    } catch (reason) {
      setFlow({step: 3, status: 'error', note: 'Corrige el mapeo o revisa el archivo para volver a validar.'})
      throw reason
    }
  }
  async function readSheet(identity: string, title: string) {
    setSheet(title); setMapping({}); setPreview(null); setPreviewPage(1); setResult(null); setLoadReview(null)
    setFlow({step: 1, status: 'running', note: `Leyendo la hoja ${title}…`})
    let view
    try {
      view = await showStage(() => api('/uploads/' + identity + '/preview?' + new URLSearchParams({hoja: title, pagina: '1'})))
    } catch (reason) {
      setFlow({step: 1, status: 'error', note: 'No se pudo leer la hoja seleccionada.'})
      throw reason
    }
    setPreview(view)
    setFlow({step: 2, status: 'running', note: 'Buscando columnas que coincidan con el esquema de ventas…'})
    const suggested = await showStage(async () => suggestMapping(view.columnas))
    setMapping(suggested)
    if (campos.slice(0,7).every(field => Boolean(suggested[field]))) {
      await validateSheet({upload: identity, hoja: title, mapeo: cleanMapping(suggested)})
    } else {
      setFlow({step: 2, status: 'waiting', note: 'Completa las columnas obligatorias y pulsa Validar.'})
    }
  }
  function paginatePreview(number: number) {
    void action(async () => {
      const value = await api('/uploads/' + upload.id + '/preview?' + new URLSearchParams({hoja: sheet, pagina: String(number)}))
      setPreview(value); setPreviewPage(number)
    })
  }
  function acceptFile(file?: File) {
    if (!file) return
    const body = new FormData()
    body.append('file', file)
    setSelectedFile(file.name); setUpload(null); setSheet(''); setMapping({}); setPreview(null); setResult(null); setLoadReview(null)
    void action(async () => {
      setFlow({step: 0, status: 'running', note: 'Recibiendo y comprobando el archivo Excel…'})
      let loaded
      try { loaded = await showStage(() => api('/uploads', 'POST', body)) }
      catch (reason) {
        setFlow({step: 0, status: 'error', note: 'VentasETL no pudo recibir el archivo seleccionado.'})
        throw reason
      }
      setUpload(loaded)
      await readSheet(loaded.id, loaded.hojas[0])
    })
  }
  function run(publish: boolean) {
    setLoadReview(null)
    void action(async () => {
      if (!publish) { await validateSheet(loadRequest); return }
      setFlow({step: 4, status: 'running', note: 'Guardando la ejecución y sus ventas válidas…'})
      let data
      try { data = await showStage(() => api('/etl/runs', 'POST', loadRequest)) }
      catch (reason) {
        setFlow({step: 4, status: 'error', note: 'La publicación no se confirmó. Revisa el mensaje antes de reintentar.'})
        throw reason
      }
      setResult(data)
      setFlow({step: 4, status: 'done', note: data.reutilizada ? 'Se recuperó la ejecución publicada anteriormente.' :
        `Ejecución registrada: ${data.aceptadas} ventas aceptadas y ${data.rechazadas} rechazos.`})
      refresh()
    })
  }
  function changeFilter(name: keyof typeof filters, value: string) {
    setFilters({...filters, [name]: value}); setReportPage(1); setInsight(null); setReport(null); setError('')
  }
  function openDetail(scope: Partial<Filters>) {
    setCopilot(false); setFilters({...emptyFilters, ...scope}); setTab('Detalle'); setReportPage(1)
    history.pushState({}, '', '/reportes'); setPage('/reportes')
  }
  function showGraph(scope: Partial<Filters>) {
    setCopilot(false); setFilters({...emptyFilters, ...scope}); setMonth(scope.desde?.slice(0,7) || ''); setBaseMonth('')
    if (page !== '/') { history.pushState({}, '', '/'); setPage('/') }
  }
  function openCopilot(scope: Filters, explainChange = false) {
    setCopilotFilters(scope); setExplanation(null); setCopilot(true)
    if (explainChange) void action(async () => setExplanation(await api('/ai/comparison', 'POST', compareBody)))
  }
  function sendQuestion(scope: Filters, panel: boolean) {
    const text = question.trim()
    if (!text) return
    const query = normalize(text)
    const follow = /^(?:[¿?\s]*(?:y\b|solo\b|ahora\b))/.test(query) && !query.startsWith('ayuda:')
    const next = {...scope}
    const lastComparison = chats[0]?.answer?.comparacion as Comparison | undefined
    const reuseComparison = follow && lastComparison && scope.desde === lastComparison.actual.filtros.desde
      && scope.hasta === lastComparison.actual.filtros.hasta && !/\b20\d{2}\b/.test(query)
    if (!query.startsWith('ayuda:')) {
      for (const [key, values] of [['region', options?.regiones], ['categoria', options?.categorias]] as const) {
        const candidates = (values || []).map(row => String(row.grupo)).sort((a,b) => b.length - a.length)
        const cleaned = ` ${query.replace(/[^a-z0-9 ]/g, ' ')} `
        const match = candidates.find(label => cleaned.includes(` ${normalize(label).replace(/[^a-z0-9 ]/g, ' ')} `))
        if (match) next[key] = match
        else if (query.includes(key === 'region' ? 'todas las regiones' : 'todas las categorias')) next[key] = ''
      }
    }
    void action(async () => {
      const row = await api('/chat/sessions','POST',{
        pregunta: text, filtros: cleanFilters(next), continuacion: follow, usar_periodo_de_pregunta: true,
        ...(reuseComparison ? {comparar_meses: [lastComparison.actual.filtros.desde, lastComparison.anterior.filtros.desde]} : {}),
      })
      if (row.answer.filtros) {
        const context = {...emptyFilters, ...Object.fromEntries(Object.entries(row.answer.filtros).filter(([, v]) => v))}
        if (panel) setCopilotFilters(context)
        else setFilters(context)
      }
      setChats(current => [row, ...current]); setQuestion('')
    })
  }
  function makeReport() {
    void action(async () => {
      const value = await api('/ai/executive-report', 'POST', activeFilters)
      setReport(value)
      setDraft([value.resumen, ...value.hallazgos.map(x => `• ${x}`), ...value.sugerencias.map(x => `• ${x}`)].join('\n\n'))
    })
  }
  function exportExecutiveReport() {
    const m = report.metricas
    downloadReport([
      'Informe ejecutivo de ventas', `Período: ${report.filtros.desde || report.desde || 'N/D'} al ${report.filtros.hasta || report.hasta || 'N/D'}`,
      `Región: ${report.filtros.region || 'Todas'} · Categoría: ${report.filtros.categoria || 'Todas'}`,
      `Ventas netas: ${clp(m.ventas)} · Órdenes: ${m.ordenes} · Ticket: ${clp(m.ticket)}`,
      `Origen del borrador: ${report.modo === 'gemini' ? 'Gemini' : 'Análisis local'}`,
      draft, `Ejecuciones: ${report.fuentes.join(', ') || 'Sin ejecuciones'}`, `Traza: ${report.trace_id}`,
    ].join('\n\n'))
  }
  const filterBar = <div className="filters card">
    <label>Desde<input type="date" value={filters.desde} onChange={e => changeFilter('desde',e.target.value)}/></label>
    <label>Hasta<input type="date" value={filters.hasta} onChange={e => changeFilter('hasta',e.target.value)}/></label>
    <label>Región<select value={filters.region} onChange={e => changeFilter('region',e.target.value)}>
      <option value="">Todas</option>{options?.regiones.map(row => <option key={row.grupo}>{row.grupo}</option>)}</select></label>
    <label>Categoría<select value={filters.categoria} onChange={e => changeFilter('categoria',e.target.value)}>
      <option value="">Todas</option>{options?.categorias.map(row => <option key={row.grupo}>{row.grupo}</option>)}</select></label>
  </div>
  const metricsCards = metrics && <div className="metrics">
    {[['Ventas netas', clp(metrics.ventas)], ['Órdenes', metrics.ordenes],
      ['Ticket promedio', clp(metrics.ticket)], ['Crecimiento interanual', metrics.crecimiento == null ? 'N/D' : metrics.crecimiento + '%']]
      .map(([label,value]) => <div className="card" key={label}><span>{label}</span><strong>{value}</strong></div>)}
  </div>
  const messages = <>{error && <p role="alert" className="message error">{error}</p>}
    {notice && <p role="status" className="message">{notice}</p>}</>
  const pageIndex = Math.max(0, pages.findIndex(([path]) => path === page))
  const PageIcon = moduleIcons[pageIndex]
  const promptContent = <>
    <div className="prompt-tabs" aria-label="Tipo de ejemplo">{(Object.keys(promptGroups) as (keyof typeof promptGroups)[]).map(group =>
      <button type="button" key={group} aria-pressed={promptGroup === group} onClick={() => setPromptGroup(group)}>{group}</button>)}</div>
    <div className="prompt-library-list">{promptGroups[promptGroup].map(prompt => <button type="button" key={prompt}
      onClick={() => setQuestion(prompt)}><span>{prompt}</span><ArrowUpRight size={15} aria-hidden="true"/></button>)}</div>
  </>
  const chatView = (scope: Filters, panel: boolean) => <div className="chat-workspace">
    <div className="chat-context">
      <span>{scope.desde || scope.hasta ? `${scope.desde || 'Inicio'} a ${scope.hasta || 'Fin'}` : 'Todos los períodos'}</span>
      <span>{scope.region || 'Todas las regiones'}</span><span>{scope.categoria || 'Todas las categorías'}</span>
      {panel && <label>Región de la consulta<select value={scope.region} onChange={e => setCopilotFilters({...scope,region:e.target.value})}>
        <option value="">Todas</option>{options?.regiones.map(row => <option key={row.grupo}>{row.grupo}</option>)}
      </select></label>}
    </div>
    {!chats.length && <div className="chat-empty"><span className="page-icon"><Bot size={22}/></span>
      <h2>¿Qué quieres analizar?</h2><p>Elige una pregunta o escribe tu propia consulta.</p></div>}
    <div className="chat-history" aria-label="Historial de consultas">
      {chats.map(row => <article className="chat-turn" key={row.id}>
        <p className="chat-question">{row.question}</p>
        <div className="chat-answer"><div className="chat-origin"><Bot size={17} aria-hidden="true"/><Mode mode={row.answer.modo}/></div>
          <p className="narrative">{row.answer.mensaje}</p>
          {row.answer.hallazgos?.length > 0 && <ul>{row.answer.hallazgos.map((item, i) => <li key={i}>{item}</li>)}</ul>}
          {row.answer.sugerencias?.length > 0 && <details><summary>Qué revisar</summary>
            <ul>{row.answer.sugerencias.map((item, i) => <li key={i}>{item}</li>)}</ul></details>}
          {row.answer.ventas != null && <div className="chat-numbers"><strong>{clp(row.answer.ventas)}</strong>
            <span>{row.answer.ordenes} órdenes</span><span>{clp(row.answer.ticket)} ticket medio</span></div>}
          {row.answer.desglose?.length > 0 && <Table columns={['Grupo','Ventas']}
            rows={row.answer.desglose.map(item => [item.grupo,clp(item.ventas)])}/>}
          {row.answer.comparacion && <>
            <Table columns={['Período','Ventas','Órdenes']} rows={['actual','anterior'].map(key => {
              const period = row.answer.comparacion[key]
              return [period.filtros.desde.slice(0,7), clp(period.ventas), period.ordenes]
            })}/>
            <button className="subtle" onClick={() => openDetail(row.answer.comparacion.anterior.filtros)}>Detalle del mes base</button>
          </>}
          <div className="actions">
            {row.answer.ventas != null && row.answer.filtros && <>
              <button className="subtle" onClick={() => openDetail(row.answer.filtros)}>Abrir detalle</button>
              <button className="subtle" onClick={() => {
                showGraph(row.answer.filtros)
                if (row.answer.comparacion) setBaseMonth(row.answer.comparacion.anterior.filtros.desde.slice(0,7))
              }}>Ver gráfico</button></>}
            {row.answer.documentos?.length > 0 && <a href={apiRoot + '/help/manual'} target="_blank" rel="noreferrer">Consultar fuente</a>}
            <button className="subtle" disabled={busy} onClick={() => action(async () => {
              await api('/chat/sessions/' + row.id,'DELETE'); setChats(rows => rows.filter(item => item.id !== row.id))
            })}>Borrar consulta</button>
          </div>
          {(row.answer.fuentes?.length || row.answer.documentos?.length || row.answer.trace_id) && <details className="trace">
            <summary>Evidencia de la respuesta</summary>
            {row.answer.fuentes?.length > 0 && <p>Ejecuciones · {row.answer.fuentes.join(', ')}</p>}
            {row.answer.documentos?.map(doc => <p key={`${doc.archivo}:${doc.seccion}`}>{doc.archivo} · {doc.seccion}</p>)}
            {row.answer.trace_id && <code>{row.answer.trace_id}</code>}
          </details>}
        </div>
      </article>)}
    </div>
    <form className="composer" onSubmit={e => { e.preventDefault(); sendQuestion(scope, panel) }}>
      {panel && <details className="inline-prompts"><summary>Preguntas de ejemplo</summary>{promptContent}</details>}
      <label>Pregunta<textarea required value={question} maxLength={600} rows={2}
        placeholder="¿Cuánto se vendió por región?" onChange={e => setQuestion(e.target.value)}/></label>
      <button disabled={busy || !question.trim()}><ArrowUpRight size={16} aria-hidden="true"/>{busy ? 'Consultando…' : 'Enviar pregunta'}</button>
    </form>
  </div>

  if (user === undefined) return <main><p role="status">Consultando sesión…</p></main>
  if (!user) return <main className="login"><form className="card" onSubmit={login}>
    <p className="brand">VentasETL <span>AI</span></p><h1>Inicia sesión</h1>{messages}
    <label>Correo<input required name="email" type="email" autoComplete="username"/></label>
    <label>Contraseña<input required name="password" type="password" autoComplete="current-password"/></label>
    <button disabled={busy}>Ingresar</button>
  </form></main>

  return <div className="layout"><aside>
    <p className="brand"><span className="brand-mark"><ChartNoAxesCombined size={19} aria-hidden="true"/></span> VentasETL <span>AI</span></p>
    <nav aria-label="Módulos">{pages.map(([path,label], index) => { const Icon = moduleIcons[index]; return <a key={path} href={path}
      aria-current={page === path ? 'page' : undefined} onClick={event => navigate(event,path)}>
      <Icon size={17} aria-hidden="true"/>{label}</a> })}</nav>
    <div className="account"><strong>{user.role}</strong><small>{user.email}</small>
      <button disabled={busy} onClick={() => action(async () => {
        await api('/auth/logout','POST'); updateUser(null); setUpload(null); setResult(null);
        setMetrics(null); setOptions(null); setChats([]); setRuns([]); setInsight(null);
        setPreview(null); setDetail([]); setSchedules([]); setUsers([]); setAuditEvents([]); setFilters(emptyFilters);
        setCopilot(false); setCopilotFilters(emptyFilters); setComparison(null); setExplanation(null)
        setLoadReview(null); setReport(null); setDraft(''); setQuestion(''); setMonth(''); setBaseMonth('')
        setSheet(''); setMapping({}); setPreviewPage(1); setSelectedFile(''); setFlow(emptyFlow); setConfigTab('General')
      })}>Cerrar sesión</button></div>
  </aside><main>
    <header className="app-heading"><div className="page-heading"><span className="page-icon">
      {page === '/' ? <ShoppingCart size={22} aria-hidden="true"/> : <PageIcon size={22} aria-hidden="true"/>}</span>
      <div><h1>{pageTitles[pageIndex]}</h1><p>{pageDescriptions[pageIndex]}</p></div></div>
      <span className="locale">CLP · Chile</span></header>
    {messages}
    {page === '/' && <>
      <div className="filters card">
        <label>Mes analizado<input type="month" value={currentMonth} onChange={e => setMonth(e.target.value)}/></label>
        <label>Mes de comparación<input type="month" value={previousMonth} onChange={e => setBaseMonth(e.target.value)}/></label>
        <label>Región<select value={filters.region} onChange={e => changeFilter('region',e.target.value)}>
          <option value="">Todas</option>{options?.regiones.map(row => <option key={row.grupo}>{row.grupo}</option>)}</select></label>
        <label>Categoría<select value={filters.categoria} onChange={e => changeFilter('categoria',e.target.value)}>
          <option value="">Todas</option>{options?.categorias.map(row => <option key={row.grupo}>{row.grupo}</option>)}</select></label>
      </div>
      {comparisonData ? <ComparisonDashboard value={comparisonData} dimension={dimension} onDimension={setDimension}
        onDetail={openDetail} busy={busy} onExplain={() => openCopilot(comparisonData.actual.filtros, true)}>
        <div className="overview-grid">
          <Trend rows={(metrics?.meses || []).slice(-12)}/>
          <Share title="Ventas por categoría" rows={comparisonData.participacion_categorias ?? []}/>
          <section className="card insight-card"><h2><Sparkles size={19}/> Hallazgos con IA</h2>
            <p>{comparisonData.anterior.ordenes ? `Ventas del mes: ${clp(comparisonData.actual.ventas)} frente a ${clp(comparisonData.anterior.ventas)} del mes base.`
              : 'El mes base no tiene órdenes con los filtros seleccionados.'}</p>
            <div className="actions"><button disabled={busy} onClick={() => openCopilot(comparisonData.actual.filtros, true)}>Explicar cambio</button>
              <button className="subtle" onClick={() => openCopilot(comparisonData.actual.filtros)}>Abrir copiloto</button></div>
          </section>
        </div>
      </ComparisonDashboard>
        : !error && <p role="status">Calculando la comparación…</p>}
    </>}
    {page === '/etl' && <>
      <EtlFlow flow={flow} filename={selectedFile} rows={preview?.total} result={result}
        busy={busy} onPublish={editor && result && !result.id ? () => run(true) : undefined}/>
      {editor && <section className="card">
        <h2>Archivos de entrada</h2>
        <label className="drop" onDragOver={e => e.preventDefault()} onDrop={e => {
          e.preventDefault(); if (!busy) acceptFile(e.dataTransfer.files[0])
        }}><UploadCloud size={24} aria-hidden="true"/><strong>Selecciona el Excel de origen</strong>
          <small>Arrastra el archivo aquí o selecciónalo. Admite .xlsx y .xls.</small>
          <span className="file-picker-label" aria-hidden="true">{selectedFile ? 'Elegir otro archivo' : 'Elegir archivo'}</span>
          <input className="sr-only" type="file" accept=".xlsx,.xls" disabled={busy}
            onChange={e => {const file = e.target.files?.[0]; e.target.value = ''; acceptFile(file)}}/></label>
        {upload && <><p className="file-loaded"><FileSpreadsheet size={19}/> {upload.nombre} · {Math.ceil(upload.bytes / 1024)} KB</p>
          <label>Hoja<select disabled={busy} value={sheet} onChange={e => {const value = e.target.value; void action(() => readSheet(upload.id, value))}}>
            {upload.hojas.map(value => <option key={value}>{value}</option>)}</select></label></>}
        {preview && <><h3>Vista previa</h3><Table columns={preview.columnas} rows={preview.filas}/>
          <div className="actions"><button disabled={busy || previewPage === 1} onClick={() => paginatePreview(previewPage - 1)}>Anterior</button>
            <span>Página {previewPage}</span>
            <button disabled={busy || previewPage * 20 >= preview.total} onClick={() => paginatePreview(previewPage + 1)}>Siguiente</button></div>
          <h3>Mapeo de columnas</h3><div className="mapping">{campos.map((field,index) =>
            <label key={field}>{field}{index < 7 && ' *'}<select disabled={busy} value={mapping[field] ?? ''}
              onChange={e => { setMapping({...mapping,[field]:e.target.value}); setResult(null); setLoadReview(null)
                setFlow({step: 2, status: 'waiting', note: 'Mapeo actualizado. Vuelve a validar antes de publicar.'}) }}>
              <option value="">Seleccionar</option>{[...new Set<string>(preview.columnas)].filter(Boolean).map(value =>
                <option key={value}>{value}</option>)}</select></label>)}</div>
          <div className="actions"><button disabled={busy || !canValidate} onClick={() => run(false)}>Validar</button></div>
        </>}
        {result && <div role="status"><p>{result.aceptadas} aceptadas · {result.rechazadas} rechazadas</p>
          {result.errores?.length > 0 && <Table columns={['Fila','Motivo']} rows={result.errores.map(row => [row.fila,row.motivo])}/>}
          {!result.id && <button disabled={busy} onClick={() => action(async () => setLoadReview(await api('/ai/load-review', 'POST', {
            ...loadRequest,
          })))}>Explicar resultado de la carga</button>}
          {loadReview && <Editorial value={loadReview}>
            <p>{loadReview.aceptadas} aceptadas · {loadReview.rechazadas} rechazadas</p>
            {loadReview.motivos.length > 0 && <Table columns={['Causa', 'Filas']} rows={loadReview.motivos}/>}
          </Editorial>}</div>}
      </section>}
      <section className="card"><h2>Historial de ejecuciones</h2>
        {runs.length ? <ul className="history">{runs.map(row => <li key={row.id}>
          <strong>{row.hoja}</strong> · {dateTime(row.fecha)} · {row.aceptadas} aceptadas · {row.rechazadas} rechazadas
          {editor && row.rechazadas > 0 && <a href={apiRoot + '/etl/runs/' + row.id + '/errores'}> Descargar errores</a>}
        </li>)}</ul> : <p>Aún no hay ejecuciones.</p>}</section>
    </>}
    {page === '/analisis' && <>{filterBar}<div className="analysis-grid"><section className="card insight-card"><h2><Sparkles size={20}/> Hallazgos de ventas</h2>
      <p className="muted">Resume el período seleccionado y revisa qué categoría concentra más ventas.</p>
      <div className="actions"><button disabled={busy} onClick={() => action(async () => setInsight(await api('/ai/insights','POST',activeFilters)))}>Generar resumen</button></div>
      {insight && <div><p>{clp(insight.ventas)} en {insight.ordenes} órdenes · {insight.periodo.map(v => v || 'N/D').join(' a ')}</p>
        <Mode mode={insight.modo}/>
        {insight.explicacion && <p className="narrative">{insight.explicacion}</p>}
        {insight.modo === 'respaldo' && <p>Resumen local disponible. Gemini no devolvió una explicación.</p>}
        {insight.categoria && <p>Categoría con más ventas · {insight.categoria.grupo} · {clp(insight.categoria.ventas)}</p>}
        <p>Variación entre los últimos meses disponibles · {insight.variacion == null ? 'N/D' : insight.variacion + '%'}</p>
        {insight.fuentes.length > 0 && <small>Ejecuciones · {insight.fuentes.join(', ')}</small>}
      </div>}</section><section className="card"><div className="section-heading"><h2>Informe ejecutivo</h2>{report && <Mode mode={report.modo}/>}</div>
        <p className="muted">Crea un borrador editable con métricas y fuentes del período.</p>
        <button disabled={busy} onClick={makeReport}>Generar informe ejecutivo</button>
        {report && <>
        <p>{clp(report.metricas.ventas)} en {report.metricas.ordenes} órdenes · Ticket medio {clp(report.metricas.ticket)}</p>
        <label>Borrador editable<textarea rows={7} value={draft} onChange={e => setDraft(e.target.value)}/></label>
        <div className="actions"><button disabled={!draft.trim()} onClick={exportExecutiveReport}>Descargar informe</button>
          <button className="subtle" onClick={() => openDetail(report.filtros)}>Abrir detalle</button></div>
      </>}</section></div></>}
    {page === '/chat' && <>{filterBar}<div className="assistant-grid"><section className="card chat-surface">{chatView(filters, false)}</section>
      <section className="card prompt-library"><h2><Sparkles size={18}/> Preguntas de ejemplo</h2>{promptContent}</section></div></>}
    {page === '/reportes' && <>{filterBar}<div className="actions">
      {['Resumen','Detalle','Región','Producto'].map(value => <button aria-pressed={value === tab} key={value} onClick={() => setTab(value)}>{value}</button>)}
      <a className="button" href={apiRoot + '/reports/xlsx?' + query}>Excel</a>
      <a className="button" href={apiRoot + '/reports/pdf?' + query}>PDF</a></div>
      {tab === 'Resumen' && <>{metricsCards}{metrics?.ordenes > 0 && <div className="columns">
        <Trend rows={metrics.meses}/><Share title="Participación por región" rows={metrics.regiones}/>
      </div>}</>}
      {tab === 'Región' && metrics && <Groups title="Por región" rows={metrics.regiones}/>}
      {tab === 'Producto' && metrics && <Groups title="Por producto" rows={metrics.productos}/>}
      {tab === 'Detalle' && <section className="card"><Table columns={['Orden','Línea','Fecha','Producto','Categoría','Región','Cantidad','Venta']}
        rows={detail.map(row => [row.sale,row.line,row.day,row.product,row.category,row.region,row.quantity,clp(row.net)])}/>
        <div className="actions"><button disabled={reportPage === 1} onClick={() => setReportPage(reportPage-1)}>Anterior</button>
          <span>Página {reportPage}</span><button disabled={detail.length < 20} onClick={() => setReportPage(reportPage+1)}>Siguiente</button></div>
      </section>}</>}
    {page === '/programaciones' && <section className="card"><h2>Programaciones</h2>{editor ? <>
      <form onSubmit={e => { e.preventDefault(); void action(async () => {
        const {id,...body} = schedule
        await api('/schedules' + (id ? '/' + id : ''), id ? 'PATCH' : 'POST', body)
        setSchedule({id:'',run:'',frequency:'diaria',active:true}); refresh()
      }) }}><div className="mapping">
        <label>Ejecución publicada<select required value={schedule.run} onChange={e => setSchedule({...schedule,run:e.target.value})}>
          <option value="">Seleccionar</option>{runs.filter(row => row.aceptadas > 0).map(row =>
            <option key={row.id} value={row.id}>{row.hoja} · {dateTime(row.fecha)}</option>)}</select></label>
        <label>Frecuencia<select value={schedule.frequency} onChange={e => setSchedule({...schedule,frequency:e.target.value})}>
          <option>diaria</option><option>semanal</option><option>mensual</option></select></label>
        <label className="check"><input type="checkbox" checked={schedule.active} onChange={e => setSchedule({...schedule,active:e.target.checked})}/> Activa</label>
      </div><button disabled={busy}>Guardar programación</button></form>
      <div className="table"><table className="schedule-table"><thead><tr><th scope="col">Flujo</th><th scope="col">Frecuencia</th>
        <th scope="col">Próxima ejecución</th><th scope="col">Estado</th><th scope="col">Acciones</th></tr></thead>
        <tbody>{schedules.map(row => <tr key={row.id}><td><strong>{runs.find(run => run.id === row.run)?.hoja || 'Ventas'}</strong>
        {row.last_result && <p>{row.last_result}</p>}
        {row.historial.length > 0 && <details><summary>Historial</summary>
          <ul>{row.historial.map(event => <li key={event.executed}>{dateTime(event.executed)} · {event.result}</li>)}</ul>
        </details>}</td><td>{row.frequency}</td><td>{row.active ? dateTime(row.next_run) : '—'}</td>
        <td><span className={'pipeline-state ' + (row.active ? 'state-done' : '')}>{row.active ? 'Activa' : 'Pausada'}</span></td><td>
        <div className="actions"><button onClick={() => setSchedule({
          id:row.id,run:row.run,frequency:row.frequency,active:row.active
        })}>Editar</button>
          <button disabled={busy} onClick={() => action(async () => { await api('/schedules/' + row.id,'DELETE'); refresh() })}>Eliminar</button></div>
      </td></tr>)}{!schedules.length && <tr><td colSpan={5}>Aún no hay programaciones.</td></tr>}</tbody></table></div></> : <p>Disponible para operadores y administradores.</p>}</section>}
    {page === '/configuracion' && <><div className="segmented" aria-label="Secciones de configuración">
      {['General','Reglas ETL','IA generativa', ...(user.role === 'administrador' ? ['Usuarios','Auditoría'] : [])].map(value =>
        <button key={value} aria-pressed={configTab === value} onClick={() => setConfigTab(value)}>{value}</button>)}
    </div>{configTab === 'General' && <section className="card"><h2>Preferencias de la demo</h2>
      <dl><dt>Idioma</dt><dd>Español (Chile)</dd><dt>Moneda</dt><dd>CLP sin IVA</dd>
        <dt>Zona horaria</dt><dd>America/Santiago</dd></dl></section>}
      {configTab === 'Reglas ETL' && <section className="card"><h2>Reglas de validación</h2><ul>
        <li>Los archivos Excel deben incluir las siete columnas obligatorias del esquema de ventas.</li>
        <li>El filtro de estados admite ventas completadas o pagadas cuando la columna está presente.</li>
        <li>La clave de venta y línea se comprueba antes de publicar.</li></ul></section>}
      {configTab === 'IA generativa' && <section className="card insight-card"><h2><Sparkles size={18}/> Proveedor de IA</h2>
        <p>{aiMode === 'gemini' ? 'Gemini está configurado para esta instancia.' :
          aiMode === 'simulado' ? 'Esta instancia ofrece respuestas locales.' : aiMode ? 'Estado no disponible' : 'Consultando…'}</p>
        <p>El chat indica el modo de cada respuesta y conserva el enlace a sus cifras o documentos.</p></section>}
      {configTab === 'Usuarios' && user.role === 'administrador' && <section className="card"><h2>Usuarios</h2>
        <Table columns={['Correo','Rol']} rows={users.map(row => [row.email,row.role])}/>
        <form onSubmit={e => { e.preventDefault(); const form = e.currentTarget
          const values = Object.fromEntries(new FormData(form))
          void action(async () => { await api('/users','POST',values); form.reset(); refresh() })
        }}><div className="mapping"><label>Correo<input name="email" type="email" required/></label>
          <label>Contraseña<input name="password" type="password" minLength={12} required autoComplete="new-password"/></label>
          <label>Rol<select name="role"><option>analista</option><option>operador</option><option>administrador</option></select></label>
        </div><button disabled={busy}>Crear usuario</button></form></section>}
      {configTab === 'Auditoría' && user.role === 'administrador' && <section className="card"><h2>Auditoría reciente</h2>
        <Table columns={['Fecha','Usuario','Acción']} rows={auditEvents.map(row =>
          [dateTime(row.created),row.email,row.action])}/>
      </section>}</>}
    <CopilotDialog open={copilot} onClose={() => setCopilot(false)}>
      {messages}
      {busy && <p role="status" className="muted">Consultando la evidencia…</p>}
      {explanation && <Editorial value={explanation}>
        <p>{clp(explanation.comparacion.actual.ventas)} en el mes analizado · {clp(explanation.comparacion.anterior.ventas)} en la base</p>
        {explanation.comparacion.regiones.length > 0 && <Table columns={['Región', 'Aporte al cambio']}
          rows={explanation.comparacion.regiones.slice(0, 5).map(row => [row.grupo, clp(row.cambio)])}/>}
        <div className="actions"><button className="subtle" onClick={() => openDetail(explanation.comparacion.actual.filtros)}>Abrir detalle</button>
          <button className="subtle" onClick={() => openDetail(explanation.comparacion.anterior.filtros)}>Detalle de la base</button>
          <button className="subtle" onClick={() => setCopilot(false)}>Ver gráfico</button></div>
      </Editorial>}
      {chatView(copilotFilters, true)}
    </CopilotDialog>
  </main></div>
}

createRoot(document.getElementById('root')!).render(<App/>)

