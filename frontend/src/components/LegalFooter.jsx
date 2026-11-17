import { Link } from "react-router-dom";
import { LEGAL } from "@/lib/legal";

export const MailLink = ({ email, className = "underline underline-offset-2", testid }) =>
  email.includes("@") && !email.startsWith("[")
    ? <a href={`mailto:${email}`} className={className} data-testid={testid}>{email}</a>
    : <span data-testid={testid}>{email}</span>;

export const LegalFooter = ({ className = "text-slate-500" }) => (
  <div className={`text-[11px] leading-relaxed ${className}`} data-testid="legal-footer">
    <p data-testid="legal-footer-company">
      {LEGAL.ragione_sociale} · {LEGAL.sede} · P.IVA {LEGAL.piva} · REA {LEGAL.rea} · OAM {LEGAL.oam}
    </p>
    <p className="mt-1">
      Contatti: <MailLink email={LEGAL.email} testid="legal-footer-email" /> ·{" "}
      <Link to="/privacy" className="underline underline-offset-2" data-testid="legal-footer-privacy-link">Informativa privacy</Link> ·{" "}
      <Link to="/cookie-policy" className="underline underline-offset-2" data-testid="legal-footer-cookie-link">Cookie Policy</Link>
    </p>
  </div>
);
