import React, {useEffect, useRef} from 'react'
import {Banknote, ChartNoAxesCombined, Receipt, ShoppingBag, Sparkles} from 'lucide-react'

export type Filters = {desde: string, hasta: string, region: string, categoria: string}
export type Period = {filtros: Filters, ventas: number, ordenes: number, ticket: number, serie: number[], fuentes: string[]}
export type Contribution = {grupo: string, actual: number, anterior: number, cambio: number}
export type Comparison = {actual: Period, anterior: Period, regiones: Contribution[], categorias: Contribution[],
  participacion_categorias: {grupo: string, ventas: number}[]}
export type Narrative = {resumen: string, hallazgos: string[], sugerencias: string[], modo: string, trace_id: string}
export const clp = (value: number) => new Intl.NumberFormat('es-CL', {
  style: 'currency', currency: 'CLP', maximumFractionDigits: 0,
}).format(value)
const percent = new Intl.NumberFormat('es-CL', {style: 'percent', signDisplay: 'exceptZero', maximumFractionDigits: 1})
const dateLabel = (value: string) => new Date(`${value}T12:00:00`).toLocaleDateString('es-CL', {month: 'short', year: 'numeric'})
const signed = (value: number) => `${value > 0 ? '+' : ''}${clp(value)}`
const modes: Record<string, string> = {
  gemini: 'Generado por Gemini', respaldo: 'Respaldo local', simulado: 'Análisis local',
  documental: 'Fuente documental', sin_evidencia: 'Sin evidencia documental',
}

export function Mode({mode}: {mode: string}) {
  return <span className={'source-mode mode-' + mode}>{modes[mode] || 'Resultado'}</span>
}

export function Editorial({value, children}: {value: Narrative, children?: React.ReactNode}) {
  return <article className="editorial">
    <Mode mode={value.modo}/><p className="narrative">{value.resumen}</p>
    {value.hallazgos.length > 0 && <><h3>Hallazgos</h3><ul>{value.hallazgos.map((item, index) => <li key={index}>{item}</li>)}</ul></>}
    {value.sugerencias.length > 0 && <><h3>Qué revisar</h3><ul>{value.sugerencias.map((item, index) => <li key={index}>{item}</li>)}</ul></>}
    {children}
    {value.trace_id && <details className="trace"><summary>Traza de la respuesta</summary><code>{value.trace_id}</code></details>}
  </article>
}

