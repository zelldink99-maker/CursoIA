import React from 'react'
import {Check, ChevronRight, CircleAlert, Database, FileSpreadsheet, LoaderCircle, ScanLine, ShieldCheck, SlidersHorizontal} from 'lucide-react'

export type Flow = {step: number, status: 'idle' | 'running' | 'waiting' | 'done' | 'error', note: string}
export const emptyFlow: Flow = {step: 0, status: 'idle', note: 'Selecciona un archivo Excel para iniciar.'}

const steps = [
  ['Fuente de datos', 'Libro Excel', FileSpreadsheet],
  ['Extracción', 'Hoja y vista previa', ScanLine],
  ['Transformación', 'Mapeo de columnas', SlidersHorizontal],
  ['Validación', 'Filas válidas y rechazos', ShieldCheck],
  ['Carga', 'Publicación de ventas', Database],
] as const

const aliases = {
  id_venta: ['Pedido', 'Orden'], fecha: ['Día', 'Fecha de venta'], id_producto: ['Producto', 'SKU'],
  categoria: ['Familia'], region: ['Zona'], cantidad: ['Unidades'], precio_unitario_clp: ['Precio CLP'],
  id_linea: ['Línea'], descuento_clp: ['Descuento CLP'], estado: ['Estado de venta'],
}

const key = (s: string) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().replace(/[^a-z0-9]/g, '')

export function suggestMapping(columns: string[]) {
  const used = new Set<string>()
  return Object.fromEntries(Object.entries(aliases).flatMap(([field, options]) => {
    const accepted = [field, ...options].map(key)
    const column = accepted.map(alias => columns.filter(header => key(header) === alias))
      .find(matches => matches.length === 1 && !used.has(matches[0]))?.[0]
    if (!column) return []
    used.add(column)
    return [[field, column]]
  }))
}

export async function showStage<T>(operation: () => Promise<T>): Promise<T> {
  const start = performance.now()
  try { return await operation() }
  finally {
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      const remaining = 260 - (performance.now() - start)
      if (remaining > 0) await new Promise(resolve => setTimeout(resolve, remaining))
    }
  }
}

export function EtlFlow({flow, filename, rows, result, onPublish, busy}: {
  flow: Flow, filename?: string, rows?: number, result?: {aceptadas: number, rechazadas: number},
  onPublish?: () => void, busy: boolean,
}) {
  const statusText = {idle:'Sin archivo', running:'En curso', waiting:'Requiere revisión',
    done:result?.aceptadas ? 'Publicado' : 'Registrado sin ventas', error:'Revisa el proceso'}
  const progress = flow.status === 'done' ? 5 : flow.step
  return <section className="card pipeline" aria-labelledby="pipeline-title">
    <div className="section-heading"><div><h2 id="pipeline-title">Flujo de ventas</h2><p className="muted">Del Excel a las ventas publicadas</p></div>
      <div className="pipeline-actions"><span className={`pipeline-state state-${flow.status}`}>{statusText[flow.status]}</span>
        {onPublish && <button disabled={busy} onClick={onPublish}>Publicar ventas</button>}</div></div>
    <progress className="pipeline-progress" value={progress} max={steps.length} aria-label="Etapas completadas"/>
    <ol className="pipeline-steps" aria-label="Etapas de ETL">
      {steps.map(([title, description, Icon], index) => {
        const done = index < flow.step || flow.status === 'done'
        const current = flow.status !== 'idle' && !done && index === flow.step
        const status = done ? 'Completada' : current ? statusText[flow.status] : 'Por iniciar'
        const subtitle = index === 0 && filename ? filename : index === 1 && rows !== undefined ? `${rows} filas leídas`
          : index === 3 && result ? `${result.aceptadas} válidas · ${result.rechazadas} rechazos` : description
        return <li key={title} className={`pipeline-step ${done ? 'step-done' : current ? `step-current step-${flow.status}` : ''}`}
          aria-current={current ? 'step' : undefined}>
          <div className="step-top"><span className="step-icon"><Icon size={20} aria-hidden="true"/></span>
            {done ? <Check size={16} className="step-check" aria-hidden="true"/>
              : current && flow.status === 'running' ? <LoaderCircle size={17} className="step-spinner" aria-hidden="true"/>
              : current && flow.status === 'error' ? <CircleAlert size={16} aria-hidden="true"/> : null}</div>
          <strong>{title}</strong><small title={subtitle}>{subtitle}</small>
          <span className="sr-only">{status}</span>
          {index < steps.length - 1 && <ChevronRight className="step-arrow" size={16} aria-hidden="true"/>}
        </li>
      })}
    </ol>
    <p className="pipeline-note" role="status">{flow.note}</p>
  </section>
}
