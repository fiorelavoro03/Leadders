import { useState, useEffect, useCallback } from "react";
import { FlaskConical, Trash2, Loader2, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { startSimulazioni, getSimulazioni, deleteSimulazioni } from "@/lib/api";
import { toast } from "sonner";

const errMsg = (e, fb) => {
  const d = e?.response?.data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d) && d.length) return "Numero di simulazioni non valido (1-150)";
  return fb;
};

export default function SimulazioniPanel({ isAdmin, onChanged }) {
  const [st, setSt] = useState(null);
  const [n, setN] = useState(20);
  const [busy, setBusy] = useState(false);
  const refresh = useCallback(() => getSimulazioni().then(setSt).catch(() => {}), []);

  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => {
    if (!st?.running) return undefined;
    const t = setInterval(refresh, 4000);
    return () => clearInterval(t);
  }, [st?.running, refresh]);
  useEffect(() => { if (st && !st.running && st.fine) onChanged?.(); }, [st?.running]); // eslint-disable-line react-hooks/exhaustive-deps

  const start = async () => {
    setBusy(true);
    try { await startSimulazioni(Number(n)); toast.success(`Generazione di ${n} simulazioni avviata`); refresh(); }
    catch (e) { toast.error(errMsg(e, "Avvio non riuscito")); }
    finally { setBusy(false); }
  };
  const remove = async () => {
    if (!window.confirm("Eliminare tutti i lead di simulazione?")) return;
    setBusy(true);
    try { const r = await deleteSimulazioni(); toast.success(`${r.eliminati} lead di simulazione eliminati`); refresh(); onChanged?.(); }
    catch (e) { toast.error(errMsg(e, "Eliminazione non riuscita")); }
    finally { setBusy(false); }
  };

  const pct = st?.totale ? Math.round(((st.completate + st.errori) / st.totale) * 100) : 0;

  return (
    <div className="rounded-xl bg-[#0F1E3F] border border-blue-300/15 p-4 sm:p-6 space-y-4 min-w-0" data-testid="simulazioni-panel">
      <div className="flex items-start gap-3">
        <div className="h-10 w-10 rounded-lg bg-violet-500/15 text-violet-300 flex items-center justify-center shrink-0"><FlaskConical className="h-5 w-5" /></div>
        <div>
          <h3 className="font-display font-semibold text-white">Simulazioni clienti</h3>
          <p className="text-xs text-slate-400">Clienti virtuali realistici parlano con il chatbot vero e popolano il CRM (origine "simulazione"). Utile per formare i consulenti e provare la pipeline. Ogni intervista usa l'AI: ~20 messaggi ciascuna.</p>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span className="text-slate-300" data-testid="simulazioni-presenti">Nel CRM: <b className="text-white">{st?.presenti ?? "—"}</b> lead di simulazione</span>
        {st?.running && (
          <span className="text-violet-300 flex items-center gap-1.5" data-testid="simulazioni-progresso"><Loader2 className="h-4 w-4 animate-spin" /> {st.completate + st.errori}/{st.totale} ({pct}%) {st.ultimo && <span className="text-slate-400">· {st.ultimo}</span>}</span>
        )}
        {!st?.running && st?.fine && <span className="text-emerald-300 text-xs" data-testid="simulazioni-esito">Ultima generazione: {st.completate} completate, {st.errori} errori</span>}
      </div>
      {isAdmin && (
        <div className="flex flex-wrap items-center gap-2">
          <Input data-testid="simulazioni-n" type="number" min={1} max={150} value={n} onChange={(e) => setN(e.target.value)} className="w-24 bg-[#15275A] border-blue-300/15 text-white" disabled={busy || st?.running} />
          <Button data-testid="simulazioni-avvia" onClick={start} disabled={busy || st?.running} className="bg-violet-600 hover:bg-violet-700 text-white gap-2"><Play className="h-4 w-4" /> Genera simulazioni</Button>
          <Button data-testid="simulazioni-elimina" onClick={remove} disabled={busy || st?.running || !st?.presenti} variant="outline" className="border-rose-500/40 text-rose-300 hover:bg-rose-500/10 gap-2"><Trash2 className="h-4 w-4" /> Elimina simulazioni</Button>
        </div>
      )}
    </div>
  );
}
