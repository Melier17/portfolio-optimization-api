"use client";

import { useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  Activity, ArrowUpRight, BarChart3, Bell, CheckCircle2,
  CircleHelp, CloudUpload, FileSpreadsheet, LayoutDashboard,
  LoaderCircle, LockKeyhole, Menu, PieChart, RefreshCw, ShieldCheck,
  SlidersHorizontal, Sparkles, UserRound, Wallet, X,
} from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type OptimizationResult = {
  optimal_portfolio: Record<string, number>;
  expected_annual_return: number;
  annualized_volatility: number;
  risk_level: number;
  max_weight: number;
  observations: number;
};

const API_URL = (process.env.NEXT_PUBLIC_API_URL || "https://portfolio-optimization-api-gij7.onrender.com").replace(/\/$/, "");
const pct = (value: number) => `${(value * 100).toFixed(2)}%`;

function createSampleCsv() {
  const rows = ["date,ALFA,BETA,GAMMA,DELTA,OMEGA"];
  const start = new Date("2024-01-02T00:00:00Z");
  for (let i = 0; i < 260; i += 1) {
    const date = new Date(start);
    date.setUTCDate(start.getUTCDate() + i);
    const wave = (n: number) => Math.sin(i * n) * 0.004 + Math.cos(i * n * 0.37) * 0.002;
    const values = [
      0.00045 + wave(0.17),
      0.00030 + wave(0.11),
      0.00055 + wave(0.23),
      0.00020 + wave(0.08),
      0.00038 + wave(0.14),
    ];
    rows.push([date.toISOString().slice(0, 10), ...values.map((v) => v.toFixed(6))].join(","));
  }
  return new File([rows.join("\n")], "sample-daily-returns.csv", { type: "text/csv" });
}

