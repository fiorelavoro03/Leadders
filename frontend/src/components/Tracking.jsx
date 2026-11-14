import { useEffect } from "react";
import { getPublicSettings } from "@/lib/api";
import { getCookieConsent } from "@/components/CookieBanner";

let loaded = false;

const loadScript = (src, onload) => { const s = document.createElement("script"); s.async = true; s.src = src; if (onload) s.onload = onload; document.head.appendChild(s); };

const initPixels = (t) => {
  if (loaded) return; loaded = true;
  if (t.meta_pixel_id) {
    if (!window.fbq) {
      const n = (window.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); });
      window._fbq = n; n.push = n; n.loaded = true; n.version = "2.0"; n.queue = [];
    }
    loadScript("https://connect.facebook.net/en_US/fbevents.js");
    window.fbq("init", t.meta_pixel_id); window.fbq("track", "PageView");
  }
  if (t.ga4_measurement_id) {
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("js", new Date()); window.gtag("config", t.ga4_measurement_id);
    loadScript(`https://www.googletagmanager.com/gtag/js?id=${t.ga4_measurement_id}`);
  }
  if (t.tiktok_pixel_id) {
    const ttq = (window.ttq = window.ttq || []);
    ttq.methods = ["page", "track", "identify", "instances", "debug", "on", "off", "once", "ready", "alias", "group", "enableCookie", "disableCookie"];
    ttq.setAndDefer = (o, m) => { o[m] = function () { o.push([m].concat([].slice.call(arguments, 0))); }; };
    ttq.methods.forEach((m) => ttq.setAndDefer(ttq, m));
    ttq.load = (id) => { ttq._i = ttq._i || {}; ttq._i[id] = []; ttq._t = ttq._t || {}; ttq._t[id] = +new Date(); ttq._o = ttq._o || {}; ttq._o[id] = {}; loadScript(`https://analytics.tiktok.com/i18n/pixel/events.js?sdkid=${id}&lib=ttq`); };
    ttq.load(t.tiktok_pixel_id); ttq.page();
  }
};

export const trackLead = (eventId, value, esito) => {
  try {
    window.fbq?.("track", "Lead", { currency: "EUR", value: value || 0, status: esito }, { eventID: eventId });
    window.gtag?.("event", "generate_lead", { currency: "EUR", value: value || 0, transaction_id: eventId });
    window.ttq?.track("SubmitForm", { currency: "EUR", value: value || 0, event_id: eventId });
  } catch (err) {
    if (process.env.NODE_ENV !== "production") console.debug("trackLead skipped", err);
  }
};

export const trackContact = (eventId) => {
  try {
    window.fbq?.("track", "Contact", {}, { eventID: eventId });
    window.gtag?.("event", "contact", { transaction_id: eventId });
    window.ttq?.track("Contact", { event_id: eventId });
  } catch (err) {
    if (process.env.NODE_ENV !== "production") console.debug("trackContact skipped", err);
  }
};

export default function Tracking() {
  useEffect(() => {
    let cfg = null;
    const tryInit = () => { const c = getCookieConsent(); if (cfg && c?.marketing) initPixels(cfg); };
    getPublicSettings().then((s) => { cfg = s.tracking || {}; tryInit(); }).catch(() => {});
    window.addEventListener("cookie-consent", tryInit);
    return () => window.removeEventListener("cookie-consent", tryInit);
  }, []);
  return null;
}
