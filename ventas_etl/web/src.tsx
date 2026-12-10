import React, {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'

const apiRoot = '/api/v1'
const pages = [['/', 'Inicio'], ['/etl', 'ETL de ventas'], ['/analisis', 'Análisis con IA'],
  ['/chat', 'Chatbot'], ['/reportes', 'Reportes'], ['/programaciones', 'Programaciones'],
  ['/configuracion', 'Configuración']]
const moduleIcons = ['⌂', '▤', '✦', '◫', '▥', '▦', '⚙']
const prompts = ['¿Cuánto se vendió por región?', '¿Cómo se distribuyen las ventas por categoría?',
  '¿Cuál fue el ticket promedio?']
const campos = ['id_venta', 'fecha', 'id_producto', 'categoria', 'region', 'cantidad',
  'precio_unitario_clp', 'id_linea', 'descuento_clp', 'estado']
const clp = (value: number) => new Intl.NumberFormat('es-CL', {
  style: 'currency', currency: 'CLP', maximumFractionDigits: 0
}).format(value)
const dateTime = (value: string) => new Date(value).toLocaleString('es-CL', {timeZone: 'America/Santiago'})
const emptyFilters = {desde: '', hasta: '', region: '', categoria: ''}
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
      ctx.strokeStyle = '#7540d9'
      ctx.fillStyle = '#7540d9'
      ctx.lineWidth = 4
      const points = rows.map((row, index) =>
        [rows.length === 1 ? 320 : 24 + index * 592 / (rows.length - 1), 186 - 160 * Number(row.ventas) / max])
      ctx.beginPath()
      points.forEach(([x,y], index) => index ? ctx.lineTo(x,y) : ctx.moveTo(x,y))
      ctx.stroke()
      points.forEach(([x,y]) => {
        ctx.beginPath()
        ctx.arc(x, y, 5, 0, 2 * Math.PI)
        ctx.fill()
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
    </div>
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
  const [reportPage, setReportPage] = useState(1)
  const [upload, setUpload] = useState<any>(null)
  const [sheet, setSheet] = useState('')
  const [preview, setPreview] = useState<any>(null)
  const [previewPage, setPreviewPage] = useState(1)
  const [mapping, setMapping] = useState<Record<string,string>>({})
  const [result, setResult] = useState<any>(null)
  const [runs, setRuns] = useState<any[]>([])
  const [insight, setInsight] = useState<any>(null)
  const [aiMode, setAiMode] = useState('')
  const [question, setQuestion] = useState('')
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
  const query = new URLSearchParams(Object.entries(filters).filter(([,value]) => value)).toString()
  const activeFilters = Object.fromEntries(Object.entries(filters).filter(([,value]) => value))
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
      if (page === '/chat') {
        const rows = await api('/chat/sessions')
        if (current) setChats(rows)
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
  useEffect(() => {
    if (page !== '/reportes' || tab !== 'Detalle' || !user) return
    let current = true
    api('/reports/detail?' + query + '&page=' + reportPage)
      .then(rows => { if (current) setDetail(rows) })
      .catch(reason => { if (current) setError(reason.message) })
    return () => { current = false }
  }, [page, tab, reportPage, query, user])
  useEffect(() => {
    if (!upload || !sheet || page !== '/etl' || !user) return
    let current = true
    api('/uploads/' + upload.id + '/preview?' + new URLSearchParams({hoja: sheet, pagina: String(previewPage)}))
      .then(value => { if (current) setPreview(value) })
      .catch(reason => { if (current) setError(reason.message) })
    return () => { current = false }
  }, [upload, sheet, previewPage, page, user])

  function changeSheet(value: string) {
    setSheet(value); setMapping({}); setPreview(null); setPreviewPage(1); setResult(null)
  }
  function acceptFile(file?: File) {
    if (!file) return
    const body = new FormData()
    body.append('file', file)
    void action(async () => {
      const loaded = await api('/uploads', 'POST', body)
      setUpload(loaded)
      changeSheet(loaded.hojas[0])
      setNotice('Excel cargado. Revisa el mapeo y valida la hoja.')
    })
  }
  function run(publish: boolean) {
    void action(async () => {
      const data = await api('/etl/' + (publish ? 'runs' : 'validate'), 'POST', {
        upload: upload.id, hoja: sheet, mapeo: mapping
      })
      setResult(data)
      if (publish) {
        setNotice(data.reutilizada ? 'Esta carga ya se publicó. Se recuperó la ejecución anterior.' : 'Ejecución registrada.')
        refresh()
      }
    })
  }
  function changeFilter(name: keyof typeof filters, value: string) {
    setFilters({...filters, [name]: value}); setReportPage(1); setInsight(null); setError('')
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

  if (user === undefined) return <main><p role="status">Consultando sesión…</p></main>
  if (!user) return <main className="login"><form className="card" onSubmit={login}>
    <p className="brand">VentasETL <span>AI</span></p><h1>Inicia sesión</h1>{messages}
    <label>Correo<input required name="email" type="email" autoComplete="username"/></label>
    <label>Contraseña<input required name="password" type="password" autoComplete="current-password"/></label>
    <button disabled={busy}>Ingresar</button>
  </form></main>

  return <div className="layout"><aside>
    <p className="brand">VentasETL <span>AI</span></p>
    <nav aria-label="Módulos">{pages.map(([path,label], index) => <a key={path} href={path}
      aria-current={page === path ? 'page' : undefined} onClick={event => navigate(event,path)}>
      <span aria-hidden="true">{moduleIcons[index]}</span>{label}</a>)}</nav>
    <div className="account"><strong>{user.role}</strong><small>{user.email}</small>
      <button onClick={() => action(async () => {
        await api('/auth/logout','POST'); updateUser(null); setUpload(null); setResult(null);
        setMetrics(null); setOptions(null); setChats([]); setRuns([]); setInsight(null);
        setPreview(null); setDetail([]); setSchedules([]); setUsers([]); setAuditEvents([]); setFilters(emptyFilters);
      })}>Cerrar sesión</button></div>
  </aside><main>
    <header><h1>{pages.find(([path]) => path === page)?.[1]}</h1><span>CLP · Chile</span></header>
    {messages}
    {page === '/' && <>{filterBar}{metricsCards}
      {metrics && !metrics.ordenes && <section className="card"><h2>Sin ventas para estos filtros</h2>
        {editor && <a className="button" href="/etl" onClick={e => navigate(e,'/etl')}>Cargar Excel</a>}</section>}
      {metrics?.ordenes > 0 && <div className="columns"><Trend rows={metrics.meses}/>
        <Share title="Ventas por categoría" rows={metrics.categorias}/>
        <section className="card accent"><h2>Análisis con IA</h2>
          <a href="/analisis" onClick={e => navigate(e,'/analisis')}>Consultar hallazgos de ventas →</a>
        </section></div>}
      {metrics?.ultima_ejecucion && <p>Última ejecución · {dateTime(metrics.ultima_ejecucion.created)} ·
        <a href="/etl" onClick={e => navigate(e,'/etl')}> Ver historial</a></p>}</>}
    {page === '/etl' && <>
      <section className="card"><h2>Flujo de ventas</h2><ol className="flow">
        {['Excel', 'Extracción', 'Transformación', 'Validación', 'Carga'].map(step => <li key={step}>{step}</li>)}
      </ol></section>
      {editor && <section className="card">
        <h2>Cargar Excel</h2>
        <label className="drop" onDragOver={e => e.preventDefault()} onDrop={e => {
          e.preventDefault(); if (!busy) acceptFile(e.dataTransfer.files[0])
        }}>Arrastra un Excel o selecciona un archivo
          <input type="file" accept=".xlsx,.xls" disabled={busy} onChange={e => acceptFile(e.target.files?.[0])}/></label>
        {upload && <><p>{upload.nombre} · {Math.ceil(upload.bytes / 1024)} KB</p>
          <label>Hoja<select value={sheet} onChange={e => changeSheet(e.target.value)}>
            {upload.hojas.map(value => <option key={value}>{value}</option>)}</select></label></>}
        {preview && <><h3>Vista previa</h3><Table columns={preview.columnas} rows={preview.filas}/>
          <div className="actions"><button disabled={previewPage === 1} onClick={() => setPreviewPage(previewPage - 1)}>Anterior</button>
            <span>Página {previewPage}</span>
            <button disabled={previewPage * 20 >= preview.total} onClick={() => setPreviewPage(previewPage + 1)}>Siguiente</button></div>
          <h3>Mapeo de columnas</h3><div className="mapping">{campos.map((field,index) =>
            <label key={field}>{field}{index < 7 && ' *'}<select value={mapping[field] ?? (preview.columnas.includes(field) ? field : '')}
              onChange={e => { setMapping({...mapping,[field]:e.target.value}); setResult(null) }}>
              <option value="">Seleccionar</option>{[...new Set<string>(preview.columnas)].filter(Boolean).map(value =>
                <option key={value}>{value}</option>)}</select></label>)}</div>
          <div className="actions"><button disabled={busy} onClick={() => run(false)}>Validar</button>
            <button disabled={busy || !result || Boolean(result.id)} onClick={() => run(true)}>Publicar ventas</button></div>
        </>}
        {result && <div role="status"><p>{result.aceptadas} aceptadas · {result.rechazadas} rechazadas</p>
          {result.errores?.length > 0 && <Table columns={['Fila','Motivo']} rows={result.errores.map(row => [row.fila,row.motivo])}/>}</div>}
      </section>}
      <section className="card"><h2>Historial de ejecuciones</h2>
        {runs.length ? <ul className="history">{runs.map(row => <li key={row.id}>
          <strong>{row.hoja}</strong> · {dateTime(row.fecha)} · {row.aceptadas} aceptadas · {row.rechazadas} rechazadas
          {editor && row.rechazadas > 0 && <a href={apiRoot + '/etl/runs/' + row.id + '/errores'}> Descargar errores</a>}
        </li>)}</ul> : <p>Aún no hay ejecuciones.</p>}</section>
    </>}
    {page === '/analisis' && <>{filterBar}<section className="card"><h2>Hallazgos de ventas</h2>
      <button disabled={busy} onClick={() => action(async () => setInsight(await api('/ai/insights','POST',activeFilters)))}>Generar resumen</button>
      {insight && <div><p>{clp(insight.ventas)} en {insight.ordenes} órdenes · {insight.periodo.map(v => v || 'N/D').join(' a ')}</p>
        {insight.explicacion && <p className="narrative">{insight.explicacion}</p>}
        {insight.modo === 'respaldo' && <p>Resumen local disponible. Gemini no devolvió una explicación.</p>}
        {insight.categoria && <p>Categoría con más ventas · {insight.categoria.grupo} · {clp(insight.categoria.ventas)}</p>}
        <p>Variación entre los últimos meses disponibles · {insight.variacion == null ? 'N/D' : insight.variacion + '%'}</p>
        {insight.fuentes.length > 0 && <small>Ejecuciones · {insight.fuentes.join(', ')}</small>}
      </div>}</section>{metrics?.ordenes > 0 && <Groups title="Ventas por categoría" rows={metrics.categorias}/>}</>}
    {page === '/chat' && <>{filterBar}<div className="chat-layout"><div>
      <section className="card"><h2>Consulta de ventas</h2>
      <form onSubmit={e => { e.preventDefault(); void action(async () => {
        await api('/chat/sessions','POST',{pregunta: question, filtros: activeFilters}); setQuestion(''); refresh()
      }) }}><label>Pregunta<input required value={question} maxLength={600}
        placeholder="¿Cuánto se vendió por región?" onChange={e => setQuestion(e.target.value)}/></label>
      <button disabled={busy}>Consultar</button></form></section>
      {chats.map(row => <section className="card" key={row.id}><h2 className="chat-question">{row.question}</h2>
        <p className="narrative">{row.answer.mensaje}</p>
        {row.answer.modo === 'respaldo' && <p>Respuesta local disponible. Gemini no devolvió una explicación.</p>}
        {row.answer.ventas !== null && <p>{clp(row.answer.ventas)} · {row.answer.ordenes} órdenes ·
          {row.answer.desde || 'N/D'} a {row.answer.hasta || 'N/D'}</p>}
        {row.answer.desglose.length > 0 && <Table columns={['Grupo','Ventas']} rows={row.answer.desglose.map(item => [item.grupo,clp(item.ventas)])}/>}
        {row.answer.fuentes.length > 0 && <p><small>Ejecuciones · {row.answer.fuentes.join(', ')}</small></p>}
        <button disabled={busy} onClick={() => action(async () => { await api('/chat/sessions/' + row.id,'DELETE'); refresh() })}>Borrar consulta</button>
      </section>)}</div><section className="card accent"><h2>Puedes preguntarme</h2>
        <div className="suggestions">{prompts.map(prompt =>
          <button type="button" key={prompt} onClick={() => setQuestion(prompt)}>{prompt}</button>
        )}</div></section></div></>}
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
      <ul className="history">{schedules.map(row => <li key={row.id}>
        <strong>{row.frequency}</strong> · {row.active ? dateTime(row.next_run) : 'Pausada'}
        {row.last_result && <p>{row.last_result}</p>}
        {row.historial.length > 0 && <details><summary>Historial</summary>
          <ul>{row.historial.map(event => <li key={event.executed}>{dateTime(event.executed)} · {event.result}</li>)}</ul>
        </details>}
        <div className="actions"><button onClick={() => setSchedule({
          id:row.id,run:row.run,frequency:row.frequency,active:row.active
        })}>Editar</button>
          <button disabled={busy} onClick={() => action(async () => { await api('/schedules/' + row.id,'DELETE'); refresh() })}>Eliminar</button></div>
      </li>)}</ul></> : <p>Disponible para operadores y administradores.</p>}</section>}
    {page === '/configuracion' && <><section className="card"><h2>Preferencias de la demo</h2>
      <dl><dt>Idioma</dt><dd>Español (Chile)</dd><dt>Moneda</dt><dd>CLP sin IVA</dd>
        <dt>Zona horaria</dt><dd>America/Santiago</dd><dt>IA</dt><dd>{aiMode === 'gemini' ? 'Gemini habilitado' :
          aiMode === 'simulado' ? 'Respuestas locales' : aiMode ? 'Estado no disponible' : 'Consultando…'}</dd></dl></section>
      {user.role === 'administrador' && <section className="card"><h2>Usuarios</h2>
        <Table columns={['Correo','Rol']} rows={users.map(row => [row.email,row.role])}/>
        <form onSubmit={e => { e.preventDefault(); const form = e.currentTarget
          const values = Object.fromEntries(new FormData(form))
          void action(async () => { await api('/users','POST',values); form.reset(); refresh() })
        }}><div className="mapping"><label>Correo<input name="email" type="email" required/></label>
          <label>Contraseña<input name="password" type="password" minLength={12} required autoComplete="new-password"/></label>
          <label>Rol<select name="role"><option>analista</option><option>operador</option><option>administrador</option></select></label>
        </div><button disabled={busy}>Crear usuario</button></form></section>}
      {user.role === 'administrador' && <section className="card"><h2>Auditoría reciente</h2>
        <Table columns={['Fecha','Usuario','Acción']} rows={auditEvents.map(row =>
          [dateTime(row.created),row.email,row.action])}/>
      </section>}</>}
  </main></div>
}

createRoot(document.getElementById('root')!).render(<App/>)

