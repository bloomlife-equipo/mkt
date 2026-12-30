/**
 * Puente entre el espacio del equipo Bloom Life y Google.
 * - Manda los avisos por mail cuando se asigna una tarea o hay un pago pendiente.
 * - Agenda las reuniones en Google Calendar, con Meet e invitación a cada persona.
 *
 * Se instala una sola vez en script.google.com con la cuenta de Google de la marca.
 * Pasos: google/PASOS.md
 */

const SB_URL = 'https://ttzdyjkmyznemzowqzkj.supabase.co';
const SB_KEY = 'sb_publishable_1eYRjmdM66FqVEyp2xqCPA_UYnrbMoA';
const TZ = 'America/Argentina/Buenos_Aires';
const REMITENTE = 'Bloom Life · Equipo';

function doGet() {
  return salida_({ ok: true, mensaje: 'El puente del espacio del equipo está funcionando.' });
}

function doPost(e) {
  try {
    const p = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    const clave = PropertiesService.getScriptProperties().getProperty('CLAVE') || '';
    if (!clave || p.clave !== clave) return salida_({ ok: false, error: 'La clave no coincide: revisá Ajustes en la página.' });

    if (p.accion === 'probar') return salida_({ ok: true, cuenta: Session.getEffectiveUser().getEmail() });
    if (p.accion === 'mail') return salida_(mail_(p));
    if (p.accion === 'reunion') return salida_(reunion_(p));
    if (p.accion === 'borrarReunion') {
      try { Calendar.Events.remove('primary', String(p.id), { sendUpdates: 'all' }); } catch (err) { /* ya no estaba */ }
      return salida_({ ok: true });
    }
    return salida_({ ok: false, error: 'Acción desconocida' });
  } catch (err) {
    return salida_({ ok: false, error: String((err && err.message) || err) });
  }
}

/* Mails: solo a personas de la lista del equipo (Ajustes → Mails del equipo). */
function mail_(p) {
  const para = String(p.para || '').trim().toLowerCase();
  if (mailsEquipo_().indexOf(para) < 0) return { ok: false, error: 'Ese mail no está en la lista del equipo.' };
  const opciones = {
    to: para,
    subject: String(p.asunto || 'Aviso del espacio del equipo').slice(0, 200),
    htmlBody: String(p.html || ''),
    name: p.de ? String(p.de).slice(0, 60) + ' · Bloom Life' : REMITENTE
  };
  const responder = String(p.responderA || '').trim().toLowerCase();
  if (responder && mailsEquipo_().indexOf(responder) >= 0) opciones.replyTo = responder;
  MailApp.sendEmail(opciones);
  return { ok: true };
}

/* Reuniones: crea o actualiza el evento y manda la invitación (o el aviso del cambio). */
function reunion_(p) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(p.fecha || '')) return { ok: false, error: 'Falta la fecha de la reunión.' };
  const ev = {
    summary: String(p.titulo || 'Reunión').slice(0, 200),
    description: String(p.descripcion || ''),
    attendees: invitados_(p.invitados).map(function (m) { return { email: m }; })
  };
  if (p.lugar) ev.location = String(p.lugar);

  /* Reuniones que se repiten: todas las semanas (1) o cada 2 semanas (2), con fecha de fin opcional. */
  const cada = Number(p.repetir) || 0;
  if (cada > 0) {
    const hasta = /^\d{4}-\d{2}-\d{2}$/.test(p.hasta || '') ? ';UNTIL=' + p.hasta.replace(/-/g, '') + 'T235959Z' : '';
    ev.recurrence = ['RRULE:FREQ=WEEKLY;INTERVAL=' + cada + hasta];
  }

  if (/^\d{1,2}:\d{2}$/.test(p.hora || '')) {
    const ini = sumarMinutos_(p.fecha, p.hora, 0), fin = sumarMinutos_(p.fecha, p.hora, Number(p.min) || 60);
    ev.start = { dateTime: ini, timeZone: TZ };
    ev.end = { dateTime: fin, timeZone: TZ };
  } else {
    ev.start = { date: p.fecha };
    ev.end = { date: sumarMinutos_(p.fecha, '00:00', 24 * 60).slice(0, 10) };
  }

  const pedirMeet = { createRequest: { requestId: Utilities.getUuid(), conferenceSolutionKey: { type: 'hangoutsMeet' } } };
  let hecho = null;
  if (p.id) {
    let actual = null;
    try { actual = Calendar.Events.get('primary', String(p.id)); } catch (err) { actual = null; }
    if (actual && actual.status !== 'cancelled') {
      if (p.meet && !actual.hangoutLink) ev.conferenceData = pedirMeet;
      if (!cada && actual.recurrence && actual.recurrence.length) ev.recurrence = [];
      hecho = Calendar.Events.patch(ev, 'primary', String(p.id), { sendUpdates: 'all', conferenceDataVersion: 1 });
    }
  }
  if (!hecho) {
    if (p.meet) ev.conferenceData = pedirMeet;
    hecho = Calendar.Events.insert(ev, 'primary', { sendUpdates: 'all', conferenceDataVersion: 1 });
  }
  return { ok: true, id: hecho.id, meet: hecho.hangoutLink || '', link: hecho.htmlLink || '' };
}

/* ---------- ayudas ---------- */
function mailsEquipo_() {
  const cache = CacheService.getScriptCache();
  const guardado = cache.get('equipo');
  if (guardado) return JSON.parse(guardado);
  const r = UrlFetchApp.fetch(SB_URL + '/rest/v1/registros?coleccion=eq.config&id=eq.equipo&select=data', {
    headers: { apikey: SB_KEY, Authorization: 'Bearer ' + SB_KEY },
    muteHttpExceptions: true
  });
  let lista = [];
  try { const filas = JSON.parse(r.getContentText() || '[]'); lista = (filas[0] && filas[0].data && filas[0].data.lista) || []; } catch (err) { lista = []; }
  const mails = [];
  lista.forEach(function (x) {
    if (x.mail) mails.push(String(x.mail).trim().toLowerCase());
    (x.otros || []).forEach(function (m) { mails.push(String(m).trim().toLowerCase()); });
  });
  cache.put('equipo', JSON.stringify(mails), 300);
  return mails;
}

function invitados_(lista) {
  const vistos = {}, res = [];
  (Array.isArray(lista) ? lista : []).forEach(function (m) {
    const x = String(m || '').trim().toLowerCase();
    if (/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(x) && !vistos[x]) { vistos[x] = true; res.push(x); }
  });
  return res.slice(0, 40);
}

/* "2026-12-15" + "11:00" + 90 → "2026-12-15T12:30:00" (hora local, sin zona) */
function sumarMinutos_(fecha, hora, minutos) {
  const f = fecha.split('-').map(Number), h = hora.split(':').map(Number);
  const d = new Date(Date.UTC(f[0], f[1] - 1, f[2], h[0], h[1]) + minutos * 60000);
  return d.toISOString().slice(0, 19);
}

function salida_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
