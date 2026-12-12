"use client";

import { useMemo, useRef, useState } from "react";
import {
  Activity, ArrowUpRight, BarChart3, Bell, CheckCircle2,
  CircleHelp, CloudUpload, FileSpreadsheet, LayoutDashboard,
  LoaderCircle, LockKeyhole, Menu, PieChart, RefreshCw, ShieldCheck,
  SlidersHorizontal, Sparkles, Wallet, X,
} from "lucide-react";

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
      setError("Selecciona un archivo CSV para comenzar.");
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
    setRisk(15);
    setCap(40);
    setResult(null);
    setError("");
    setNotice("Configuración restablecida. Puedes cargar un nuevo CSV.");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function handleFileSelection(selected: File | undefined) {
    if (!selected) return;
    if (!selected.name.toLowerCase().endsWith(".csv")) {
      setFile(null);
      setError("El archivo debe tener extensión .csv.");
      setNotice("");
      return;
    }
    if (selected.size === 0 || selected.size > 5 * 1024 * 1024) {
      setFile(null);
      setError(selected.size === 0 ? "El archivo está vacío." : "El archivo supera el límite de 5 MB.");
      setNotice("");
      return;
    }
    setFile(selected);
    setResult(null);
    setError("");
    setNotice("Archivo CSV seleccionado. Ajusta los parámetros y ejecuta la optimización.");
  }

  function loadDemo() {
    const demo = createSampleCsv();
    setFile(demo);
    setResult(null);
    setError("");
    setNotice("Datos sintéticos de demostración cargados. No representan precios ni rendimientos reales.");
  }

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
        <div className="profile">
          <div className="avatar">M</div><div><strong>Mi espacio</strong><span>Cuenta de demostración</span></div><ChevronDown size={16} className="muted-icon" />
        </div>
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
              <label className="upload-zone" htmlFor="csv-upload"><input ref={fileInputRef} id="csv-upload" type="file" accept=".csv,text/csv" onChange={(event) => handleFileSelection(event.target.files?.[0])} /><span className="upload-icon"><CloudUpload size={22} /></span><strong>{file ? file.name : "Arrastra tu archivo CSV aquí"}</strong><small>{file ? `${(file.size / 1024).toFixed(1)} KB · Archivo seleccionado` : "o haz clic para explorar tus archivos"}</small><span className="file-format"><FileSpreadsheet size={13} /> CSV · Máximo 5 MB</span></label>
              <div className="sample-row"><span>¿No tienes datos a mano?</span><button onClick={loadDemo}>Usar datos de demostración <ArrowUpRight size={13} /></button></div>
              <div className="control-block"><div className="control-label"><div><strong>Nivel máximo de riesgo</strong><small>Volatilidad anual permitida</small></div><output>{risk}%</output></div><input className="range" type="range" min="5" max="50" step="1" value={risk} onChange={(event) => setRisk(Number(event.target.value))} style={{ "--range-progress": `${((risk - 5) / 45) * 100}%` } as React.CSSProperties} /><div className="range-scale"><span>Conservador · 5%</span><span>Agresivo · 50%</span></div></div>
              <div className="control-block"><div className="control-label"><div><strong>Límite por activo</strong><small>Exposición máxima individual</small></div><output>{cap}%</output></div><input className="range" type="range" min="10" max="100" step="5" value={cap} onChange={(event) => setCap(Number(event.target.value))} style={{ "--range-progress": `${((cap - 10) / 90) * 100}%` } as React.CSSProperties} /><div className="range-scale"><span>10% por activo</span><span>100% por activo</span></div></div>
              <div className="optimizer-actions"><button className="primary-button" onClick={() => runOptimization()} disabled={loading || !file}>{loading ? <><LoaderCircle className="spin" size={17} /> Calculando...</> : <><Sparkles size={17} /> Generar portafolio óptimo <ArrowUpRight size={17} /></>}</button><button className="reset-button" onClick={resetForm} disabled={loading || (!file && !result && !error && risk === 15 && cap === 40)}><RefreshCw size={14} /> Restablecer</button></div>
              {error && <div className="alert error"><CircleHelp size={16} />{error}</div>}
              {notice && <div className="alert success"><CheckCircle2 size={16} />{notice}</div>}
            </section>

            <section className="panel allocation-panel" id="allocation">
              <div className="panel-heading"><div><span className="eyebrow">RESULTADO DEL MODELO</span><h2>Asignación de activos</h2></div><span className="live-tag"><i /> {result ? "CALCULADO" : "EN ESPERA"}</span></div>
              {result ? <><div className="allocation-chart-wrap"><div className="donut" style={{ background: donut }}><div className="donut-center"><span>ACTIVOS</span><strong>{allocations.length}</strong><small>asignados</small></div></div><div className="legend">{allocations.slice(0, 5).map(([ticker, weight], index) => <div className="legend-item" key={ticker}><i className={`legend-dot color-${index % 6}`} /><span>{ticker}</span><b>{pct(weight)}</b></div>)}</div></div><div className="allocation-list">{allocations.map(([ticker, weight], index) => <div className="allocation-row" key={ticker}><span>{ticker}</span><div className="allocation-track"><i className={`bar-color-${index % 6}`} style={{ width: `${weight * 100}%` }} /></div><b>{pct(weight)}</b></div>)}</div></> : <div className="empty-result"><div className="empty-chart"><PieChart size={30} /></div><strong>Tu distribución aparecerá aquí</strong><p>Carga un CSV y ejecuta el optimizador para visualizar la asignación calculada por el modelo.</p><span><LockKeyhole size={13} /> RESULTADOS GENERADOS POR LA API</span></div>}
            </section>
          </div>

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
