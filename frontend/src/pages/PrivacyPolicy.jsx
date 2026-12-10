import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { LOGO } from "@/lib/brand";
import { LEGAL } from "@/lib/legal";
import { LegalFooter, MailLink } from "@/components/LegalFooter";

const FINALITA = [
  ["Verifica preliminare di fattibilità e ricontatto da parte di un consulente", "Esecuzione di misure precontrattuali richieste dall'interessato (art. 6.1.b) e consenso (art. 6.1.a)"],
  ["Trattamento di dati relativi alla salute eventualmente dichiarati (es. invalidità)", "Consenso esplicito (art. 9.2.a)"],
  ["Comunicazione della richiesta a intermediari / istituti partner", "Consenso (art. 6.1.a)"],
  ["Sicurezza del sito, prevenzione di abusi e frodi", "Legittimo interesse del titolare alla protezione dei propri sistemi (art. 6.1.f)"],
  ["Statistiche di utilizzo del sito", "Consenso tramite banner cookie (art. 6.1.a)"],
  ["Misurazione delle campagne pubblicitarie", "Consenso tramite banner cookie (art. 6.1.a)"],
  ["Adempimento di obblighi di legge", "Obbligo legale (art. 6.1.c)"],
];

const FORNITORI = [
  ["Emergent", "Hosting dell'applicazione e del database, invio email di servizio", "[TODO: paese / regione dei dati — da confermare]"],
  ["Cloudflare", "Rete di distribuzione e protezione del sito", "UE / USA"],
  ["Anthropic (Claude), tramite Emergent", "Assistente AI che conduce la verifica in chat", "USA"],
  ["Openapi.it / InfoCamere", "Verifica dei dati dell'azienda datrice di lavoro", "Italia"],
  ["Tavily", "Ricerca di notizie pubbliche sull'azienda datrice di lavoro", "USA"],
  ["Twilio", "Invio di SMS / WhatsApp di ricontatto (se attivato)", "USA"],
  ["PostHog, tramite Emergent", "Statistiche di utilizzo, solo con consenso", "[TODO: UE / USA — da confermare]"],
  ["Meta, Google Analytics, TikTok", "Misurazione campagne, solo con consenso e se attivati", "USA / extra UE"],
  ["[TODO: altri servizi — da confermare]", "[TODO: es. CRM esterno via webhook, newsletter, pagamenti — da confermare]", "[TODO]"],
];

const H2 = ({ children }) => <h2 className="font-display text-base md:text-lg font-bold">{children}</h2>;
const P = ({ children }) => <p className="text-sm leading-relaxed">{children}</p>;

const DataTable = ({ head, rows }) => (
  <div className="overflow-x-auto rounded-xl border border-border">
    <table className="w-full text-sm">
      <thead className="bg-secondary text-left">
        <tr>{head.map((h) => <th key={h} className="px-4 py-3 font-semibold">{h}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r[0]} className="border-t border-border">{r.map((c) => <td key={c} className="px-4 py-3 align-top">{c}</td>)}</tr>
        ))}
      </tbody>
    </table>
  </div>
);

