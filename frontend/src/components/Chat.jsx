import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send, Loader2, ShieldCheck } from "lucide-react";
import { MASCOT } from "@/lib/brand";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { startChat, sendChatMessage } from "@/lib/api";
import { toast } from "sonner";
import DOMPurify from "dompurify";
import ResultScreen from "@/components/ResultScreen";
import RecuperoForm from "@/components/RecuperoForm";
import { trackLead } from "@/components/Tracking";

const Avatar = ({ typing = false }) => (
  <motion.div className="shrink-0 h-8 w-8 rounded-xl border border-slate-200 bg-white overflow-hidden" data-testid="chat-avatar"
    animate={typing ? { rotate: [0, -4, 3, -2, 0] } : { rotate: 0 }}
    transition={typing ? { duration: 1.4, repeat: Infinity, ease: "easeInOut" } : { duration: 0.3 }}>
    <motion.img src={MASCOT} alt="" className="h-full w-full object-cover origin-center"
      animate={{ scaleY: [1, 1, 0.08, 1, 1] }}
      transition={{ duration: typing ? 1.6 : 4, repeat: Infinity, times: [0, 0.9, 0.94, 0.98, 1], ease: "easeInOut" }} />
  </motion.div>
);

const formatMd = (t) =>
  DOMPurify.sanitize(
    String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>"),
    { ALLOWED_TAGS: ["strong"], ALLOWED_ATTR: [] }
  );

const BUBBLE_MOTION = { initial: { opacity: 0, y: 6, scale: 0.98 }, animate: { opacity: 1, y: 0, scale: 1 }, transition: { duration: 0.14, ease: "easeOut" } };

const Bubble = ({ role, children }) => {
  const isUser = role === "user";
  return (
    <motion.div {...BUBBLE_MOTION}
      className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && <div className="mr-2 mt-0.5"><Avatar /></div>}
      <div data-testid={`chat-bubble-${role}`}
        className={`max-w-[85%] rounded-xl px-4 py-3 text-[15px] leading-relaxed whitespace-pre-wrap
          ${isUser
            ? "nb-btn text-white rounded-tr-md"
            : "bg-white border border-slate-200 text-slate-800 rounded-tl-md"}`}
        dangerouslySetInnerHTML={{ __html: formatMd(children) }} /> {/* formatMd = DOMPurify.sanitize(markdown) */}
    </motion.div>
  );
};

