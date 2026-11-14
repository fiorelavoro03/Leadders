import { useState, useEffect, useCallback } from "react";
import { Link } from "react-router-dom";
import {
  Users, Target, Wallet, Clock, Search, Filter, ArrowLeft, Inbox, ShieldCheck, Download, LogOut, GripVertical,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import {
  Select, SelectTrigger, SelectValue, SelectContent, SelectItem,
} from "@/components/ui/select";
import { getStats, listLeads, getPipeline, listConsents, exportConsents, updateStage } from "@/lib/api";
import { toast } from "sonner";
import { TierBadge } from "@/components/TierBadge";
import OutcomeDialog from "@/components/OutcomeDialog";
import LeadDetail from "@/components/LeadDetail";
import SettingsPanel from "@/components/SettingsPanel";
import LeadAlerts from "@/components/LeadAlerts";
import SimulazioniPanel from "@/components/SimulazioniPanel";
import UsersPanel from "@/components/UsersPanel";
import RemindersPanel from "@/components/RemindersPanel";
import ChangePasswordDialog from "@/components/ChangePasswordDialog";
import TodayPanel from "@/components/TodayPanel";
import CriticitaPanel from "@/components/CriticitaPanel";
import { LOGO } from "@/lib/brand";
import { useAuth } from "@/lib/auth";

const fmt = (n) => new Intl.NumberFormat("it-IT", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(n || 0);

const ESITO_BADGE = {
  qualificato: "bg-emerald-100 text-emerald-800 border-emerald-300",
  consolidamento: "bg-blue-100 text-blue-800 border-blue-300",
  "ad-agio": "bg-amber-100 text-amber-800 border-amber-300",
  ko: "bg-rose-100 text-rose-800 border-rose-300",
  incompleto: "bg-orange-100 text-orange-800 border-orange-300",
};
const ESITO_LABEL = { qualificato: "Qualificato", consolidamento: "Consolidamento", "ad-agio": "Incubatore", ko: "Non Fattibile", incompleto: "Da richiamare" };

export default function Dashboard() {
  const { user, signOut } = useAuth();
  const [stats, setStats] = useState(null);
  const [leads, setLeads] = useState([]);
  const [board, setBoard] = useState(null);
  const [stages, setStages] = useState([]);
  const [selected, setSelected] = useState(null);
  const [esitoFilter, setEsitoFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [consents, setConsents] = useState([]);
  const [dragOver, setDragOver] = useState(null);
  const [outcome, setOutcome] = useState(null);

  const moveLead = async (id, from, stage, esitoFinale) => {
    setBoard((b) => {
      const card = (b?.[from] || []).find((l) => l.id === id);
      if (!card) return b;
      return { ...b, [from]: b[from].filter((l) => l.id !== id), [stage]: [{ ...card, pipeline_stage: stage }, ...(b[stage] || [])] };
    });
    try {
      await updateStage(id, stage, esitoFinale);
      toast.success(`Spostato in "${stage}"`);
    } catch {
      toast.error("Spostamento non riuscito");
    }
    refresh();
  };

  const onDrop = async (e, stage) => {
    e.preventDefault();
    setDragOver(null);
    const id = e.dataTransfer.getData("text/lead-id");
    const from = e.dataTransfer.getData("text/lead-stage");
    if (!id || from === stage) return;
    if (stage === "Erogato" || stage === "Perso") {
      const card = (board?.[from] || []).find((l) => l.id === id);
      setOutcome({ id, from, stage, name: card?.contatto?.nome || "lead" });
      return;
    }
    await moveLead(id, from, stage);
  };

  const refresh = useCallback(async () => {
    const [s, l, p, c] = await Promise.all([
      getStats(),
      listLeads(esitoFilter === "all" ? {} : { esito: esitoFilter }),
      getPipeline(),
      listConsents(),
    ]);
    setStats(s); setLeads(l); setBoard(p.board); setStages(p.stages); setConsents(c);
  }, [esitoFilter]);

  useEffect(() => { refresh(); }, [refresh]);

  const filtered = leads.filter((l) => {
    if (!search) return true;
    const c = l.contatto || {};
    return `${c.nome} ${c.email} ${c.telefono}`.toLowerCase().includes(search.toLowerCase());
  });

  const downloadConsents = async () => {
    const blob = await exportConsents();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "registro_consensi_gdpr.csv";
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="min-h-screen bg-background">
      <div className="crm-canvas min-h-screen text-[#090D16] relative">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-[420px] bg-[radial-gradient(ellipse_60%_50%_at_50%_-10%,rgba(37,99,235,.22),transparent)]" />
        {/* Header */}
        <header className="sticky top-0 z-40 bg-white/85 backdrop-blur-xl border-b border-[rgba(15,41,74,0.08)]">
          <div className="max-w-[1600px] mx-auto px-3 sm:px-6 lg:px-8 h-14 sm:h-16 flex items-center justify-between gap-2">
            <div className="flex items-center gap-3 min-w-0">
              <img src={LOGO} alt="Leadders" className="h-7 sm:h-8 w-auto brightness-0 invert" />
              <span className="hidden md:flex items-center gap-2 text-[11px] font-mono uppercase tracking-[0.2em] text-[#475569] border-l border-[rgba(15,41,74,0.08)] pl-3 whitespace-nowrap">
                <span className="h-1.5 w-1.5 rounded-full bg-sky-400 shadow-[0_0_10px_2px_rgba(56,189,248,.6)]" /> Command center
              </span>
            </div>
            <div className="flex items-center gap-0.5 sm:gap-2 shrink-0">
              <span className="hidden lg:inline-flex items-center gap-2 text-sm text-[#334155] mr-2 px-3 py-1 rounded-full bg-slate-50 border border-[rgba(15,41,74,0.08)]">
                <span className="h-6 w-6 rounded-full bg-gradient-to-br from-blue-500 to-sky-400 text-[#090D16] text-[11px] font-bold flex items-center justify-center">{(user?.name || user?.email || "?").slice(0, 1).toUpperCase()}</span>
                {user?.name || user?.email}
              </span>
              <ChangePasswordDialog />
              <Button data-testid="back-home-link" asChild variant="ghost" size="sm" className="gap-2 text-[#334155] hover:text-[#090D16] px-2 sm:px-3">
                <Link to="/"><ArrowLeft className="h-4 w-4" /><span className="hidden sm:inline">Landing</span></Link>
              </Button>
              <LeadAlerts onNewLead={(id) => { refresh(); if (id) setSelected(id); }} />
              <Button data-testid="logout-button" onClick={signOut} variant="ghost" size="sm"
                className="gap-2 text-[#334155] hover:text-[#090D16] px-2 sm:px-3">
                <LogOut className="h-4 w-4" /><span className="hidden sm:inline">Esci</span>
              </Button>
            </div>
          </div>
        </header>

        <main className="relative max-w-[1600px] mx-auto px-3 sm:px-6 lg:px-8 py-5 sm:py-8">
          <div className="mb-5 sm:mb-7 flex items-end justify-between gap-3 flex-wrap">
            <div>
              <div className="text-[11px] font-mono uppercase tracking-[0.2em] text-[#475569]">{new Date().toLocaleDateString("it-IT", { weekday: "long", day: "numeric", month: "long" })}</div>
              <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-[#090D16] mt-1">Buongiorno{user?.name ? `, ${user.name.split(" ")[0]}` : ""}<span className="text-blue-700">.</span></h1>
            </div>
            {stats?.criticita_aperte > 0 && <span className="text-xs text-amber-700 bg-amber-50 border border-amber-400/25 rounded-full px-3 py-1">{stats.criticita_aperte} criticità aziendali da verificare</span>}
          </div>
          {/* KPI */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 mb-6 sm:mb-8">
            <Kpi testid="kpi-total" icon={Users} label="Lead totali" value={stats?.total ?? "—"} color="#1D4ED8" hint="in pipeline" />
            <Kpi testid="kpi-rate" icon={Target} label="Tasso qualifica" value={stats ? `${stats.tasso_qualifica}%` : "—"} color="#0284C7" hint="qualificati / totali" />
            <Kpi testid="kpi-value" icon={Wallet} label="Valore potenziale" value={stats ? fmt(stats.valore_potenziale) : "—"} color="#FCD34D" hint="importi richiesti" />
            <Kpi testid="kpi-qualified" icon={Clock} label="Qualificati" value={stats?.qualificati ?? "—"} color="#34D399" hint="pronti per il contatto" />
          </div>

          <Tabs defaultValue="today">
            <div className="-mx-3 px-3 sm:mx-0 sm:px-0 overflow-x-auto no-scrollbar">
              <TabsList data-testid="dashboard-tabs" className="crm-surface rounded-2xl p-1.5 w-max min-w-full sm:min-w-0 sm:w-auto justify-start h-12 gap-1 [&>button]:rounded-xl [&>button]:px-5 [&>button]:h-9 [&>button]:text-[#475569] [&>button]:font-medium [&>button]:transition-all [&>button]:duration-150 [&>button:hover]:bg-slate-50 [&>button:hover]:text-white [&>button:active]:scale-[.97] [&>button[data-state=active]]:bg-blue-700 [&>button[data-state=active]]:text-white [&>button[data-state=active]]:shadow-[0_6px_16px_-8px_rgba(29,78,216,.6)]">
                <TabsTrigger data-testid="tab-today" value="today">Oggi</TabsTrigger>
                <TabsTrigger data-testid="tab-pipeline" value="pipeline">Pipeline</TabsTrigger>
                <TabsTrigger data-testid="tab-criticita" value="criticita" className="gap-1.5">Criticità{stats?.criticita_aperte > 0 && <span data-testid="tab-criticita-count" className="text-[10px] font-bold px-1.5 rounded-full bg-amber-400 text-slate-900">{stats.criticita_aperte}</span>}</TabsTrigger>
                <TabsTrigger data-testid="tab-leads" value="leads">Lead</TabsTrigger>
                <TabsTrigger data-testid="tab-consents" value="consents">GDPR</TabsTrigger>
                <TabsTrigger data-testid="tab-reminders" value="reminders">Richiami</TabsTrigger>
                <TabsTrigger data-testid="tab-settings" value="settings">Impostazioni</TabsTrigger>
                {user?.role === "admin" && <TabsTrigger data-testid="tab-users" value="users">Utenti</TabsTrigger>}
              </TabsList>
            </div>

            <TabsContent value="today" className="mt-6"><TodayPanel onOpenLead={setSelected} /></TabsContent>
            <TabsContent value="criticita" className="mt-6"><CriticitaPanel onOpenLead={setSelected} onChanged={refresh} /></TabsContent>
            <TabsContent value="reminders" className="mt-6"><RemindersPanel isAdmin={user?.role === "admin"} /></TabsContent>
            <TabsContent value="settings" className="mt-6 space-y-6"><SimulazioniPanel isAdmin={user?.role === "admin"} onChanged={refresh} /><SettingsPanel isAdmin={user?.role === "admin"} /></TabsContent>
            {user?.role === "admin" && <TabsContent value="users" className="mt-6"><UsersPanel /></TabsContent>}

            {/* Pipeline Kanban */}
            <TabsContent value="pipeline" className="mt-6">
              <div className="flex gap-3 sm:gap-4 overflow-x-auto pb-4 -mx-3 px-3 sm:mx-0 sm:px-0 snap-x snap-mandatory sm:snap-none">
                {stages.map((stage, i) => (
                  <div key={stage} data-testid={`pipeline-stage-${i + 1}`}
                    onDragOver={(e) => { e.preventDefault(); if (dragOver !== stage) setDragOver(stage); }}
                    onDragLeave={() => setDragOver(null)}
                    onDrop={(e) => onDrop(e, stage)}
                    className={`shrink-0 w-[85vw] max-w-[320px] sm:w-72 snap-center crm-surface rounded-2xl transition-colors ${dragOver === stage ? "!border-blue-400 ring-2 ring-blue-400/30" : ""}`}>
                    <div className="px-4 py-3 border-b border-[rgba(15,41,74,0.08)] flex items-center justify-between">
                      <span className="font-display font-semibold text-sm text-[#090D16]">{stage}</span>
                      <Badge variant="secondary" className="bg-slate-50 text-[#334155]">{board?.[stage]?.length || 0}</Badge>
                    </div>
                    <div className="p-2 space-y-2 max-h-[60vh] overflow-y-auto min-h-[80px]">
                      {(board?.[stage] || []).map((l) => (
                        <button key={l.id} data-testid={`pipeline-card-${l.id}`} onClick={() => setSelected(l.id)}
                          draggable
                          onDragStart={(e) => { e.dataTransfer.setData("text/lead-id", l.id); e.dataTransfer.setData("text/lead-stage", stage); e.dataTransfer.effectAllowed = "move"; }}
                          className="w-full text-left p-3 rounded-xl bg-slate-50 hover:bg-slate-50 border border-[rgba(15,41,74,0.06)] hover:border-blue-200 transition-all duration-200 cursor-grab active:cursor-grabbing hover:-translate-y-0.5">
                          <div className="flex items-center justify-between gap-2">
                            <span className="flex items-center gap-1.5 min-w-0"><GripVertical className="h-3.5 w-3.5 text-[#94A3B8] shrink-0" /><span className="font-medium text-sm text-[#090D16] truncate">{l.contatto?.nome || "Senza nome"}</span></span>
                            <TierBadge tier={l.tier} testid={`pipeline-tier-${l.id}`} className="shrink-0" />
                            {l.source === "acchiappo" && <span className="text-[10px] font-bold uppercase px-1.5 py-0.5 rounded bg-orange-100 text-orange-700 shrink-0" data-testid={`pipeline-source-${l.id}`}>Acchiappo</span>}
                            <span className="font-mono text-xs text-accent font-bold shrink-0">{l.score_categoriale}/10</span>
                          </div>
                          <div className="text-xs text-[#475569] mt-1 truncate">{l.score_categoriale_label}</div>
                          <div className="mt-2">
                            <span className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded border ${ESITO_BADGE[l.esito_algoritmo]}`}>
                              {ESITO_LABEL[l.esito_algoritmo]}
                            </span>
                          </div>
                        </button>
                      ))}
                      {(!board?.[stage] || board[stage].length === 0) && (
                        <div className="text-center py-6 text-[#94A3B8] text-xs">Vuoto</div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </TabsContent>

            {/* Lead list */}
            <TabsContent value="leads" className="mt-6">
              <div className="flex flex-col sm:flex-row gap-3 mb-4">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[#475569]" />
                  <Input data-testid="lead-search" placeholder="Cerca per nome, email, telefono..."
                    value={search} onChange={(e) => setSearch(e.target.value)}
                    className="pl-9 bg-white border-[rgba(15,41,74,0.08)] text-[#090D16]" />
                </div>
                <Select value={esitoFilter} onValueChange={setEsitoFilter}>
                  <SelectTrigger data-testid="lead-filter-esito" className="w-full sm:w-56 bg-white border-[rgba(15,41,74,0.08)] text-[#090D16]">
                    <Filter className="h-4 w-4 mr-2" />
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">Tutti gli esiti</SelectItem>
                    <SelectItem value="qualificato">Qualificato</SelectItem>
                    <SelectItem value="consolidamento">Consolidamento</SelectItem>
                    <SelectItem value="ad-agio">Incubatore Ad Agio</SelectItem>
                    <SelectItem value="ko">Non Fattibile KO</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="rounded-xl border border-[rgba(15,41,74,0.08)] overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-white text-[#475569]">
                    <tr>
                      <th className="text-left font-medium px-4 py-3">Contatto</th>
                      <th className="text-left font-medium px-4 py-3 hidden md:table-cell">Categoria</th>
                      <th className="text-center font-medium px-4 py-3">Cat.</th>
                      <th className="text-center font-medium px-4 py-3 hidden sm:table-cell">Assic.</th>
                      <th className="text-left font-medium px-4 py-3">Esito</th>
                      <th className="text-left font-medium px-4 py-3 hidden lg:table-cell">Stage</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map((l) => (
                      <tr key={l.id} data-testid={`lead-row-${l.id}`} onClick={() => setSelected(l.id)}
                        className="border-t border-[rgba(15,41,74,0.06)] hover:bg-white/70 cursor-pointer">
                        <td className="px-4 py-3">
                          <div className="font-medium text-[#090D16] flex items-center gap-2">{l.contatto?.nome || "—"}<TierBadge tier={l.tier} testid={`list-tier-${l.id}`} /></div>
                          <div className="text-xs text-[#475569]">{l.contatto?.email}</div>
                        </td>
                        <td className="px-4 py-3 text-[#475569] hidden md:table-cell">{l.score_categoriale_label}</td>
                        <td className="px-4 py-3 text-center font-mono font-bold text-accent">{l.score_categoriale}/10</td>
                        <td className="px-4 py-3 text-center font-mono text-[#334155] hidden sm:table-cell">{l.score_assicurativo}</td>
                        <td className="px-4 py-3">
                          <span className={`text-[10px] font-bold uppercase px-2 py-1 rounded border ${ESITO_BADGE[l.esito_algoritmo]}`}>
                            {ESITO_LABEL[l.esito_algoritmo]}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-[#475569] text-xs hidden lg:table-cell">{l.pipeline_stage}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {filtered.length === 0 && (
                  <div className="text-center py-16 text-[#475569]">
                    <Inbox className="h-10 w-10 mx-auto mb-3 opacity-40" />
                    Nessun lead. Completa l'intervista dalla landing per generarne uno.
                  </div>
                )}
              </div>
            </TabsContent>

            {/* Consensi GDPR */}
            <TabsContent value="consents" className="mt-6">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2 text-[#334155]">
                  <ShieldCheck className="h-5 w-5 text-emerald-700" />
                  <span className="text-sm">Registro consensi tracciato e immutabile — {consents.length} record</span>
                </div>
                <Button data-testid="export-consents-button" onClick={downloadConsents} size="sm"
                  className="gap-2 bg-accent hover:bg-accent/90 text-[#090D16]">
                  <Download className="h-4 w-4" /> Esporta CSV
                </Button>
              </div>
              <div className="rounded-xl border border-[rgba(15,41,74,0.08)] overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-white text-[#475569]">
                    <tr>
                      <th className="text-left font-medium px-4 py-3">Interessato</th>
                      <th className="text-left font-medium px-4 py-3 hidden sm:table-cell">Data/ora</th>
                      <th className="text-center font-medium px-4 py-3">Consenso</th>
                      <th className="text-center font-medium px-4 py-3 hidden md:table-cell">Versione</th>
                      <th className="text-left font-medium px-4 py-3 hidden lg:table-cell">IP</th>
                    </tr>
                  </thead>
                  <tbody>
                    {consents.map((c) => (
                      <tr key={c.id} data-testid={`consent-row-${c.id}`} className="border-t border-[rgba(15,41,74,0.06)]">
                        <td className="px-4 py-3">
                          <div className="font-medium text-[#090D16]">{c.nome || "—"}</div>
                          <div className="text-xs text-[#475569]">{c.email}</div>
                        </td>
                        <td className="px-4 py-3 text-[#475569] font-mono text-xs hidden sm:table-cell">
                          {new Date(c.timestamp).toLocaleString("it-IT")}
                        </td>
                        <td className="px-4 py-3 text-center">
                          <span className="text-[10px] font-bold uppercase px-2 py-1 rounded border bg-emerald-100 text-emerald-800 border-emerald-300">
                            Acconsente
                          </span>
                        </td>
                        <td className="px-4 py-3 text-center text-[#475569] hidden md:table-cell">v{c.versione}</td>
                        <td className="px-4 py-3 text-[#475569] font-mono text-xs hidden lg:table-cell">{c.ip || "n.d."}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {consents.length === 0 && (
                  <div className="text-center py-16 text-[#475569]">
                    <ShieldCheck className="h-10 w-10 mx-auto mb-3 opacity-40" />
                    Nessun consenso registrato. Verrà tracciato automaticamente al termine di ogni intervista.
                  </div>
                )}
              </div>
            </TabsContent>
          </Tabs>
        </main>
        {selected && (
          <LeadDetail leadId={selected} onClose={() => setSelected(null)}
            onUpdated={() => { refresh(); }} stages={stages} />
        )}
        {outcome && (
          <OutcomeDialog stage={outcome.stage} leadName={outcome.name} onCancel={() => setOutcome(null)}
            onConfirm={async (ef) => { await moveLead(outcome.id, outcome.from, outcome.stage, ef); setOutcome(null); }} />
        )}
      </div>
    </div>
  );
}

const Kpi = ({ icon: Icon, label, value, color, testid, hint }) => (
  <div data-testid={testid} className="crm-kpi rounded-2xl p-3.5 sm:p-5 relative overflow-hidden">
    <div className="absolute -right-6 -top-6 h-20 w-20 rounded-full blur-2xl opacity-15" style={{ background: color }} />
    <div className="flex items-center justify-between gap-2">
      <span className="text-[10px] sm:text-[11px] font-mono uppercase tracking-[0.18em] text-[#475569] leading-tight">{label}</span>
      <span className="h-8 w-8 rounded-xl flex items-center justify-center bg-slate-50 border border-[rgba(15,41,74,0.08)] shrink-0"><Icon className="h-4 w-4" style={{ color }} /></span>
    </div>
    <div className="font-display font-semibold text-2xl sm:text-3xl text-[#090D16] mt-2 sm:mt-3 truncate tracking-tight tabular-nums">{value}</div>
    {hint && <div className="text-[11px] text-[#475569] mt-1 hidden sm:block">{hint}</div>}
  </div>
);
