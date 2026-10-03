import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Lock, Loader2, ShieldCheck, KeyRound, ChevronDown } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/lib/auth";
import { LOGO } from "@/lib/brand";
import { toast } from "sonner";

const formatErr = (detail) => {
  if (!detail) return "Accesso non riuscito. Riprova.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((e) => e?.msg || JSON.stringify(e)).join(" ");
  return String(detail);
};

const GoogleIcon = () => (
  <svg className="h-5 w-5" viewBox="0 0 24 24" aria-hidden="true">
    <path fill="#EA4335" d="M12 10.2v3.9h5.5c-.2 1.3-1.6 3.8-5.5 3.8-3.3 0-6-2.7-6-6.1s2.7-6.1 6-6.1c1.9 0 3.2.8 3.9 1.5l2.7-2.6C16.9 3 14.7 2 12 2 6.5 2 2 6.5 2 12s4.5 10 10 10c5.8 0 9.6-4.1 9.6-9.8 0-.7-.1-1.2-.2-1.7H12z" />
  </svg>
);

export default function Login() {
  const { user, ready, signIn } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [showPwd, setShowPwd] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (ready && user) navigate("/dashboard", { replace: true });
  }, [ready, user, navigate]);

  const loginGoogle = () => {
    // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    const redirectUrl = window.location.origin + "/dashboard";
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await signIn(email.trim(), password);
      toast.success("Accesso effettuato");
      navigate("/dashboard", { replace: true });
    } catch (err) {
      toast.error(formatErr(err?.response?.data?.detail));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4 grain">
      <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}
        className="w-full max-w-md">
        <div className="flex justify-center mb-8">
          <img src={LOGO} alt="Leadders" className="h-10 w-auto brightness-0 invert" />
        </div>
        <div className="bg-slate-900 border border-white/10 rounded-2xl p-8 shadow-2xl">
          <div className="flex items-center gap-2 mb-1">
            <Lock className="h-5 w-5 text-accent" />
            <h1 className="font-display text-xl font-bold text-white">Area Consulente</h1>
          </div>
          <p className="text-sm text-slate-400 mb-6">Accesso riservato agli account autorizzati.</p>

          <Button data-testid="login-google-button" type="button" onClick={loginGoogle}
            className="w-full h-12 bg-white hover:bg-slate-100 text-slate-900 gap-3 font-semibold text-base">
            <GoogleIcon /> Accedi con Google
          </Button>

          <button data-testid="login-toggle-password" type="button" onClick={() => setShowPwd((v) => !v)}
            className="mt-6 w-full flex items-center justify-center gap-2 text-xs uppercase tracking-wider text-slate-500 hover:text-slate-300 transition-colors">
            <KeyRound className="h-3.5 w-3.5" /> Accesso con email e password
            <ChevronDown className={`h-3.5 w-3.5 transition-transform ${showPwd ? "rotate-180" : ""}`} />
          </button>

          {showPwd && (
            <form onSubmit={submit} className="space-y-4 mt-4" data-testid="login-password-form">
              <div>
                <label className="text-xs font-bold uppercase tracking-wider text-slate-400">Email</label>
                <Input data-testid="login-email" type="email" required value={email}
                  onChange={(e) => setEmail(e.target.value)} placeholder="nome@email.it"
                  className="mt-1 bg-slate-950 border-white/10 text-white" />
              </div>
              <div>
                <label className="text-xs font-bold uppercase tracking-wider text-slate-400">Password</label>
                <Input data-testid="login-password" type="password" required value={password}
                  onChange={(e) => setPassword(e.target.value)} placeholder="••••••••"
                  className="mt-1 bg-slate-950 border-white/10 text-white" />
              </div>
              <Button data-testid="login-submit" type="submit" disabled={loading}
                className="w-full bg-accent hover:bg-accent/90 text-white gap-2">
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
                Accedi
              </Button>
            </form>
          )}
        </div>
        <p className="text-center text-xs text-slate-600 mt-6">
          Leadders · CRM protetto · Dati trattati ai sensi del GDPR UE 2016/679
        </p>
      </motion.div>
    </div>
  );
}
