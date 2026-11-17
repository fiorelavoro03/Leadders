import { useState } from "react";
import { motion } from "framer-motion";
import { PhoneCall, X } from "lucide-react";
import { sendChatContatto } from "@/lib/api";
import { trackContact } from "@/components/Tracking";
import { toast } from "sonner";

export default function RecuperoForm({ sessionId, onClose, onDone }) {
  const [tel, setTel] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    if (tel.replace(/\D/g, "").length < 9) return toast.error("Inserisci un numero di cellulare valido");
    setBusy(true);
    try {
      const eventId = crypto.randomUUID();
      await sendChatContatto({ session_id: sessionId, telefono: tel, page_url: window.location.href, event_id: eventId, website: "" });
      trackContact(eventId);
      toast.success("Perfetto: un consulente ti richiama a breve");
      onDone();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Non siamo riusciti a salvare il numero");
    } finally { setBusy(false); }
  };
  return (
    <motion.form onSubmit={submit} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.18 }}
      className="rounded-xl nb-glass p-4 sm:p-5 relative" data-testid="recupero-form">
      <button type="button" onClick={onClose} aria-label="Chiudi" data-testid="recupero-close" className="absolute top-3 right-3 h-7 w-7 rounded-md text-slate-400 hover:text-slate-900 hover:bg-slate-100 flex items-center justify-center"><X className="h-4 w-4" /></button>
      <div className="flex items-start gap-3">
        <div className="h-9 w-9 rounded-xl border border-slate-200 bg-white text-blue-700 flex items-center justify-center shrink-0"><PhoneCall className="h-4 w-4" /></div>
        <div className="flex-1">
          <div className="text-[15px] font-medium text-slate-900">Vai di fretta? Lascia il numero</div>
          <p className="text-xs text-slate-500 font-light mt-0.5">Un consulente OAM ti richiama e completa la verifica con te. Lasciando il numero acconsenti a essere ricontattato (anche via WhatsApp/SMS) solo per questa richiesta. <a href="/privacy" target="_blank" rel="noopener noreferrer" className="underline underline-offset-2" data-testid="recupero-privacy-link">Informativa privacy</a></p>
          <div className="mt-3 flex gap-2">
            <input data-testid="recupero-telefono" type="tel" inputMode="tel" autoComplete="tel" value={tel} onChange={(e) => setTel(e.target.value)} placeholder="333 1234567"
              className="flex-1 h-11 rounded-xl border border-slate-200 bg-white px-3 text-base text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-blue-700" />
            <button type="submit" disabled={busy} data-testid="recupero-submit" className="h-11 px-4 rounded-xl nb-btn text-white text-sm font-medium disabled:opacity-60">Richiamami</button>
          </div>
        </div>
      </div>
    </motion.form>
  );
}
