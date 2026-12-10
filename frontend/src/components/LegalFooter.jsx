import { Link } from "react-router-dom";
import { LEGAL } from "@/lib/legal";

export const MailLink = ({ email, className = "underline underline-offset-2", testid }) =>
  email.includes("@") && !email.startsWith("[")
    ? <a href={`mailto:${email}`} className={className} data-testid={testid}>{email}</a>
    : <span data-testid={testid}>{email}</span>;

const isTodo = (v) => typeof v === "string" && v.startsWith("[TODO");

// Footer legale: legge tutto da LEGAL (frontend/src/lib/legal.js, unica
// fonte di verità). REA viene mostrato solo se confermato (non un TODO);
// per l'OAM non viene mai mostrato un numero del titolare, perché il
// titolare non è iscritto OAM: viene mostrata la nota esplicativa.
export const LegalFooter = ({ className = "text-slate-500" }) => {
  const parts = [
    LEGAL.ragione_sociale,
    LEGAL.sede,
    `P.IVA ${LEGAL.piva}`,
    ...(isTodo(LEGAL.rea) ? [] : [`REA ${LEGAL.rea}`]),
  ];
  return (
    <div className={`text-[11px] leading-relaxed ${className}`} data-testid="legal-footer">
      <p data-testid="legal-footer-company">{parts.join(" · ")}</p>
      <p className="mt-1">{LEGAL.oam_note}</p>
      <p className="mt-1">
        Contatti: <MailLink email={LEGAL.email} testid="legal-footer-email" /> ·{" "}
        <Link to="/privacy" className="underline underline-offset-2" data-testid="legal-footer-privacy-link">Informativa privacy</Link> ·{" "}
        <Link to="/cookie-policy" className="underline underline-offset-2" data-testid="legal-footer-cookie-link">Cookie Policy</Link>
      </p>
    </div>
  );
};