export default function Dashboard() {
  const [file, setFile] = useState<File | null>(null);
  const [fileLabel, setFileLabel] = useState("");
  const [preview, setPreview] = useState<{ columns: string[]; rows: string[][]; observations: number; format: string } | null>(null);
  const [parsing, setParsing] = useState(false);
  const [risk, setRisk] = useState(15);
  const [cap, setCap] = useState(40);
  const [result, setResult] = useState<OptimizationResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const allocations = useMemo(() => result
    ? Object.entries(result.optimal_portfolio).sort((a, b) => b[1] - a[1])
    : [], [result]);

  async function runOptimization(selectedFile = file) {
    if (!selectedFile) {
      setError("Selecciona un archivo para comenzar.");
      return;
    }
    setLoading(true);
    setError("");
    setNotice("");
    setResult(null);
    const body = new FormData();
    body.append("file", selectedFile);
    body.append("risk_level", String(risk / 100));
    body.append("max_weight", String(cap / 100));
    try {
      const response = await fetch("/api/optimize-portfolio", { method: "POST", body });
      const responseText = await response.text();
      let payload: Record<string, unknown> = {};
      try {
        payload = responseText ? JSON.parse(responseText) as Record<string, unknown> : {};
      } catch {
        throw new Error("La API devolvió una respuesta inesperada. Inténtalo nuevamente.");
      }
      if (!response.ok) {
        const detail = typeof payload.detail === "string" ? payload.detail : "No fue posible optimizar el portafolio.";
        throw new Error(detail);
      }
      if (!payload.optimal_portfolio || typeof payload.expected_annual_return !== "number" || typeof payload.annualized_volatility !== "number") {
        throw new Error("La respuesta de la API no contiene los resultados esperados.");
      }
      setResult(payload as unknown as OptimizationResult);
      setNotice("Optimización completada por el servicio cuantitativo.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo conectar con la API. Inténtalo de nuevo.");
    } finally {
      setLoading(false);
    }
  }

  function resetForm() {
    setFile(null);
    setFileLabel("");
    setPreview(null);
    setRisk(15);
    setCap(40);
    setResult(null);
    setError("");
    setNotice("Configuración restablecida. Puedes cargar un nuevo CSV.");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function handleFileSelection(selected: File | undefined) {
    if (!selected) return;
    const extension = selected.name.toLowerCase().split(".").pop();
    if (!["csv", "xlsx", "pdf"].includes(extension || "")) {
      setFile(null); setFileLabel(""); setPreview(null);
      setError("Formato no admitido. Selecciona CSV, Excel (.xlsx) o PDF.");
      setNotice(""); return;
    }
    if (selected.size === 0 || selected.size > 5 * 1024 * 1024) {
      setFile(null); setFileLabel(""); setPreview(null);
      setError(selected.size === 0 ? "El archivo está vacío." : "El archivo supera el límite de 5 MB.");
      setNotice(""); return;
    }
    setParsing(true); setError(""); setNotice(""); setResult(null);
    const body = new FormData(); body.append("file", selected);
    try {
      const response = await fetch("/api/preview-upload", { method: "POST", body });
      const payload = await response.json() as { detail?: string; csv?: string; columns?: string[]; preview?: string[][]; observations?: number; sourceFormat?: string };
      if (!response.ok || !payload.csv || !payload.columns || !payload.preview) throw new Error(payload.detail || "No se pudo leer el contenido del archivo.");
      const normalized = new File([payload.csv], selected.name.replace(/\.[^.]+$/, ".csv"), { type: "text/csv" });
      setFile(normalized); setFileLabel(selected.name);
      setPreview({ columns: payload.columns, rows: payload.preview, observations: payload.observations || 0, format: payload.sourceFormat || extension!.toUpperCase() });
      setNotice("Archivo leído. Revisa la vista previa antes de ejecutar la optimización.");
    } catch (err) {
      setFile(null); setFileLabel(""); setPreview(null);
      setError(err instanceof Error ? err.message : "No fue posible leer el archivo.");
    } finally { setParsing(false); }
  }

  function loadDemo() {
    const demo = createSampleCsv();
    setFile(demo);
    setFileLabel(demo.name);
    setPreview({ columns: ["date", "ALFA", "BETA", "GAMMA", "DELTA", "OMEGA"], rows: [], observations: 260, format: "DEMO" });
    setResult(null);
    setError("");
    setNotice("Datos sintéticos de demostración cargados. No representan precios ni rendimientos reales.");
  }

  const analytics = useMemo(() => {
    if (!result) return null;
    const volatility = Math.max(result.annualized_volatility, 0);
    const riskLimit = Math.max(result.risk_level, 0);
    const concentration = allocations.reduce((sum, [, weight]) => sum + weight ** 2, 0);
    const effectiveAssets = concentration > 0 ? 1 / concentration : 0;
    const riskUsage = riskLimit > 0 ? (volatility / riskLimit) * 100 : 0;
    const returnVolatilityRatio = volatility > 0 ? result.expected_annual_return / volatility : null;
    return { concentration, effectiveAssets, riskUsage, returnVolatilityRatio };
  }, [result, allocations]);

  const donut = allocations.length
    ? `conic-gradient(${allocations.map(([ticker, weight], index) => {
        const colors = ["#5ee0b5", "#72a7ff", "#b59cff", "#f2c879", "#f28ca8", "#6ed4df"];
        const previous = allocations.slice(0, index).reduce((sum, item) => sum + item[1], 0);
        return `${colors[index % colors.length]} ${previous * 100}% ${(previous + weight) * 100}%`;
      }).join(", ")})`
    : "conic-gradient(#26364a 0% 100%)";

  return (
    <main className="app-shell">
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><Activity size={21} strokeWidth={2.5} /></div>
          <div><strong>AUREON</strong><span>PORTFOLIO INTELLIGENCE</span></div>
          <button className="mobile-close icon-button" onClick={() => setMobileOpen(false)} aria-label="Cerrar menú"><X size={18} /></button>
        </div>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="nav-list">
          <a className="nav-item active" href="#overview"><LayoutDashboard size={18} />Resumen general</a>
          <a className="nav-item" href="#optimizer"><SlidersHorizontal size={18} />Optimizador</a>
          <a className="nav-item" href="#allocation"><PieChart size={18} />Asignación</a>
          <a className="nav-item" href="#methodology"><BarChart3 size={18} />Metodología</a>
        </nav>
        <div className="sidebar-spacer" />
        <div className="security-card">
          <div className="security-icon"><ShieldCheck size={18} /></div>
          <strong>Procesamiento seguro</strong>
          <p>Los archivos se procesan para calcular la optimización y no se guardan como datos históricos.</p>
          <span><LockKeyhole size={12} /> CONEXIÓN HTTPS</span>
        </div>
        <Link href="/account" className="profile account-profile-link">
          <div className="avatar"><UserRound size={17} /></div><div><strong>Mi espacio</strong><span>Iniciar sesión o registrarse</span></div><ArrowUpRight size={15} />
        </Link>
      </aside>

      {mobileOpen && <button className="mobile-scrim" onClick={() => setMobileOpen(false)} aria-label="Cerrar menú" />}

      <section className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu icon-button" onClick={() => setMobileOpen(true)} aria-label="Abrir menú"><Menu size={20} /></button>
            <span className="breadcrumb">Workspace <span>/</span> <b>Resumen general</b></span>
          </div>
          <div className="topbar-actions"><span className="market-status"><i /> API REST</span><div className="notification-wrap"><button className="icon-button notification" aria-label="Abrir centro de actividad" aria-expanded={notificationsOpen} aria-controls="activity-panel" onClick={() => setNotificationsOpen((open) => !open)}><Bell size={18} /></button>{notificationsOpen && <div className="activity-panel" id="activity-panel" role="status"><div className="activity-panel-head"><strong>Centro de actividad</strong><button onClick={() => setNotificationsOpen(false)} aria-label="Cerrar notificaciones"><X size={15} /></button></div><p><i className="activity-dot" /> API REST configurada</p><p><i className={result ? "activity-dot" : "activity-dot muted"} /> {result ? "Última optimización completada" : "Aún no hay optimizaciones"}</p><p><i className={file ? "activity-dot" : "activity-dot muted"} /> {file ? "Archivo listo: " + file.name : "No hay archivos seleccionados"}</p><small>Estado en tiempo real de esta sesión.</small></div>}</div><div className="top-avatar" title="Sesión local de demostración">M</div></div>
        </header>

        <div className="content" id="overview">
          <div className="page-heading">
            <div><div className="eyebrow">CENTRO DE ANÁLISIS <span>•</span> CUANTITATIVO</div><h1>Tu portafolio, <em>optimizado.</em></h1><p>Convierte datos históricos en decisiones de asignación respaldadas por modelos cuantitativos.</p></div>
            <div className="date-chip" aria-label="Modelo activo: Markowitz"><Activity size={15} /> Modelo Markowitz activo</div>
          </div>

          <div className="hero-strip">
            <div className="hero-copy"><div className="hero-kicker"><Sparkles size={14} /> PORTFOLIO INTELLIGENCE</div><h2>El equilibrio entre<br /><span>riesgo y rendimiento.</span></h2><p>Encuentra una distribución de activos alineada con tus límites de riesgo y exposición.</p><a href="#optimizer">Comenzar optimización <ArrowUpRight size={16} /></a></div>
            <div className="hero-visual" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit orbit-three" /><div className="orbit-core"><Activity size={36} /></div><div className="float-label label-top">RISK <b>CONTROL</b></div><div className="float-label label-bottom">DATA <b>DRIVEN</b></div></div>
          </div>

          <div className="section-heading"><div><span className="eyebrow">MÉTRICAS CLAVE</span><h2>Vista de rendimiento</h2></div><span className="updated"><RefreshCw size={13} /> {result ? "Actualizado ahora" : "Esperando análisis"}</span></div>
          <div className="metric-grid">
            <article className="metric-card"><div className="metric-top"><span>Rendimiento esperado</span><span className="metric-icon green"><ArrowUpRight size={17} /></span></div><strong>{result ? pct(result.expected_annual_return) : "—"}</strong><small>{result ? "Estimación anualizada" : "Se calcula al optimizar"}</small><div className="metric-foot"><span className="dot-green" /> Modelo cuantitativo</div></article>
            <article className="metric-card"><div className="metric-top"><span>Volatilidad anual</span><span className="metric-icon blue"><Activity size={17} /></span></div><strong>{result ? pct(result.annualized_volatility) : "—"}</strong><small>{result ? `Límite: ${risk}%` : "Riesgo del portafolio"}</small><div className="metric-foot"><span className="dot-blue" /> Riesgo estimado</div></article>
            <article className="metric-card"><div className="metric-top"><span>Activos asignados</span><span className="metric-icon purple"><PieChart size={17} /></span></div><strong>{result ? allocations.length.toString().padStart(2, "0") : "—"}</strong><small>{result ? `${result.observations} observaciones` : "Activos en tu CSV"}</small><div className="metric-foot"><span className="dot-purple" /> Diversificación</div></article>
            <article className="metric-card"><div className="metric-top"><span>Tope por activo</span><span className="metric-icon amber"><Wallet size={17} /></span></div><strong>{cap}%</strong><small>Máxima exposición individual</small><div className="metric-foot"><span className="dot-amber" /> Límite configurable</div></article>
          </div>

          <div className="work-grid">
            <section className="panel optimizer-panel" id="optimizer">
              <div className="panel-heading"><div><span className="eyebrow">CONFIGURACIÓN</span><h2>Optimiza tu portafolio</h2></div><span className="step-pill">01 / 02</span></div>
              <label className="upload-zone" htmlFor="csv-upload"><input ref={fileInputRef} id="csv-upload" type="file" accept=".csv,.xlsx,.pdf,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/pdf" onChange={(event) => void handleFileSelection(event.target.files?.[0])} /><span className="upload-icon"><CloudUpload size={22} /></span><strong>{parsing ? "Leyendo archivo..." : file ? fileLabel : "Arrastra tu archivo aquí"}</strong><small>{parsing ? "Analizando estructura y contenido..." : file ? `${preview?.format || "CSV"} · ${preview?.observations || 0} observaciones detectadas` : "o haz clic para explorar tus archivos"}</small><span className="file-format"><FileSpreadsheet size={13} /> CSV · XLSX · PDF · Máximo 5 MB</span></label>
              {preview && <div className="file-preview" aria-live="polite"><div className="preview-heading"><strong>Vista previa del archivo</strong><span>{preview.columns.length} columnas · {preview.observations} filas</span></div><div className="preview-table-wrap"><table className="preview-table"><thead><tr>{preview.columns.map((column) => <th key={column}>{column}</th>)}</tr></thead><tbody>{preview.rows.map((row, index) => <tr key={index}>{preview.columns.map((column, cellIndex) => <td key={column}>{row[cellIndex] ?? "—"}</td>)}</tr>)}{preview.rows.length === 0 && <tr><td colSpan={preview.columns.length}>Datos sintéticos generados para la demostración.</td></tr>}</tbody></table></div><small>La validación cuantitativa completa se ejecutará antes de calcular el portafolio.</small></div>}
              <div className="sample-row"><span>¿No tienes datos a mano?</span><button onClick={loadDemo}>Usar datos de demostración <ArrowUpRight size={13} /></button></div>
              <div className="control-block"><div className="control-label"><div><strong>Nivel máximo de riesgo</strong><small>Volatilidad anual permitida</small></div><output>{risk}%</output></div><input className="range" type="range" min="5" max="50" step="1" value={risk} onChange={(event) => setRisk(Number(event.target.value))} style={{ "--range-progress": `${((risk - 5) / 45) * 100}%` } as React.CSSProperties} /><div className="range-scale"><span>Conservador · 5%</span><span>Agresivo · 50%</span></div></div>
              <div className="control-block"><div className="control-label"><div><strong>Límite por activo</strong><small>Exposición máxima individual</small></div><output>{cap}%</output></div><input className="range" type="range" min="10" max="100" step="5" value={cap} onChange={(event) => setCap(Number(event.target.value))} style={{ "--range-progress": `${((cap - 10) / 90) * 100}%` } as React.CSSProperties} /><div className="range-scale"><span>10% por activo</span><span>100% por activo</span></div></div>
              <div className="optimizer-actions"><button className="primary-button" onClick={() => runOptimization()} disabled={loading || parsing || !file}>{loading ? <><LoaderCircle className="spin" size={17} /> Calculando...</> : <><Sparkles size={17} /> Generar portafolio óptimo <ArrowUpRight size={17} /></>}</button><button className="reset-button" onClick={resetForm} disabled={loading || (!file && !result && !error && risk === 15 && cap === 40)}><RefreshCw size={14} /> Restablecer</button></div>
              {error && <div className="alert error"><CircleHelp size={16} />{error}</div>}
              {notice && <div className="alert success"><CheckCircle2 size={16} />{notice}</div>}
            </section>

            <section className="panel allocation-panel" id="allocation">
              <div className="panel-heading"><div><span className="eyebrow">RESULTADO DEL MODELO</span><h2>Asignación de activos</h2></div><span className="live-tag"><i /> {result ? "CALCULADO" : "EN ESPERA"}</span></div>
              {result ? <><div className="allocation-chart-wrap"><div className="donut" style={{ background: donut }}><div className="donut-center"><span>ACTIVOS</span><strong>{allocations.length}</strong><small>asignados</small></div></div><div className="legend">{allocations.slice(0, 5).map(([ticker, weight], index) => <div className="legend-item" key={ticker}><i className={`legend-dot color-${index % 6}`} /><span>{ticker}</span><b>{pct(weight)}</b></div>)}</div></div><div className="allocation-list">{allocations.map(([ticker, weight], index) => <div className="allocation-row" key={ticker}><span>{ticker}</span><div className="allocation-track"><i className={`bar-color-${index % 6}`} style={{ width: `${weight * 100}%` }} /></div><b>{pct(weight)}</b></div>)}</div><div className="bar-chart-section"><div className="bar-chart-heading"><strong>Peso por activo</strong><span>Distribución de la cartera · %</span></div><div className="allocation-bar-chart" role="img" aria-label="Gráfica de barras con el peso porcentual de cada activo"><ResponsiveContainer width="100%" height={230}><BarChart data={allocations.map(([ticker, weight]) => ({ ticker, weight: weight * 100 }))} margin={{ top: 10, right: 8, left: -18, bottom: 4 }}><CartesianGrid stroke="#26394b" strokeDasharray="3 3" vertical={false} /><XAxis dataKey="ticker" tick={{ fill: "#9aafc2", fontSize: 10 }} axisLine={{ stroke: "#34485b" }} tickLine={false} /><YAxis domain={[0, 100]} tickFormatter={(value: number) => `${value}%`} tick={{ fill: "#8196aa", fontSize: 9 }} axisLine={false} tickLine={false} /><Tooltip cursor={{ fill: "rgba(94,224,181,0.08)" }} contentStyle={{ backgroundColor: "#132235", border: "1px solid #30465b", borderRadius: 8, color: "#edf4fb", fontSize: 11 }} formatter={(value) => [`${Number(value).toFixed(2)}%`, "Peso"]} /><Bar dataKey="weight" name="Peso" fill="#5ee0b5" radius={[6, 6, 0, 0]} maxBarSize={48} /></BarChart></ResponsiveContainer></div></div></> : <div className="empty-result"><div className="empty-chart"><PieChart size={30} /></div><strong>Tu distribución aparecerá aquí</strong><p>Carga un CSV y ejecuta el optimizador para visualizar la asignación calculada por el modelo.</p><span><LockKeyhole size={13} /> RESULTADOS GENERADOS POR LA API</span></div>}
            </section>
          </div>

          <section className="risk-analytics" aria-labelledby="risk-analytics-title">
            <div className="risk-analytics-heading">
              <div><span className="eyebrow">LECTURA CUANTITATIVA</span><h2 id="risk-analytics-title">Riesgo y rendimiento</h2></div>
              <span className="risk-note">{result ? "Calculado con la cartera actual" : "Disponible después de optimizar"}</span>
            </div>
            {result && analytics ? <div className="risk-metric-grid">
              <article className="risk-metric-card">
                <div className="risk-metric-top"><span>Ratio rendimiento / volatilidad</span><span className="risk-symbol green">R/V</span></div>
                <strong>{analytics.returnVolatilityRatio === null ? "N/D" : analytics.returnVolatilityRatio.toFixed(2)}</strong>
                <p>Rendimiento esperado dividido por volatilidad anual. Supone tasa libre de riesgo del 0%.</p>
                <small>Indicador orientativo, no es un Sharpe oficial.</small>
              </article>
              <article className="risk-metric-card">
                <div className="risk-metric-top"><span>Activos efectivos</span><span className="risk-symbol blue">HHI</span></div>
                <strong>{analytics.effectiveAssets.toFixed(2)} <small>/ {allocations.length}</small></strong>
                <p>Equivalente de activos con pesos iguales según el índice de concentración.</p>
                <small>Índice HHI: {(analytics.concentration * 10000).toFixed(0)} puntos.</small>
              </article>
              <article className="risk-metric-card">
                <div className="risk-metric-top"><span>Uso del presupuesto de riesgo</span><span className="risk-symbol amber"><Activity size={15} /></span></div>
                <strong>{analytics.riskUsage.toFixed(1)}%</strong>
                <div className="risk-usage-track"><i style={{ width: `${Math.min(analytics.riskUsage, 100)}%` }} /></div>
                <p>{analytics.riskUsage <= 100 ? "La volatilidad estimada está dentro del límite configurado." : "La volatilidad estimada supera el límite configurado."}</p>
                <small>Límite: {pct(result.risk_level)} · Volatilidad: {pct(result.annualized_volatility)}</small>
              </article>
            </div> : <div className="risk-empty"><Activity size={18} /><span>Ejecuta una optimización para calcular estos indicadores.</span></div>}
            <p className="risk-disclaimer">Los indicadores se derivan de las estimaciones históricas y de los pesos calculados. No predicen resultados futuros.</p>
          </section>

          <div className="bottom-grid">
            <section className="panel methodology" id="methodology"><div className="method-icon"><BarChart3 size={19} /></div><div><span className="eyebrow">BAJO EL CAPÓ</span><h3>Optimización Markowitz</h3><p>Maximización del rendimiento esperado sujeta a un límite de volatilidad, inversión total, posiciones long-only y tope por activo. Anualización basada en 252 días bursátiles.</p></div><a href={`${API_URL}/docs`} target="_blank" rel="noreferrer">Ver API <ArrowUpRight size={14} /></a></section>
            <section className="disclaimer"><ShieldCheck size={17} /><div><strong>Transparencia ante todo</strong><p>Las métricas son estimaciones históricas del modelo, no garantías de resultados futuros ni recomendaciones de inversión.</p></div></section>
          </div>
          <footer><span>© 2026 AUREON · PORTFOLIO INTELLIGENCE</span><span>POWERED BY QUANTITATIVE ANALYTICS <span className="footer-dot">●</span></span></footer>
        </div>
      </section>
    </main>
  );
}
