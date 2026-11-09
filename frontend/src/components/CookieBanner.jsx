import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { Cookie } from "lucide-react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";

export const COOKIE_KEY = "leadders_cookie_consent";

export const getCookieConsent = () => {
  try { return JSON.parse(localStorage.getItem(COOKIE_KEY)); } catch { return null; }
};

const save = (prefs) => {
  localStorage.setItem(COOKIE_KEY, JSON.stringify({ ...prefs, ts: new Date().toISOString(), v: 1 }));
  window.dispatchEvent(new Event("cookie-consent"));
};

export default function CookieBanner() {
  const [open, setOpen] = useState(false);
  const [custom, setCustom] = useState(false);
  const [analytics, setAnalytics] = useState(false);
  const [marketing, setMarketing] = useState(false);

  useEffect(() => {
    if (!getCookieConsent()) setOpen(true);
    const reopen = () => { setCustom(true); setOpen(true); };
    window.addEventListener("open-cookie-settings", reopen);
    return () => window.removeEventListener("open-cookie-settings", reopen);
  }, []);

  if (!open) return null;
  const done = (prefs) => { save(prefs); setOpen(false); };

  return (
    <div data-testid="cookie-banner" role="dialog" aria-label="Preferenze cookie"
      className="fixed inset-x-0 bottom-0 z-[100] p-3 sm:p-5">
      <motion.div initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
        className="max-w-3xl mx-auto rounded-3xl bg-white/95 backdrop-blur-xl text-slate-900 shadow-[0_30px_80px_-30px_rgba(15,23,42,.45)] ring-1 ring-slate-200 overflow-hidden">
        <div className="h-1 bg-gradient-to-r from-blue-700 via-sky-400 to-blue-700" />
        <div className="p-5 sm:p-6">
          <div className="flex items-start gap-4">
            <div className="h-12 w-12 rounded-2xl bg-blue-700 text-white flex items-center justify-center shrink-0 shadow-[0_10px_24px_-10px_rgba(29,78,216,.9)]">
              <Cookie className="h-6 w-6" />
            </div>
            <div className="flex-1 text-sm leading-relaxed">
              <p className="font-display font-bold text-base sm:text-lg">La tua privacy, le tue regole</p>
              <p className="text-slate-600 mt-1">
                Usiamo cookie tecnici per far funzionare il sito e, solo se lo vuoi tu, cookie statistici e di marketing.
                Nessun tracciamento nascosto. <Link to="/cookie-policy" className="font-semibold text-blue-700 underline-offset-2 hover:underline" data-testid="cookie-policy-link">Leggi la Cookie Policy</Link>
              </p>
              {custom && (
                <div className="mt-4 grid sm:grid-cols-3 gap-2" data-testid="cookie-custom">
                  {[
                    ["Necessari", "Sessione, sicurezza, preferenze.", true, null],
                    ["Statistici", "Capire come viene usato il sito.", analytics, setAnalytics],
                    ["Marketing", "Misurare le campagne.", marketing, setMarketing],
                  ].map(([t, d, v, set]) => (
                    <div key={t} className={`rounded-xl border px-3 py-2.5 transition-colors ${v ? "border-blue-300 bg-blue-50" : "border-slate-200 bg-slate-50"}`}>
                      <div className="flex items-center justify-between gap-2">
                        <div className="font-semibold text-slate-900 text-sm">{t}</div>
                        <Switch checked={v} disabled={!set} onCheckedChange={set || undefined} data-testid={`cookie-switch-${t.toLowerCase()}`} />
                      </div>
                      <div className="text-[11px] text-slate-500 mt-1">{set ? d : "Sempre attivi"}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-end gap-2 mt-5">
            {!custom && (
              <Button variant="ghost" className="rounded-full text-slate-600 hover:text-blue-700 hover:bg-blue-50" onClick={() => setCustom(true)} data-testid="cookie-customize-button">Personalizza</Button>
            )}
            <Button variant="outline" className="rounded-full border-slate-300 text-slate-700 hover:bg-slate-50"
              onClick={() => done({ analytics: false, marketing: false })} data-testid="cookie-reject-button">Solo necessari</Button>
            {custom ? (
              <Button className="rounded-full bg-blue-700 hover:bg-blue-600 text-white font-semibold px-6 shadow-[0_10px_24px_-10px_rgba(29,78,216,.9)]" onClick={() => done({ analytics, marketing })} data-testid="cookie-save-button">Salva preferenze</Button>
            ) : (
              <Button className="rounded-full bg-blue-700 hover:bg-blue-600 text-white font-semibold px-6 shadow-[0_10px_24px_-10px_rgba(29,78,216,.9)]" onClick={() => done({ analytics: true, marketing: true })} data-testid="cookie-accept-button">Accetta tutti</Button>
            )}
          </div>
        </div>
      </motion.div>
    </div>
  );
}
