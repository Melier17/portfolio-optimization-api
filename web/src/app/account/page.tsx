"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { Activity, ArrowLeft, LockKeyhole, ShieldCheck, UserRound } from "lucide-react";

type Account = { id: string; email: string };
type HistoryItem = { id: string; created_at: string; expected_annual_return: number; annualized_volatility: number; asset_count?: number; observations: number };

export default function AccountPage() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [account, setAccount] = useState<Account | null>(null);
  const [busy, setBusy] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [historyError, setHistoryError] = useState("");

  useEffect(() => {
    fetch("/api/auth/me", { cache: "no-store" })
      .then(async (response) => response.ok ? response.json() as Promise<Account> : null)
      .then(setAccount)
      .catch(() => setAccount(null))
      .finally(() => setBusy(false));
  }, []);

  useEffect(() => {
    setHistoryError("");
    if (!account) { setHistory([]); return; }
    fetch("/api/auth/history", { cache: "no-store" })
      .then(async (response) => {
        if (!response.ok) throw new Error("El historial estará disponible cuando se active la base de datos.");
        return response.json() as Promise<HistoryItem[]>;
      })
      .then(setHistory)
      .catch((error) => setHistoryError(error instanceof Error ? error.message : "No se pudo cargar el historial."));
  }, [account]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setMessage("");
    try {
      const response = await fetch(`/api/auth/${mode === "register" ? "register" : "login"}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const payload = await response.json() as Account & { detail?: string };
      if (!response.ok) throw new Error(payload.detail || "No fue posible completar la solicitud.");
      setAccount(payload);
      setPassword("");
      setMessage(mode === "register" ? "Cuenta creada correctamente." : "Sesión iniciada correctamente.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Ocurrió un error inesperado.");
    } finally {
      setSubmitting(false);
    }
  }

  async function signOut() {
    await fetch("/api/auth/logout", { method: "POST" });
    setAccount(null);
    setMessage("Sesión cerrada.");
  }

  return (
    <main className="account-shell">
      <header className="account-topbar">
        <Link href="/" className="account-back"><ArrowLeft size={16} /> Volver al dashboard</Link>
        <div className="account-brand"><span><Activity size={19} /></span><b>AUREON</b></div>
      </header>
      <section className="account-card">
        <div className="account-icon"><UserRound size={24} /></div>
        <span className="account-eyebrow">AUREON · ÁREA PERSONAL</span>
        {busy ? <h1>Comprobando tu sesión…</h1> : account ? (
          <>
            <h1>Tu espacio personal</h1>
            <p className="account-intro">Has iniciado sesión con esta cuenta.</p>
            <div className="account-identity"><ShieldCheck size={18} /><span>{account.email}</span></div>
            <div className="account-feature"><LockKeyhole size={17} /><div><b>Cuenta protegida</b><small>Sesión privada mediante cookie segura.</small></div></div>
            <div className="account-history"><div className="account-history-head"><b>Mis optimizaciones</b><span>{history.length} guardadas</span></div>{historyError ? <p>{historyError}</p> : history.length ? history.map((item) => <article key={item.id}><b>{new Date(item.created_at).toLocaleDateString()}</b><span>Rendimiento { (item.expected_annual_return * 100).toFixed(2) }% · Volatilidad { (item.annualized_volatility * 100).toFixed(2) }%</span></article>) : <p>Aún no tienes optimizaciones guardadas.</p>}</div>
            <button className="account-submit" onClick={() => void signOut()}>Cerrar sesión</button>
          </>
        ) : (
          <>
            <h1>{mode === "login" ? "Bienvenido de nuevo" : "Crea tu cuenta"}</h1>
            <p className="account-intro">{mode === "login" ? "Accede a tu espacio personal de AUREON." : "Regístrate para preparar tu espacio personal."}</p>
            <div className="account-tabs">
              <button className={mode === "login" ? "selected" : ""} onClick={() => { setMode("login"); setMessage(""); }}>Iniciar sesión</button>
              <button className={mode === "register" ? "selected" : ""} onClick={() => { setMode("register"); setMessage(""); }}>Crear cuenta</button>
            </div>
            <form onSubmit={(event) => void submit(event)} className="account-form">
              <label htmlFor="account-email">Correo electrónico</label>
              <input id="account-email" type="email" autoComplete="email" required maxLength={254} value={email} onChange={(event) => setEmail(event.target.value)} placeholder="nombre@correo.com" />
              <label htmlFor="account-password">Contraseña</label>
              <input id="account-password" type="password" autoComplete={mode === "register" ? "new-password" : "current-password"} required minLength={12} maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Mínimo 12 caracteres" />
              {mode === "register" && <small className="account-hint">Usa una contraseña única de al menos 12 caracteres.</small>}
              <button className="account-submit" type="submit" disabled={submitting}>{submitting ? "Procesando…" : mode === "login" ? "Entrar a mi espacio" : "Crear mi cuenta"}</button>
            </form>
          </>
        )}
        {message && <p className="account-message" role="status">{message}</p>}
        <div className="account-security"><LockKeyhole size={14} /> Tus credenciales se transmiten mediante HTTPS y no se almacenan en el navegador.</div>
      </section>
      <footer className="account-footer">AUREON · PORTFOLIO INTELLIGENCE</footer>
    </main>
  );
}