export default function PrivacyPolicy() {
  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-border">
        <div className="max-w-4xl mx-auto px-4 h-16 flex items-center justify-between">
          <Link to="/"><img src={LOGO} alt="Leadders" className="h-9 w-auto" /></Link>
          <Button asChild variant="ghost" size="sm"><Link to="/" data-testid="privacy-back-link">Torna al sito</Link></Button>
        </div>
      </header>
      <main className="max-w-4xl mx-auto px-4 py-12 space-y-8 text-primary" data-testid="privacy-policy-page">
        <h1 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tight">Informativa privacy</h1>
        <p className="text-muted-foreground leading-relaxed">
          Informativa resa ai sensi degli artt. 13 e 14 del Regolamento UE 2016/679 (GDPR) a chi visita questo sito e a chi utilizza
          la verifica di fattibilità. Ultimo aggiornamento: {LEGAL.aggiornamento}.
        </p>

        <section className="space-y-3">
          <H2>1. Titolare del trattamento</H2>
          <P>{LEGAL.ragione_sociale}, {LEGAL.sede}, P.IVA {LEGAL.piva}. Email: <MailLink email={LEGAL.email_privacy} testid="privacy-email" /> · PEC: {LEGAL.pec}.</P>
          <P>Attività: {LEGAL.attivita}. Inizio attività: {LEGAL.inizio_attivita}.</P>
          <P>{LEGAL.oam_note}</P>
          <P>Responsabile della protezione dei dati (DPO): {LEGAL.dpo}.</P>
        </section>

        <section className="space-y-3">
          <H2>2. Dati raccolti</H2>
          <P><strong>Dati di navigazione e cookie:</strong> indirizzo IP, tipo di browser e dispositivo, pagine visitate, data e ora; cookie tecnici e, solo con il tuo consenso, statistici e di marketing (vedi la <Link to="/cookie-policy" className="underline">Cookie Policy</Link>).</P>
          <P><strong>Dati che ci fornisci nella verifica in chat o nei moduli:</strong> nome, telefono, email, anno o data di nascita, provincia, categoria lavorativa, datore di lavoro, tipo di contratto, stipendio o pensione, finanziamenti in corso, eventuali segnalazioni creditizie dichiarate, importo richiesto e finalità. Se li dichiari, anche dati relativi alla salute (ad esempio un'invalidità), trattati solo con il tuo consenso esplicito.</P>
          <P><strong>Dati da altre fonti (art. 14):</strong> informazioni pubbliche sull'azienda datrice di lavoro che indichi (registro imprese, notizie), usate per valutare la fattibilità della richiesta.</P>
        </section>

        <section className="space-y-3">
          <H2>3. Finalità e basi giuridiche</H2>
          <DataTable head={["Finalità", "Base giuridica"]} rows={FINALITA} />
        </section>

        <section className="space-y-3">
          <H2>4. Conferimento dei dati</H2>
          <P>Il conferimento dei dati per la verifica di fattibilità è facoltativo, ma senza di essi non possiamo valutare la richiesta né ricontattarti. Il consenso a cookie statistici e di marketing è sempre facoltativo: se lo rifiuti puoi comunque usare il sito e la verifica.</P>
        </section>

        <section className="space-y-3">
          <H2>5. Tempi di conservazione</H2>
          <P>Dati della richiesta e di contatto: {LEGAL.conservazione_lead}. Registro dei consensi: per il tempo necessario a dimostrare il consenso prestato. Cookie: secondo le durate indicate nella Cookie Policy. Dati trattati per obblighi di legge: per i termini previsti dalla normativa applicabile.</P>
        </section>

        <section className="space-y-3">
          <H2>6. Destinatari e fornitori esterni</H2>
          <P>I dati sono trattati dal personale autorizzato e dai consulenti incaricati dal titolare. Possono essere comunicati a: {LEGAL.destinatari_lead}. I fornitori che trattano dati per nostro conto operano come responsabili del trattamento:</P>
          <DataTable head={["Fornitore", "Servizio", "Luogo del trattamento"]} rows={FORNITORI} />
          <P>I caratteri tipografici del sito sono serviti direttamente dal nostro dominio: nessun dato viene inviato a Google Fonts.</P>
        </section>

        <section className="space-y-3">
          <H2>7. Trasferimenti fuori dall'Unione europea</H2>
          <P>Alcuni fornitori hanno sede o infrastrutture negli Stati Uniti o in altri paesi extra UE. In questi casi il trasferimento avviene sulla base di: [TODO: garanzie verificate per ciascun fornitore, es. decisione di adeguatezza UE-USA Data Privacy Framework o clausole contrattuali standard — da confermare].</P>
        </section>

        <section className="space-y-3">
          <H2>8. Decisioni automatizzate e profilazione</H2>
          <P>La verifica in chat utilizza un assistente di intelligenza artificiale e un algoritmo che producono una valutazione preliminare e non vincolante della fattibilità, sulla base dei dati che dichiari. Questa valutazione serve a indirizzare la richiesta a un consulente: la decisione sulla concessione del finanziamento spetta sempre a persone e all'istituto erogante. Puoi chiedere in ogni momento l'intervento di una persona, esprimere la tua opinione e contestare l'esito scrivendo ai contatti indicati sopra.</P>
        </section>

        <section className="space-y-3">
          <H2>9. I tuoi diritti</H2>
          <P>Hai diritto di accedere ai tuoi dati (art. 15), farli rettificare (art. 16), cancellare (art. 17), limitarne il trattamento (art. 18), riceverli in formato portabile (art. 20), opporti al trattamento (art. 21) e non essere sottoposto a decisioni basate unicamente su trattamenti automatizzati (art. 22). Per esercitarli scrivi a <MailLink email={LEGAL.email_privacy} testid="privacy-rights-email" />.</P>
          <P>Puoi revocare il consenso in qualsiasi momento, senza che ciò pregiudichi la liceità del trattamento precedente: per i cookie dal pulsante «Gestisci preferenze cookie» nella Cookie Policy, per gli altri trattamenti scrivendo ai contatti sopra.</P>
          <P>Hai inoltre diritto di proporre reclamo al Garante per la protezione dei dati personali (<a href="https://www.garanteprivacy.it" target="_blank" rel="noopener noreferrer" className="underline">www.garanteprivacy.it</a>).</P>
        </section>

        <div className="border-t border-border pt-6"><LegalFooter className="text-muted-foreground" /></div>
      </main>
    </div>
  );
}
