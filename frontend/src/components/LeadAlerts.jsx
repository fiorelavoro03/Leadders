import { useEffect, useRef, useState } from "react";
import { Bell, BellOff } from "lucide-react";
import { toast } from "sonner";
import { listLeads } from "@/lib/api";

const KEY = "leadders_push_leads";
const POLL_MS = 20000;

const beep = () => {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const o = ctx.createOscillator(); const g = ctx.createGain();
    o.connect(g); g.connect(ctx.destination); o.frequency.value = 880; g.gain.value = 0.05;
    o.start(); o.stop(ctx.currentTime + 0.15);
  } catch (err) {
    if (process.env.NODE_ENV !== "production") console.debug("beep skipped", err);
  }
};

export default function LeadAlerts({ onNewLead }) {
  const [enabled, setEnabled] = useState(() => localStorage.getItem(KEY) === "1" && typeof Notification !== "undefined" && Notification.permission === "granted");
  const lastRef = useRef(null);

  useEffect(() => {
    let timer;
    const tick = async () => {
      try {
        const data = await listLeads({ limit: 5 });
        const leads = Array.isArray(data) ? data : data.items || [];
        const newest = leads[0]?.created_at;
        if (lastRef.current && newest && newest > lastRef.current) {
          const fresh = leads.filter((l) => l.created_at > lastRef.current);
          fresh.forEach((l) => {
            const n = l.contatto?.nome || "Nuovo contatto";
            const tag = l.parziale ? "DA RICHIAMARE" : `${(l.tier || "").toUpperCase()} · ${l.esito_titolo || ""}`;
            if (enabled && document.visibilityState !== "visible") {
              const note = new Notification(`Nuovo lead: ${n}`, { body: `${tag}${l.contatto?.telefono ? ` · ${l.contatto.telefono}` : ""}`, tag: l.id, icon: "/favicon.png" });
              note.onclick = () => { window.focus(); onNewLead?.(l.id); note.close(); };
            }
            toast(`Nuovo lead: ${n}`, { description: tag, action: l.contatto?.telefono ? { label: "Chiama", onClick: () => (window.location.href = `tel:${l.contatto.telefono}`) } : undefined });
            beep();
          });
          onNewLead?.();
        }
        if (newest) lastRef.current = newest;
      } catch (err) {
        if (err?.response?.status === 401) return; // sessione scaduta: ProtectedRoute gestisce il redirect
        if (process.env.NODE_ENV !== "production") console.debug("lead polling", err);
      }
      timer = setTimeout(tick, POLL_MS);
    };
    tick();
    return () => clearTimeout(timer);
  }, [enabled]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggle = async () => {
    if (enabled) { localStorage.setItem(KEY, "0"); setEnabled(false); return; }
    if (typeof Notification === "undefined") return toast.error("Notifiche non supportate da questo browser");
    const p = await Notification.requestPermission();
    if (p !== "granted") return toast.error("Permesso notifiche negato");
    localStorage.setItem(KEY, "1"); setEnabled(true); toast.success("Ti avviserò anche con il CRM in background");
  };

  return (
    <button onClick={toggle} data-testid="lead-alerts-toggle" title={enabled ? "Notifiche push attive" : "Attiva notifiche push"}
      className={`inline-flex items-center gap-1.5 h-8 px-2.5 rounded-xl text-xs font-medium border transition-colors ${enabled ? "border-emerald-200 text-emerald-700 bg-emerald-50" : "border-[rgba(15,41,74,0.08)] text-[#334155] hover:bg-slate-50"}`}>
      {enabled ? <Bell className="h-3.5 w-3.5" /> : <BellOff className="h-3.5 w-3.5" />}<span className="hidden sm:inline">{enabled ? "Alert attivi" : "Alert lead"}</span>
    </button>
  );
}
