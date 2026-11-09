import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send, Loader2, Bot, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { startChat, sendChatMessage } from "@/lib/api";
import { toast } from "sonner";
import DOMPurify from "dompurify";
import ResultScreen from "@/components/ResultScreen";

const Avatar = () => (
  <div className="shrink-0 h-9 w-9 rounded-xl bg-gradient-to-br from-emerald-400 to-teal-600 flex items-center justify-center shadow-[0_6px_20px_-6px_rgba(16,185,129,.8)]">
    <Bot className="h-5 w-5 text-slate-950" />
  </div>
);

const formatMd = (t) =>
  DOMPurify.sanitize(
    String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>"),
    { ALLOWED_TAGS: ["strong"], ALLOWED_ATTR: [] }
  );

const BUBBLE_MOTION = { initial: { opacity: 0, y: 8 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.25 } };

const Bubble = ({ role, children }) => {
  const isUser = role === "user";
  return (
    <motion.div {...BUBBLE_MOTION}
      className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && <div className="mr-2 mt-0.5"><Avatar /></div>}
      <div data-testid={`chat-bubble-${role}`}
        className={`max-w-[85%] rounded-2xl px-4 py-3 text-[15px] leading-relaxed whitespace-pre-wrap
          ${isUser
            ? "bg-emerald-500 text-slate-950 font-medium rounded-tr-sm shadow-[0_6px_18px_-8px_rgba(16,185,129,.9)]"
            : "bg-slate-800/90 border border-slate-700/60 text-slate-100 rounded-tl-sm"}`}
        dangerouslySetInnerHTML={{ __html: formatMd(children) }} /> {/* formatMd = DOMPurify.sanitize(markdown) */}
    </motion.div>
  );
};

export default function Chat({ assistantName = "Assistente Leadders", source = "leadders", accent = "accent" }) {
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

  useEffect(() => {
    if (startedRef.current) return;
    startedRef.current = true;
    (async () => {
      setLoading(true);
      try {
        const data = await startChat(source);
        setSessionId(data.session_id);
        setMessages([{ id: crypto.randomUUID(), role: "assistant", content: data.message }]);
        setOptions(data.options || []);
      } catch (e) {
        toast.error(e?.response?.data?.detail || "Impossibile avviare l'assistente");
      } finally {
        setLoading(false);
      }
    })();
  }, [source]);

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
      <div className="bg-[#0F141C] sm:rounded-3xl rounded-2xl border border-slate-700/60 ld-shadow ld-ring overflow-hidden flex flex-col h-[min(540px,calc(100dvh-6rem))] sm:h-[640px]">
        {/* header */}
        <div className="flex items-center gap-3 px-5 py-4 border-b border-white/[0.06] bg-gradient-to-r from-emerald-500/10 via-transparent to-amber-400/5">
          <Avatar />
          <div className="flex-1 min-w-0">
            <div className="font-display font-semibold text-white truncate" data-testid="chat-assistant-name">{assistantName}</div>
            <div className="flex items-center gap-1.5 text-[11px] font-mono uppercase tracking-wider text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 shadow-[0_0_10px_2px_rgba(52,211,153,.6)] animate-pulse" /> Online · Consulente AI CQS
            </div>
          </div>
          <ShieldCheck className="h-5 w-5 text-slate-500" />
        </div>
        {/* progress */}
        <div className="px-5 py-2.5 bg-[#0F141C] border-b border-white/[0.06] flex items-center gap-3" data-testid="chat-progress">
          <div className="flex-1 h-1.5 rounded-full bg-slate-800 overflow-hidden">
            <div className="h-full bg-gradient-to-r from-emerald-500 to-amber-400 transition-all duration-500 ease-out" style={{ width: `${progress}%` }} />
          </div>
          <span className="text-[11px] font-mono text-slate-400 whitespace-nowrap">
            {answers === 0 ? "Pochi tocchi, 2 minuti" : `${progress}% completato`}
          </span>
        </div>

        {/* messages */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-3 sm:p-5 space-y-4 bg-[#0A0D14]">
          <AnimatePresence initial={false}>
            {messages.map((m) => <Bubble key={m.id} role={m.role}>{m.content}</Bubble>)}
          </AnimatePresence>
          {loading && (
            <div className="flex justify-start">
              <div className="mr-2"><Avatar /></div>
              <div className="bg-slate-800/90 border border-slate-700/60 rounded-2xl rounded-tl-sm px-4 py-3 flex gap-1">
                <span className="h-2 w-2 bg-emerald-400/70 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                <span className="h-2 w-2 bg-emerald-400/70 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                <span className="h-2 w-2 bg-emerald-400/70 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
              </div>
            </div>
          )}

          {/* quick-reply chips */}
          {!loading && options.length > 0 && (
            <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}
              className="flex flex-wrap gap-2 pt-1 pl-0 sm:pl-11">
              {options.map((o, i) => (
                <button key={o} data-testid={`chat-option-${i}`} onClick={() => send(o)}
                  className="px-4 py-2.5 min-h-[44px] rounded-xl text-sm font-medium border border-slate-700 text-slate-100
                    bg-slate-800/80 hover:bg-emerald-500/20 hover:border-emerald-400/60 hover:text-emerald-100 hover:scale-[1.02] active:scale-95 transition-all duration-200">
                  {o}
                </button>
              ))}
            </motion.div>
          )}
        </div>

        {/* input */}
        <div className="p-3 sm:p-4 border-t border-white/[0.06] bg-[#0F141C]" style={{ paddingBottom: "max(0.75rem, env(safe-area-inset-bottom))" }}>
          <div className="flex items-center gap-2">
            <Input data-testid="chat-input" value={input} onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
              placeholder={options.length ? "Oppure scrivi qui..." : "Scrivi la tua risposta..."} disabled={loading || !sessionId}
              className="flex-1 h-11 text-base bg-slate-900 border-slate-700 text-white placeholder:text-slate-500 focus-visible:ring-emerald-500" />
            <Button data-testid="chat-send-button" onClick={() => send()} disabled={loading || !input.trim()}
              size="icon" className="h-11 w-11 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 shrink-0">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            </Button>
          </div>
          <p className="text-[11px] text-slate-500 mt-2 text-center">
            Dati trattati nel rispetto del GDPR UE 2016/679
          </p>
        </div>
      </div>
    </div>
  );
}
