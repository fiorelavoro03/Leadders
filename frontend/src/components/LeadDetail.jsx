import { useState, useEffect } from "react";
import { X, Phone, Mail, Calendar, Save, Trash2, History } from "lucide-react";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import {
  Select, SelectTrigger, SelectValue, SelectContent, SelectItem,
} from "@/components/ui/select";
import { getLead, updateStage, updateNote, deleteLead } from "@/lib/api";
import { toast } from "sonner";

const fmt = (n) => new Intl.NumberFormat("it-IT", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(n || 0);

export default function LeadDetail({ leadId, onClose, onUpdated, stages }) {
  const [lead, setLead] = useState(null);
  const [note, setNote] = useState("");

  useEffect(() => {
    getLead(leadId).then((l) => { setLead(l); setNote(l.note_consulente || ""); });
  }, [leadId]);

  const changeStage = async (stage) => {
    const l = await updateStage(leadId, stage);
    setLead(l); onUpdated(); toast.success("Stage aggiornato");
  };
  const saveNote = async () => {
    await updateNote(leadId, note); toast.success("Nota salvata"); onUpdated();
  };
  const remove = async () => {
    await deleteLead(leadId); toast.success("Lead eliminato"); onUpdated(); onClose();
  };

  return (
    <Sheet open onOpenChange={(o) => !o && onClose()}>
      <SheetContent data-testid="lead-detail-drawer" className="w-full sm:max-w-lg overflow-y-auto bg-slate-950 border-white/10 text-slate-100 p-0">
        <SheetTitle className="sr-only">Dettaglio lead</SheetTitle>
        {!lead ? (
          <div className="p-6 text-slate-400">Caricamento...</div>
        ) : (
          <div>
            <div className="sticky top-0 bg-slate-950 border-b border-white/10 px-6 py-4 flex items-center justify-between z-10">
              <div>
                <h3 className="font-display font-bold text-lg text-white">{lead.contatto?.nome || "Senza nome"}</h3>
                <p className="text-xs text-slate-400">{lead.pipeline_stage}</p>
              </div>
              <Button data-testid="detail-close-button" variant="ghost" size="icon" onClick={onClose} className="text-slate-400">
                <X className="h-5 w-5" />
              </Button>
            </div>

            <div className="p-6 space-y-6">
              {/* Contatti */}
              <div className="grid grid-cols-1 gap-2 text-sm">
                <a href={`tel:${lead.contatto?.telefono}`} className="flex items-center gap-2 text-slate-300 hover:text-accent">
                  <Phone className="h-4 w-4" /> {lead.contatto?.telefono || "—"}
                </a>
                <a href={`mailto:${lead.contatto?.email}`} className="flex items-center gap-2 text-slate-300 hover:text-accent">
                  <Mail className="h-4 w-4" /> {lead.contatto?.email || "—"}
                </a>
                <div className="flex items-center gap-2 text-slate-400">
                  <Calendar className="h-4 w-4" /> Anno nascita: {lead.contatto?.anno_nascita || "—"}
                </div>
              </div>

              {/* Scores */}
              <div className="grid grid-cols-2 gap-3">
                <div data-testid="detail-score-cat" className="rounded-lg bg-slate-900 border border-white/10 p-4">
                  <div className="text-xs font-bold uppercase text-slate-400">Score categoriale</div>
                  <div className="font-mono font-bold text-3xl text-accent mt-1">{lead.score_categoriale}/10</div>
                  <div className="text-xs text-slate-500 mt-1">{lead.score_categoriale_label}</div>
                </div>
                <div data-testid="detail-score-ins" className="rounded-lg bg-slate-900 border border-white/10 p-4">
                  <div className="text-xs font-bold uppercase text-slate-400">Score assicurativo</div>
                  <div className="font-mono font-bold text-3xl text-emerald-400 mt-1">{lead.score_assicurativo}</div>
                  <div className="text-xs text-slate-500 mt-1 uppercase">{lead.esito_assicurativo}</div>
                </div>
              </div>

              {/* Rata */}
              <div className="rounded-lg bg-slate-900 border border-white/10 p-4 grid grid-cols-3 gap-2 text-center">
                <div>
                  <div className="font-mono font-bold text-base text-white">{fmt(lead.rata?.netto_stimato)}</div>
                  <div className="text-[10px] text-slate-500 uppercase">Netto</div>
                </div>
                <div>
                  <div className="font-mono font-bold text-base text-accent">{fmt(lead.rata?.rata_massima)}</div>
                  <div className="text-[10px] text-slate-500 uppercase">Rata max</div>
                </div>
                <div>
                  <div className="font-mono font-bold text-base text-emerald-400">{fmt(lead.rata?.residuo_netto)}</div>
                  <div className="text-[10px] text-slate-500 uppercase">Residuo</div>
                </div>
              </div>

              {/* Detrazioni */}
              {lead.detrazioni_assicurative?.length > 0 && (
                <div>
                  <div className="text-xs font-bold uppercase text-slate-400 mb-2">Detrazioni assicurative</div>
                  <div className="space-y-1">
                    {lead.detrazioni_assicurative.map((d, i) => (
                      <div key={i} className="flex justify-between text-sm text-slate-300 bg-slate-900 rounded px-3 py-1.5">
                        <span>{d.label}</span><span className="font-mono text-rose-400">-{d.pct}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* KO reasons */}
              {lead.ko_reasons?.length > 0 && (
                <div className="rounded-lg bg-rose-950/40 border border-rose-900 p-4">
                  <div className="text-xs font-bold uppercase text-rose-400 mb-2">Motivi KO</div>
                  <ul className="space-y-1 text-sm text-rose-300">
                    {lead.ko_reasons.map((r, i) => <li key={i}>• {r}</li>)}
                  </ul>
                </div>
              )}

              {/* Tags */}
              <div>
                <div className="text-xs font-bold uppercase text-slate-400 mb-2">Tag automatici</div>
                <div className="flex flex-wrap gap-1.5">
                  {lead.tags?.map((t) => (
                    <Badge key={t} variant="secondary" className="bg-slate-800 text-slate-300 font-mono text-[10px]">{t}</Badge>
                  ))}
                </div>
              </div>

              {/* Stage change */}
              <div>
                <div className="text-xs font-bold uppercase text-slate-400 mb-2">Sposta in pipeline</div>
                <Select value={lead.pipeline_stage} onValueChange={changeStage}>
                  <SelectTrigger data-testid="detail-stage-select" className="bg-slate-900 border-white/10 text-white">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {stages.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>

              {/* Note */}
              <div>
                <div className="text-xs font-bold uppercase text-slate-400 mb-2">Note consulente</div>
                <Textarea data-testid="detail-note-input" value={note} onChange={(e) => setNote(e.target.value)}
                  placeholder="Aggiungi note interne..." className="bg-slate-900 border-white/10 text-white min-h-24" />
                <Button data-testid="detail-note-save" onClick={saveNote} size="sm" className="mt-2 gap-2 bg-accent hover:bg-accent/90 text-white">
                  <Save className="h-4 w-4" /> Salva nota
                </Button>
              </div>

              {/* History */}
              <div>
                <div className="text-xs font-bold uppercase text-slate-400 mb-2 flex items-center gap-1">
                  <History className="h-3.5 w-3.5" /> Storico azioni
                </div>
                <div className="space-y-1.5">
                  {lead.history?.map((h, i) => (
                    <div key={i} className="text-xs text-slate-400 flex gap-2">
                      <span className="font-mono text-slate-600">{new Date(h.ts).toLocaleString("it-IT")}</span>
                      <span>{h.action}</span>
                    </div>
                  ))}
                </div>
              </div>

              <Button data-testid="detail-delete-button" onClick={remove} variant="ghost"
                className="w-full gap-2 text-rose-400 hover:text-rose-300 hover:bg-rose-950/40">
                <Trash2 className="h-4 w-4" /> Elimina lead
              </Button>
            </div>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
