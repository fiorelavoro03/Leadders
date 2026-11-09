import { Star, Plus, Trash2, ArrowUp, ArrowDown } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Switch } from "@/components/ui/switch";

const EMPTY = { nome: "", ruolo: "", stelle: 5, testo: "" };

export default function RecensioniEditor({ value, onChange }) {
  const lista = value?.lista || [];
  const set = (lista) => onChange({ ...value, lista });
  const upd = (i, k, v) => set(lista.map((r, j) => (j === i ? { ...r, [k]: v } : r)));
  const move = (i, d) => {
    const j = i + d;
    if (j < 0 || j >= lista.length) return;
    const l = [...lista]; [l[i], l[j]] = [l[j], l[i]]; set(l);
  };

  return (
    <div className="space-y-4" data-testid="recensioni-editor">
      <label className="flex items-center justify-between gap-3 text-sm text-slate-200">
        <span>Mostra la sezione recensioni sul sito</span>
        <Switch checked={value?.attive !== false} onCheckedChange={(v) => onChange({ ...value, attive: v })} data-testid="setting-recensioni-attive" />
      </label>
      {lista.map((r, i) => (
        <div key={i} className="rounded-lg bg-[#0A1736] border border-blue-300/15 p-3 space-y-2" data-testid={`recensione-${i}`}>
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs text-slate-500 w-6">#{i + 1}</span>
            <div className="flex gap-0.5" data-testid={`recensione-${i}-stelle`}>
              {[1, 2, 3, 4, 5].map((n) => (
                <button key={n} type="button" onClick={() => upd(i, "stelle", n)} aria-label={`${n} stelle`}>
                  <Star className={`h-4 w-4 ${n <= (r.stelle || 0) ? "fill-amber-400 text-amber-400" : "text-slate-600"}`} />
                </button>
              ))}
            </div>
            <div className="ml-auto flex gap-1">
              <Button type="button" size="icon" variant="ghost" className="h-7 w-7 text-slate-400" onClick={() => move(i, -1)} disabled={i === 0} data-testid={`recensione-${i}-up`}><ArrowUp className="h-4 w-4" /></Button>
              <Button type="button" size="icon" variant="ghost" className="h-7 w-7 text-slate-400" onClick={() => move(i, 1)} disabled={i === lista.length - 1} data-testid={`recensione-${i}-down`}><ArrowDown className="h-4 w-4" /></Button>
              <Button type="button" size="icon" variant="ghost" className="h-7 w-7 text-rose-400 hover:text-rose-300" onClick={() => set(lista.filter((_, j) => j !== i))} data-testid={`recensione-${i}-delete`}><Trash2 className="h-4 w-4" /></Button>
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-2">
            <Input value={r.nome} placeholder="Nome (es. Marco R.)" onChange={(e) => upd(i, "nome", e.target.value)} className="bg-[#0F1E3F] border-blue-300/15 text-white" data-testid={`recensione-${i}-nome`} />
            <Input value={r.ruolo} placeholder="Ruolo · città" onChange={(e) => upd(i, "ruolo", e.target.value)} className="bg-[#0F1E3F] border-blue-300/15 text-white" data-testid={`recensione-${i}-ruolo`} />
          </div>
          <Textarea value={r.testo} rows={2} placeholder="Testo della recensione" onChange={(e) => upd(i, "testo", e.target.value)} className="bg-[#0F1E3F] border-blue-300/15 text-white" data-testid={`recensione-${i}-testo`} />
        </div>
      ))}
      <Button type="button" variant="outline" size="sm" className="gap-2 border-blue-300/15 text-slate-200 hover:bg-[#15275A]" disabled={lista.length >= 30}
        onClick={() => set([...lista, { ...EMPTY }])} data-testid="recensione-add">
        <Plus className="h-4 w-4" /> Aggiungi recensione
      </Button>
    </div>
  );
}