export function ComparisonDashboard({value, dimension, onDimension, onDetail, onExplain, busy, children}: {
  value: Comparison, dimension: 'regiones' | 'categorias', onDimension: (d: 'regiones' | 'categorias') => void,
  onDetail: (filters: Filters) => void, onExplain: () => void, busy: boolean, children?: React.ReactNode,
}) {
  const {actual, anterior} = value
  const max = Math.max(1, ...actual.serie, ...anterior.serie)
  const currentLabel = dateLabel(actual.filtros.desde)
  const previousLabel = dateLabel(anterior.filtros.desde)
  const rows = value[dimension]
  const rankingMax = Math.max(1, ...rows.map(row => Math.abs(row.cambio)))
  const indicators = [
    {label: 'Ventas netas', key: 'ventas', format: clp, icon: Banknote},
    {label: 'Órdenes', key: 'ordenes', format: (n: number) => n.toLocaleString('es-CL'), icon: ShoppingBag},
    {label: 'Ticket promedio', key: 'ticket', format: clp, icon: Receipt},
  ] as const
  return <div className="comparison-dashboard">
    <div className="comparison-kpis">{indicators.map(({key,label,format,icon: Icon}) => <section className="card dashboard-kpi" key={key}>
      <span className="kpi-icon"><Icon size={20} aria-hidden="true"/></span><span className="muted">{label}</span><strong>{format(actual[key])}</strong>
      <div className={actual[key] < anterior[key] ? 'decline' : actual[key] > anterior[key] ? 'growth' : 'muted'}>
        {anterior[key] ? percent.format((actual[key] - anterior[key]) / anterior[key]) : 'Variación no calculable'}
      </div><small>Base {previousLabel} · {format(anterior[key])}</small>
    </section>)}<section className="card dashboard-kpi">
      <span className="kpi-icon"><ChartNoAxesCombined size={20} aria-hidden="true"/></span>
      <span className="muted">Variación de ventas</span><strong>{clp(actual.ventas - anterior.ventas)}</strong>
      <small>{currentLabel} frente a {previousLabel}</small>
    </section></div>
    {children}
    <div className="comparison-grid">
      <section className="card"><div className="section-heading"><div><h2>Ventas por día del mes</h2>
        <p className="muted">Selecciona un día para inspeccionar sus órdenes.</p></div>
        <button disabled={busy} onClick={onExplain}><Sparkles size={16} aria-hidden="true"/> Explicar cambio</button></div>
        <ul className="chart-legend"><li>{currentLabel}</li><li>{previousLabel}</li></ul>
        <div className="day-chart" aria-label="Ventas diarias comparadas">
          {Array.from({length: Math.max(actual.serie.length, anterior.serie.length)}, (_, i) =>
            <div className="day-column" key={i}><div className="bars">
              {[actual, anterior].map((period, index) => {
                const amount = period.serie[i]
                if (amount === undefined) return <span key={index} className="bar-gap"/>
                const day = `${period.filtros.desde.slice(0,7)}-${String(i + 1).padStart(2,'0')}`
                const label = `${i + 1} · ${dateLabel(period.filtros.desde)} · ${clp(amount)}`
                return <button key={index} className={index ? 'previous-bar' : 'current-bar'} title={label}
                  aria-label={label} onClick={() => onDetail({...period.filtros, desde: day, hasta: day})}>
                  <meter aria-hidden="true" min={0} max={max} value={amount}/></button>
              })}</div><small>{i + 1}</small></div>)}
        </div>
        <details><summary>Ver valores diarios</summary><div className="table"><table>
          <thead><tr><th scope="col">Día</th><th scope="col">{currentLabel}</th><th scope="col">{previousLabel}</th></tr></thead>
          <tbody>{Array.from({length: Math.max(actual.serie.length, anterior.serie.length)}, (_, i) => <tr key={i}>
            <th scope="row">{i + 1}</th><td>{actual.serie[i] === undefined ? '—' : clp(actual.serie[i])}</td>
            <td>{anterior.serie[i] === undefined ? '—' : clp(anterior.serie[i])}</td></tr>)}</tbody>
        </table></div></details>
      </section>
      <section className="card"><h2>Aporte al cambio</h2>
        <div className="segmented" aria-label="Agrupar el ranking">
          <button aria-pressed={dimension === 'regiones'} onClick={() => onDimension('regiones')}>Regiones</button>
          <button aria-pressed={dimension === 'categorias'} onClick={() => onDimension('categorias')}>Categorías</button>
        </div>
        {rows.length ? <ul className="ranking">{rows.map(row => <li key={row.grupo}><button className="rank-row"
          onClick={() => onDetail({...(!row.actual && row.anterior ? anterior : actual).filtros,
            [dimension === 'regiones' ? 'region' : 'categoria']: row.grupo})}>
          <span>{row.grupo}</span><strong className={row.cambio < 0 ? 'decline' : 'growth'}>{signed(row.cambio)}</strong>
          <meter min={0} max={rankingMax} value={Math.abs(row.cambio)} aria-hidden="true"/>
          <small>{clp(row.actual)} actual · {clp(row.anterior)} base</small></button></li>)}</ul>
          : <p className="muted">Sin ventas en los períodos seleccionados.</p>}
      </section>
    </div>
  </div>
}

export function CopilotDialog({open, onClose, children}: {open: boolean, onClose: () => void, children: React.ReactNode}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const element = dialog.current
    if (!element) return
    if (open && !element.open) element.showModal()
    if (!open && element.open) element.close()
  }, [open])
  return <dialog ref={dialog} className="copilot-dialog" aria-labelledby="copilot-title" onCancel={onClose}>
    <div className="copilot-head"><div><p className="eyebrow">VentasETL</p><h2 id="copilot-title">Copiloto de análisis</h2></div>
      <button type="button" className="subtle" onClick={onClose}>Cerrar</button></div>
    <div className="copilot-body">{children}</div>
  </dialog>
}

export function downloadReport(text: string) {
  const url = URL.createObjectURL(new Blob([text], {type:'text/plain;charset=utf-8'}))
  const link = document.createElement('a')
  link.href = url
  link.download = 'informe-ejecutivo-ventas.txt'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