export default function Chat({ assistantName = "Assistente Leadders", source = "leadders", accent = "accent", prefill = null }) {
  const [messages, setMessages] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [options, setOptions] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const scrollRef = useRef(null);
  const startedRef = useRef(false);
  const answers = messages.filter((m) => m.role === "user").length;
  const progress = Math.min(95, Math.round((answers / 11) * 100));
  const [recupero, setRecupero] = useState(false);
  const recuperoDoneRef = useRef(false);
  const lastActivityRef = useRef(Date.now());
  const hasPhone = messages.some((m) => m.role === "user" && /3\d{2}[\s.-]?\d{6,7}/.test(m.content));

  useEffect(() => { lastActivityRef.current = Date.now(); }, [messages, input]);

  useEffect(() => {
    if (!sessionId || result) return;
    const eligible = () => answers >= 1 && answers < 9 && !hasPhone && !recuperoDoneRef.current && !loading;
    const show = () => { if (eligible()) setRecupero(true); };
    const onLeave = (e) => { if (e.clientY <= 0) show(); };
    const onVis = () => { if (document.visibilityState === "hidden") show(); };
    const t = setInterval(() => { if (Date.now() - lastActivityRef.current > 60000) show(); }, 5000);
    document.addEventListener("mouseleave", onLeave);
    document.addEventListener("visibilitychange", onVis);
    return () => { clearInterval(t); document.removeEventListener("mouseleave", onLeave); document.removeEventListener("visibilitychange", onVis); };
  }, [sessionId, result, answers, hasPhone, loading]);
  const closeRecupero = () => { recuperoDoneRef.current = true; setRecupero(false); };

  useEffect(() => {
    if (startedRef.current) return;
    startedRef.current = true;
    (async () => {
      setLoading(true);
      try {
        const data = await startChat(source, prefill);
        setSessionId(data.session_id);
        setMessages([{ id: crypto.randomUUID(), role: "assistant", content: data.message }]);
        setOptions(data.options || []);
      } catch (e) {
        const msg = e?.response?.data?.detail || "Impossibile avviare l'assistente";
        toast.error(msg);
        setMessages([{ id: crypto.randomUUID(), role: "assistant", content: msg }]);
      } finally {
        setLoading(false);
      }
    })();
  }, [source]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading, options]);

  const send = async (override) => {
    const text = (override ?? input).trim();
    if (!text || loading || !sessionId) return;
    const prevOptions = options;
    setInput("");
    setOptions([]);
    setMessages((m) => [...m, { id: crypto.randomUUID(), role: "user", content: text }]);
    setLoading(true);
    try {
      const data = await sendChatMessage(sessionId, text);
      setMessages((m) => [...m, { id: crypto.randomUUID(), role: "assistant", content: data.message }]);
      setOptions(data.options || []);
      if (data.completed && data.result) {
        trackLead(data.result.event_id || data.result.id, data.result.importo_desiderato, data.result.esito_algoritmo);
        setTimeout(() => setResult(data.result), 600);
      }
    } catch (e) {
      setMessages((m) => m.slice(0, -1));
      setOptions(prevOptions);
      if (!override) setInput(text);
      toast.error(e?.response?.data?.detail || "Errore di comunicazione");
    } finally {
      setLoading(false);
    }
  };

  if (result) {
    return <ResultScreen result={result} onRestart={() => window.location.reload()} />;
  }

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="rounded-xl nb-glass overflow-hidden flex flex-col h-[min(560px,calc(100dvh-6rem))] sm:h-[640px]">
        {/* header */}
        <div className="flex items-center gap-3 px-5 py-3.5 border-b border-slate-200/80 bg-white/60">
          <Avatar typing={loading} />
          <div className="flex-1 min-w-0">
            <div className="text-[15px] font-medium text-slate-900 truncate" data-testid="chat-assistant-name">{assistantName}</div>
            <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> Online · Consulente AI · Cessione del quinto
            </div>
          </div>
          <div className="hidden sm:flex items-center gap-1.5 text-[11px] font-medium text-slate-500 border border-slate-200 rounded-xl px-2 py-1"><ShieldCheck className="h-3.5 w-3.5 text-blue-700" /> Cifrato</div>
        </div>
        {/* progress */}
        <div className="px-5 py-2 bg-white/60 border-b border-slate-200/80 flex items-center gap-3" data-testid="chat-progress">
          <div className="flex-1 h-0.5 bg-slate-200 overflow-hidden">
            <div className="h-full bg-gradient-to-r from-blue-700 to-sky-400 transition-all duration-500 ease-out" style={{ width: `${progress}%` }} />
          </div>
          <span className="text-[11px] text-slate-500 whitespace-nowrap tabular-nums">
            {answers === 0 ? "Pochi tocchi · 2 minuti" : `${progress}%`}
          </span>
        </div>

        {/* messages */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-3 sm:p-5 space-y-4 bg-slate-50/60">
          <AnimatePresence initial={false}>
            {messages.map((m) => <Bubble key={m.id} role={m.role}>{m.content}</Bubble>)}
          </AnimatePresence>
          {loading && (
            <div className="flex justify-start">
              <div className="mr-2"><Avatar typing /></div>
              <div className="bg-white border border-slate-200 rounded-xl rounded-tl-md px-4 py-3 flex gap-1">
                <span className="h-1.5 w-1.5 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                <span className="h-1.5 w-1.5 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                <span className="h-1.5 w-1.5 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
              </div>
            </div>
          )}

          {/* recupero contatto (exit intent / inattività) */}
          {recupero && sessionId && <RecuperoForm sessionId={sessionId} onClose={closeRecupero} onDone={closeRecupero} />}

          {/* quick-reply chips */}
          {!loading && options.length > 0 && (
            <motion.div initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.15 }}
              className="flex flex-wrap gap-2.5 pt-1 pl-0 sm:pl-10">
              {options.map((o, i) => (
                <button key={o} data-testid={`chat-option-${i}`} onClick={() => send(o)}
                  className="px-5 py-3 min-h-[48px] rounded-xl text-[15px] font-medium text-slate-900 nb-opt hover:text-blue-700 select-none">
                  {o}
                </button>
              ))}
            </motion.div>
          )}
        </div>

        {/* input */}
        <div className="p-3 sm:p-4 border-t border-slate-200/80 bg-white/70" style={{ paddingBottom: "max(0.75rem, env(safe-area-inset-bottom))" }}>
          <div className="flex items-center gap-2">
            <Input data-testid="chat-input" value={input} onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              placeholder={options.length ? "Oppure scrivi qui..." : "Scrivi la tua risposta..."} disabled={loading || !sessionId}
              className="flex-1 h-11 text-base bg-white border-slate-200 rounded-xl text-slate-900 placeholder:text-slate-400 focus-visible:ring-1 focus-visible:ring-blue-700 focus-visible:ring-offset-0" />
            <Button data-testid="chat-send-button" onClick={() => send()} disabled={loading || !input.trim()}
              size="icon" className="h-11 w-11 rounded-xl nb-btn text-white shrink-0">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            </Button>
          </div>
          <p className="text-[11px] text-slate-500 mt-2 text-center">
            Dati trattati nel rispetto del GDPR UE 2016/679 · <a href="/privacy" target="_blank" rel="noopener noreferrer" className="underline underline-offset-2" data-testid="chat-privacy-link">Informativa privacy</a>
          </p>
        </div>
      </div>
    </div>
  );
}
