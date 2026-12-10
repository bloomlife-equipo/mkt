// Avisa por mail cuando a una tarea de los tableros se le asigna un responsable.
// La llama el trigger `avisar_tarea` de la tabla `registros` con {coleccion, id}.
// Lee la tarea desde la base (no confía en lo que venga en el pedido) y manda
// un solo mail por tarea y responsable (tabla `avisos`), así no se puede usar para spamear.
//
// Secretos (Supabase → Edge Functions → Secrets), uno de los dos:
//   GMAIL_USER + GMAIL_APP_PASSWORD   (cuenta de Gmail con contraseña de aplicación)
//   RESEND_API_KEY + MAIL_FROM        (Resend, con dominio verificado)
// Opcional: SITE_URL (por defecto https://bloomlife-equipo.github.io/mkt/)
import { createClient } from "npm:@supabase/supabase-js@2";
import nodemailer from "npm:nodemailer@6.9.16";

const TABLEROS: Record<string, string> = {
  redes: "Gráfica para redes",
  disenos: "Diseños aparte",
  ads: "Pedidos para Meta Ads",
  mkt: "Acciones de marketing",
};
const SITE = Deno.env.get("SITE_URL") ?? "https://bloomlife-equipo.github.io/mkt/";
const esc = (v: unknown) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));
const fecha = (s?: string) => (s && /^\d{4}-\d{2}-\d{2}$/.test(s) ? s.slice(8) + "/" + s.slice(5, 7) : "");
const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { "Content-Type": "application/json" } });

async function enviar(to: string, subject: string, html: string, text: string) {
  const gUser = Deno.env.get("GMAIL_USER"), gPass = Deno.env.get("GMAIL_APP_PASSWORD");
  if (gUser && gPass) {
    const t = nodemailer.createTransport({ host: "smtp.gmail.com", port: 465, secure: true, auth: { user: gUser, pass: gPass } });
    await t.sendMail({ from: `Bloom Life · Equipo <${gUser}>`, to, subject, html, text });
    return;
  }
  const key = Deno.env.get("RESEND_API_KEY"), from = Deno.env.get("MAIL_FROM");
  if (key && from) {
    const r = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
      body: JSON.stringify({ from, to: [to], subject, html, text }),
    });
    if (!r.ok) throw new Error("Resend " + r.status + ": " + (await r.text()));
    return;
  }
  throw new Error("sin_config");
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "POST" }, 405);
  let body: { coleccion?: string; id?: string };
  try { body = await req.json(); } catch { return json({ error: "json" }, 400); }
  const { coleccion, id } = body;
  if (!coleccion || !id || !TABLEROS[coleccion]) return json({ error: "datos" }, 400);

  const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
  const { data: row } = await sb.from("registros").select("data").eq("coleccion", coleccion).eq("id", id).maybeSingle();
  const t = row?.data ?? {};
  const mail = String(t.responsable ?? "").trim().toLowerCase();
  if (!mail || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(mail)) return json({ ok: true, skip: "sin responsable" });

  // Solo a mails del equipo (Ajustes).
  const { data: cfg } = await sb.from("registros").select("data").eq("coleccion", "config").eq("id", "equipo").maybeSingle();
  const lista: { nombre?: string; mail?: string }[] = cfg?.data?.lista ?? [];
  const persona = lista.find((p) => (p.mail ?? "").toLowerCase() === mail);
  if (!persona) return json({ ok: true, skip: "no es del equipo" });

  // Un aviso por tarea y responsable.
  const { error: dup } = await sb.from("avisos").insert({ coleccion, id, responsable: mail });
  if (dup) return json({ ok: true, skip: "ya avisado" });

  const nombre = (persona.nombre ?? "").split(" ")[0] || "";
  const tablero = TABLEROS[coleccion];
  const titulo = String(t.titulo ?? "Tarea");
  const tipo = [t.formato || t.tipo || t.campana, t.producto].filter(Boolean).join(" · ");
  const cuando = fecha(t.fecha);
  const detalle = String(t.detalle ?? t.copy ?? "").slice(0, 1200);
  const link = SITE + "#" + coleccion;
  const subject = `Nueva tarea para vos: ${titulo}${cuando ? " (para el " + cuando + ")" : ""}`;
  const filas = [
    ["Tablero", tablero], ["Tipo", tipo], ["Estado", t.estado], ["Para cuándo", cuando],
    ["Link", /^https:\/\//i.test(t.link ?? "") ? t.link : ""],
  ].filter(([, v]) => v);
  const html = `<div style="font-family:Inter,Arial,sans-serif;color:#1f3326;max-width:520px">
<p>Hola${nombre ? " " + esc(nombre) : ""}:</p>
<p>Te asignaron una tarea en el espacio del equipo Bloom Life.</p>
<h2 style="font-size:18px;margin:16px 0 8px">${esc(titulo)}</h2>
<table style="border-collapse:collapse;font-size:14px">${filas.map(([k, v]) => `<tr><td style="color:#5d6e62;padding:3px 14px 3px 0">${esc(k)}</td><td>${k === "Link" ? `<a href="${esc(v)}">${esc(v)}</a>` : esc(v)}</td></tr>`).join("")}</table>
${detalle ? `<p style="white-space:pre-line;background:#f2f5ee;border-radius:10px;padding:10px 12px;font-size:14px">${esc(detalle)}</p>` : ""}
<p><a href="${esc(link)}" style="display:inline-block;background:#1f3326;color:#f2ec9b;text-decoration:none;padding:10px 18px;border-radius:999px">Ver en el tablero</a></p>
<p style="color:#5d6e62;font-size:12px">Aviso automático del espacio del equipo Bloom Life.</p></div>`;
  const text = `Hola${nombre ? " " + nombre : ""}:\n\nTe asignaron una tarea en el espacio del equipo Bloom Life.\n\n${titulo}\n${filas.map(([k, v]) => `${k}: ${v}`).join("\n")}${detalle ? "\n\n" + detalle : ""}\n\nVer en el tablero: ${link}`;

  try {
    await enviar(persona.mail!, subject, html, text);
    return json({ ok: true });
  } catch (e) {
    await sb.from("avisos").delete().eq("coleccion", coleccion).eq("id", id).eq("responsable", mail);
    const msg = e instanceof Error ? e.message : String(e);
    console.error("avisar-tarea:", msg);
    return json({ error: msg }, msg === "sin_config" ? 503 : 502);
  }
});
