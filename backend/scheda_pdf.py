"""Scheda Cliente in PDF (A4) per il fascicolo banca."""
from io import BytesIO
import html
from datetime import datetime, timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

BLUE = colors.HexColor("#1D4ED8")
NAVY = colors.HexColor("#0B1220")
GREY = colors.HexColor("#64748B")
LIGHT = colors.HexColor("#EFF4FF")

H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=20, textColor=NAVY, leading=24)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11, textColor=BLUE, spaceBefore=10, spaceAfter=4)
SMALL = ParagraphStyle("small", fontName="Helvetica", fontSize=8, textColor=GREY, leading=10)
CELL = ParagraphStyle("cell", fontName="Helvetica", fontSize=9, textColor=NAVY, leading=12)
CELL_B = ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=9, textColor=NAVY, leading=12)


def _eur(n):
    try:
        return f"{int(round(float(n))):,} €".replace(",", ".")
    except (TypeError, ValueError):
        return None


def _yn(v):
    return "Sì" if v is True else "No" if v is False else None


def _nd(v):
    return "n.d." if v in (None, "", []) else html.escape(str(v), quote=False)


def _table(rows):
    data = [[Paragraph(html.escape(str(k), quote=False), CELL_B), Paragraph(_nd(v), CELL)] for k, v in rows]
    t = Table(data, colWidths=[62 * mm, 108 * mm])
    t.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, LIGHT]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#DBE4F3")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def build(lead: dict) -> bytes:
    s = lead.get("structured") or {}
    ct = lead.get("contatto") or {}
    an = s.get("anagrafica") or {}
    c, az, tfr = s.get("contratto") or {}, s.get("azienda") or {}, s.get("tfr") or {}
    p, inv, crif = s.get("pensione") or {}, s.get("invalidita") or {}, s.get("crif") or {}
    cat = (s.get("categoria") or (lead.get("derived") or {}).get("categoria") or "").lower()
    is_pens = cat == "pensionato"
    rata = lead.get("rata") or {}
    sim = (lead.get("simulazione") or {}).get("consigliato") or {}
    crif_list = [k.replace("_", " ") for k in ("ritardi", "disguidi", "pignoramenti", "bocciature_recenti") if crif.get(k)]
    fins = [f for f in (s.get("finanziamenti") or []) if f]

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"Scheda Cliente - {ct.get('nome', '')}", author="Leadders")
    el = []
    head = Table([[Paragraph("LEADDERS", ParagraphStyle("b", fontName="Helvetica-Bold", fontSize=13, textColor=BLUE)),
                   Paragraph(f"Scheda Cliente · generata il {datetime.now(timezone.utc).strftime('%d/%m/%Y')}", SMALL)]],
                 colWidths=[60 * mm, 110 * mm])
    head.setStyle(TableStyle([("ALIGN", (1, 0), (1, 0), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    el += [head, Spacer(1, 6), Paragraph(html.escape(ct.get("nome") or "Senza nome", quote=False), H1)]
    badge = html.escape(f"{lead.get('pipeline_stage', '')} · Tier {str(lead.get('tier', '')).upper()} · {lead.get('esito_titolo', '')}", quote=False)
    el += [Paragraph(badge, SMALL), Spacer(1, 8)]

    el.append(Paragraph("Anagrafica e contatti", H2))
    el.append(_table([
        ("Telefono", ct.get("telefono")), ("Email", ct.get("email")),
        ("Data / luogo di nascita", " · ".join(x for x in [an.get("data_nascita") or ct.get("anno_nascita"), an.get("luogo_nascita")] if x)),
        ("Età", s.get("eta")), ("Provincia / area", " · ".join(x for x in [an.get("provincia"), s.get("area")] if x)),
        ("Categoria", s.get("categoria")),
    ]))

    el.append(Paragraph("Situazione lavorativa / pensionistica", H2))
    if is_pens:
        rows = [("Pensione netta", _eur(p.get("importo") or s.get("stipendio_netto"))),
                ("Ente / composizione", (p.get("composizione") or "").upper() or None),
                ("Anni mancanti (se attivo)", p.get("anni_mancanti"))]
    else:
        rows = [("Tempo indeterminato", _yn(c.get("tempo_indeterminato"))),
                ("Azienda / Ente", az.get("nome") or az.get("ragione_sociale")),
                ("Dipendenti", az.get("numero_dipendenti")),
                ("Orario", "Part time" if c.get("part_time") is True else "Full time" if c.get("part_time") is False else c.get("orario")),
                ("Mansione", c.get("mansione")), ("Data assunzione", c.get("data_assunzione")),
                ("Stipendio netto", _eur(s.get("stipendio_netto"))),
                ("TFR", "In fondo " + (tfr.get("nome_fondo") or "") if tfr.get("in_fondo") else "In azienda" if tfr.get("in_azienda") else None),
                ("Azienda concede delega", _yn(az.get("concede_delega")))]
    el.append(_table(rows))

    el.append(Paragraph("Finanziamenti in corso", H2))
    if fins:
        el.append(_table([(f"{f.get('tipo', '—')} · {f.get('con_chi') or 'n.d.'}",
                           f"inizio {f.get('inizio') or 'n.d.'} · {f.get('durata_mesi') or 'n.d.'} mesi · rata {_eur(f.get('rata')) or 'n.d.'}"
                           + (f" · rinnovabile {_yn(f.get('rinnovabile')) or 'n.d.'}" if f.get("tipo") != "PP" else ""))
                          for f in fins]))
    else:
        el.append(_table([("Finanziamenti", "Nessuno dichiarato")]))

    el.append(Paragraph("Invalidità, CRIF e richiesta", H2))
    el.append(_table([
        ("Invalidità", " · ".join(x for x in [inv.get("tipo") or inv.get("tipo_cat"), f"{inv.get('percentuale')}%" if inv.get("percentuale") else None,
                                                 "istanza presentata" if inv.get("istanza") else None] if x) if inv.get("presente") else "No"),
        ("Segnalazioni CRIF", ", ".join(crif_list) if crif_list else "Nessuna"),
        ("Importo richiesto", _eur(s.get("importo_richiesto") or lead.get("importo_desiderato"))),
        ("Finalità", s.get("motivo_liquidita") or s.get("finalita")),
        ("Reddito nucleo familiare", _eur(s.get("reddito_nucleo_familiare"))),
    ]))

    el.append(Paragraph("Esito qualificazione", H2))
    el.append(_table([
        ("Esito", lead.get("esito_titolo")), ("Score categoriale", f"{lead.get('score_categoriale', 'n.d.')}/10"),
        ("Score assicurativo", f"{lead.get('score_assicurativo', 'n.d.')}/100"),
        ("Netto stimato / rata max / residuo", " · ".join(_eur(rata.get(k)) or "n.d." for k in ("netto_stimato", "rata_massima", "residuo_netto"))),
        ("Simulazione consigliata", f"{_eur(sim.get('rata'))}/mese per {sim.get('durata_mesi')} mesi" if sim.get("rata") else None),
        ("Elementi rilevati", "; ".join(lead.get("ko_reasons") or []) or "Nessuno"),
        ("Note consulente", lead.get("note_consulente")),
    ]))

    gc = lead.get("gdpr_consent")
    consenso = lead.get("consenso_gdpr") or gc is True or (isinstance(gc, dict) and gc.get("consenso"))
    el += [Spacer(1, 12), Paragraph(
        f"Consenso GDPR: {'acquisito' if consenso else 'non registrato'}. "
        "Documento riservato, generato dal CRM Leadders a supporto dell'istruttoria presso l'istituto erogante. "
        "Dati dichiarati dal cliente in fase di pre-qualificazione: da verificare con documentazione.", SMALL)]
    doc.build(el)
    return buf.getvalue()
