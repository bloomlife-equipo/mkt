#!/usr/bin/env python3
"""
Sincroniza Instagram (vía Metricool) con el espacio del equipo.

Uso:
    python3 sync/instagram.py metricool.json            # aplica los cambios
    python3 sync/instagram.py metricool.json --prueba   # muestra qué haría, sin guardar

metricool.json trae las filas tal cual las devuelve Metricool (ver sync/LEEME.md):
    posts               IGPO02, IGPO06, IGPO07, IGPO03, IGPO13, IGPO08, IGPO14, IGPO15, IGPO27
    reels               IGRE02, IGRE06, IGRE03, IGRE10, IGRE07, IGRE11, IGRE23, IGRE12, IGRE21
    historias           IGST02, IGST06, IGST07, IGST10
    competidores        IGCO02, IGCO07, IGCO10
    posts_competidores  IGCP01, IGCP11, IGCP04, IGCP06, IGCP07, IGCP08
    reels_competidores  IGCR01, IGCR04, IGCR03, IGCR06, IGCR07, IGCR08

Qué hace:
1. Cada publicación de @bloomlife.arg se une a la tarea de Redes con la misma fecha de
   publicación y el mismo formato. Si hay una sola, la tarea queda en Hecho con el link y
   las métricas. Las que ya estaban unidas actualizan sus métricas.
2. Las publicaciones que no encuentran tarea quedan en una lista para asignarlas a mano
   desde la página (Contenido → Redes).
3. Para cada influencer cargada como competidor en Metricool, busca sus publicaciones que
   nombran a Bloom Life o usan su código, guarda los resultados y, si estaba Confirmada o
   con Producto enviado, la pasa a Publicó.
"""
import json, os, re, ssl, sys, urllib.request
from datetime import datetime, timezone, timedelta

SB_URL = os.environ.get('SB_URL', 'https://ttzdyjkmyznemzowqzkj.supabase.co')
SB_KEY = os.environ.get('SB_KEY', 'sb_publishable_1eYRjmdM66FqVEyp2xqCPA_UYnrbMoA')
AUTOR = 'Instagram (automático)'
ART = timezone(timedelta(hours=-3))
DIAS_SIN_TAREA = 30
CAL_DESDE = '2026-12-01'  # el calendario de Notion se toma desde esta fecha


def _ctx():
    for f in (os.environ.get('SSL_CERT_FILE'), os.path.expanduser('~/.ccr/ca-bundle.crt')):
        if f and os.path.exists(f):
            return ssl.create_default_context(cafile=f)
    return ssl.create_default_context()


def pedir(metodo, ruta, cuerpo=None, extra=None):
    h = {'apikey': SB_KEY, 'Authorization': 'Bearer ' + SB_KEY, 'Content-Type': 'application/json'}
    h.update(extra or {})
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    r = urllib.request.Request(SB_URL + ruta, data=datos, headers=h, method=metodo)
    ctx = _ctx() if SB_URL.startswith('https') else None
    with urllib.request.urlopen(r, context=ctx, timeout=60) as resp:
        t = resp.read().decode()
        return json.loads(t) if t else None


def leer_base():
    filas, desde = [], 0
    while True:
        lote = pedir('GET', f'/rest/v1/registros?select=coleccion,id,data&order=coleccion,id&offset={desde}&limit=1000')
        filas += lote
        if len(lote) < 1000:
            return filas
        desde += 1000


def num(x):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return 0


def fecha(ts):
    s = re.sub(r'\D', '', str(ts or ''))
    return f'{s[:4]}-{s[4:6]}-{s[6:8]}' if len(s) >= 8 else ''


def limpiar_usuario(u):
    return re.sub(r'^@', '', str(u or '').strip().lower()).split('/')[-1]


def publicaciones_propias(m):
    pubs = []
    for r in m.get('posts', []):
        ts, url, tipo, texto, likes, com, alc, guard, comp = (r + [''] * 9)[:9]
        pubs.append({'url': url, 'fecha': fecha(ts), 'ts': str(ts), 'tipo': 'carrusel' if 'CAROUSEL' in str(tipo).upper() else 'post',
                     'texto': str(texto or '')[:300],
                     'met': {'likes': num(likes), 'comentarios': num(com), 'alcance': num(alc), 'guardados': num(guard), 'compartidos': num(comp)}})
    for r in m.get('reels', []):
        ts, url, texto, likes, com, alc, vistas, guard, comp = (r + [''] * 9)[:9]
        pubs.append({'url': url, 'fecha': fecha(ts), 'ts': str(ts), 'tipo': 'reel', 'texto': str(texto or '')[:300],
                     'met': {'likes': num(likes), 'comentarios': num(com), 'alcance': num(alc), 'vistas': num(vistas), 'guardados': num(guard), 'compartidos': num(comp)}})
    for r in m.get('historias', []):
        ts, url, tipo, alc = (r + [''] * 4)[:4]
        pubs.append({'url': url, 'fecha': fecha(ts), 'ts': str(ts), 'tipo': 'historia', 'texto': '', 'met': {'alcance': num(alc)}})
    return [p for p in pubs if p['url'] and p['fecha']]


GENERICAS = {'rr.ss', 'rrss', 'bloom', 'life', 'para', 'nuevas', 'nuevo', 'nueva', 'historias', 'historia', 'carrusel',
             'reel', 'post', 'posteo', 'pieza', 'diciembre', 'noviembre', 'enero'}


def palabras(t):
    return {w for w in re.findall(r'[a-záéíóúñ]+', str(t or '').lower()) if len(w) >= 4 and w not in GENERICAS}


def dias(a, b):
    try:
        return abs((datetime.strptime(a, '%Y-%m-%d') - datetime.strptime(b, '%Y-%m-%d')).days)
    except ValueError:
        return 99


def elegir_tarea(p, tareas):
    """Misma fecha y formato: esa tarea (si es una sola). Si se publicó hasta 2 días antes o después,
    solo cuenta si el texto de la publicación nombra algo del título (producto o tema), y gana la que más coincide."""
    mismo = [i for i, d in tareas.items() if p['tipo'] in FORMATO.get(d.get('formato'), set())]
    exactas = [i for i in mismo if tareas[i].get('publica') == p['fecha']]
    if len(exactas) == 1:
        return exactas[0]
    if exactas:
        return None
    texto = palabras(p.get('texto'))
    puntos = []
    for i in mismo:
        d = tareas[i]
        dd = dias(d.get('publica') or '', p['fecha'])
        comunes = palabras(d.get('titulo')) & texto
        if dd <= 2 and comunes:
            puntos.append((len(comunes) * 10 - dd, i))
    puntos.sort(reverse=True)
    if puntos and (len(puntos) == 1 or puntos[0][0] > puntos[1][0]):
        return puntos[0][1]
    return None


FORMATO = {'Carrusel': {'carrusel'}, 'Post': {'post', 'carrusel'}, 'Reel': {'reel'}, 'Historia': {'historia'},
           'Post único': {'post', 'carrusel'}, 'Post + Encuesta/Quiz': {'post', 'carrusel'}, 'Post + Testimonio UGC': {'post', 'carrusel'},
           'Post especial': {'post', 'carrusel', 'reel'}, 'Solo Historias': {'historia'}}


def caption_de(md):
    """Saca el caption de la página de Notion: lo que está debajo del título que dice "Caption",
    hasta el próximo título. Saltea la línea de instrucciones ("Lo publica ... debajo del carrusel")."""
    lineas, dentro = [], False
    for l in str(md or '').splitlines():
        t = l.strip()
        if t.startswith('#'):
            if dentro:
                break
            dentro = 'caption' in t.lower()
            continue
        if not dentro or t.startswith('Lo publica') or t.startswith('<'+'/content') or t.startswith('<callout'):
            continue
        t = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t)
        t = re.sub(r'</?i>|</?b>|\*\*', '', t)
        lineas.append(t)
    return '\n'.join(lineas).strip()


def desde3(f):
    """Una publicación cuenta para una pieza si salió como mucho 3 días antes de la fecha planeada."""
    try:
        return (datetime.strptime(f, '%Y-%m-%d') - timedelta(days=3)).strftime('%Y-%m-%d')
    except (TypeError, ValueError):
        return '0000'


def parecido(a, b):
    """Cuánto se parecen dos textos (0 a 1), por palabras en común."""
    pa, pb = palabras(a), palabras(b)
    if len(pa) < 4 or len(pb) < 4:
        return 0
    return len(pa & pb) / min(len(pa), len(pb))


def sincronizar(m, filas, hoy=None, notion=None):
    hoy = hoy or datetime.now(ART).strftime('%Y-%m-%d')
    ahora = datetime.now(timezone.utc).isoformat()
    base = {}
    for f in filas:
        base.setdefault(f['coleccion'], {})[f['id']] = f['data'] or {}
    redes = base.get('redes', {})
    cambios = {}  # (coleccion, id) -> data
    informe = {'hechas': [], 'metricas': 0, 'sin_tarea': 0, 'influencers': []}

    def tocar(col, id_, data):
        data = dict(data)
        data['igSync'] = ahora
        cambios[(col, id_)] = data
        return data

    pubs = publicaciones_propias(m)
    por_url = {d.get('igUrl'): i for i, d in redes.items() if d.get('igUrl')}
    sueltas = []
    for p in sorted(pubs, key=lambda x: x['ts']):
        if p['url'] in por_url:
            i = por_url[p['url']]
            d = cambios.get(('redes', i), redes[i])
            if d.get('igMet') != p['met']:
                tocar('redes', i, {**d, 'igMet': p['met']})
                informe['metricas'] += 1
            continue
        i = elegir_tarea(p, {i: d for i, d in redes.items() if not d.get('igUrl') and i not in por_url.values()})
        if i:
            d = redes[i]
            nuevo = {**d, 'igUrl': p['url'], 'igTipo': p['tipo'], 'igFecha': p['fecha'], 'igMet': p['met'],
                     'estado': 'Hecho', 'entregado': d.get('entregado') or p['fecha'], 'editadoPor': AUTOR, 'actualizado': ahora}
            tocar('redes', i, nuevo)
            por_url[p['url']] = i
            informe['hechas'].append(d.get('titulo', i))
        elif p['tipo'] != 'historia':
            sueltas.append({k: p[k] for k in ('url', 'fecha', 'tipo', 'texto', 'met')})

    # Publicaciones sin tarea: se guardan para asignarlas desde la página
    ig = (base.get('config', {}).get('instagram') or {})
    ignorados = set(ig.get('ignorados') or [])
    limite = (datetime.strptime(hoy, '%Y-%m-%d') - timedelta(days=DIAS_SIN_TAREA)).strftime('%Y-%m-%d')
    vistas = {s['url'] for s in sueltas}
    previas = [s for s in (ig.get('sinTarea') or []) if s.get('url') not in vistas and s.get('url') not in por_url]
    sin_tarea = sorted([s for s in sueltas + previas if s['url'] not in ignorados and s['fecha'] >= limite],
                       key=lambda s: s['fecha'], reverse=True)
    informe['sin_tarea'] = len(sin_tarea)
    titulo_de = {u: (cambios.get(('redes', i)) or redes.get(i) or {}).get('titulo', '') for u, i in por_url.items()}

    # Calendario de Notion: nombre, fecha, formato, copy y link de cada pieza; se une con lo publicado
    cal = dict(base.get('calendario') or {})
    for n in (notion or []):
        url = n.get('url') or ''
        mid = re.findall(r'[0-9a-f]{32}', url.replace('-', ''))
        if not mid:
            continue
        cid = mid[-1]
        if ((n.get('fecha') or n.get('date:Fecha:start') or '')[:10] or '9999') < CAL_DESDE:
            continue
        if 'ADS' in str(n.get('Mes') or '').upper():  # los anuncios de Meta Ads no son publicaciones del feed
            continue
        previo = cal.get(cid) or {}
        nuevo = {**previo, 'nombre': n.get('Nombre') or '', 'fecha': (n.get('fecha') or n.get('date:Fecha:start') or '')[:10],
                 'formato': n.get('Formato') or '',
                 'copy': n.get('caption') or caption_de(n.get('contenido')) or n.get('Copy sugerido') or n.get(' Hook') or n.get('Hook') or n.get('Copy o Hook') or n.get('copy') or previo.get('copy') or '',
                 'notionUrl': url.split('?')[0]}
        if nuevo != previo:
            cal[cid] = nuevo
            cambios[('calendario', cid)] = nuevo
    cal_url = {d.get('igUrl'): c for c, d in cal.items() if d.get('igUrl')}
    for p in sorted(pubs, key=lambda x: x['ts']):
        if p['url'] in cal_url:
            c = cal_url[p['url']]
            d = cambios.get(('calendario', c), cal[c])
            if d.get('igMet') != p['met']:
                cambios[('calendario', c)] = {**d, 'igMet': p['met']}
            continue
        libres = {c: {'titulo': d.get('nombre', '') + ' ' + d.get('copy', ''), 'publica': d.get('fecha'), 'formato': d.get('formato')}
                  for c, d in cal.items() if not d.get('igUrl') and c not in cal_url.values()}
        # Primero por el texto: si lo publicado se parece al caption de una pieza (hasta 10 días de diferencia), es esa
        cands = sorted(((parecido(cal[c].get('copy'), p.get('texto')), c) for c in libres
                        if dias(cal[c].get('fecha') or '', p['fecha']) <= 10 and p['fecha'] >= desde3(cal[c].get('fecha'))), reverse=True)
        c = cands[0][1] if cands and cands[0][0] >= 0.5 and (len(cands) == 1 or cands[0][0] - cands[1][0] >= 0.1) else None
        c = c or elegir_tarea(p, libres)
        if c:
            d = cambios.get(('calendario', c), cal[c])
            cambios[('calendario', c)] = {**d, 'igUrl': p['url'], 'igTipo': p['tipo'], 'igFecha': p['fecha'], 'igMet': p['met']}
            cal_url[p['url']] = c
    pieza_de = {u: (cambios.get(('calendario', c)) or cal.get(c) or {}).get('nombre', '') for u, c in cal_url.items()}
    publicaciones = sorted([{**{k: p[k] for k in ('url', 'fecha', 'tipo', 'texto', 'met')}, 'tarea': titulo_de.get(p['url'], ''), 'pieza': pieza_de.get(p['url'], '')}
                            for p in pubs if p['fecha'] >= limite], key=lambda x: x['fecha'], reverse=True)
    cambios[('config', 'instagram')] = {**ig, 'sinTarea': sin_tarea, 'ignorados': sorted(ignorados),
                                        'publicaciones': publicaciones, 'actualizado': ahora}

    # Influencers (cargadas como competidores en Metricool)
    seg = {limpiar_usuario(r[0]): num(r[1]) for r in m.get('competidores', []) if r}
    posts_comp = []
    for clave in ('posts_competidores', 'reels_competidores'):
        for r in m.get(clave, []):
            usuario, url, texto, ts, likes, com = (r + [''] * 6)[:6]
            if url:
                posts_comp.append({'usuario': limpiar_usuario(usuario), 'url': url, 'texto': str(texto or ''), 'fecha': fecha(ts),
                                   'likes': num(likes), 'comentarios': num(com), 'tipo': 'reel' if clave.startswith('reels') else 'post'})
    for i, d in (base.get('influencers') or {}).items():
        if d.get('estado') == 'Descartada' or d.get('clase') == 'ugc':
            continue
        u = limpiar_usuario(d.get('usuario'))
        if not u or (u not in seg and not any(p['usuario'] == u for p in posts_comp)):
            continue
        codigo = str(d.get('codigo') or '').strip().lower()
        desde = d.get('fechaEnvio') or ''
        suyas = [p for p in posts_comp if p['usuario'] == u and p['fecha'] >= desde
                 and (re.search(r'bloom\s*life|bloomlife', p['texto'], re.I) or (codigo and codigo in p['texto'].lower()))]
        previos = {x['url']: x for x in (d.get('igPosts') or [])}
        for p in suyas:
            previos[p['url']] = {k: p[k] for k in ('url', 'fecha', 'tipo', 'likes', 'comentarios')}
        posts = sorted(previos.values(), key=lambda x: x['fecha'])
        nuevo = {**d, 'igPosts': posts}
        if u in seg and seg[u]:
            nuevo['seguidores'] = seg[u]
        if posts and d.get('estado') in ('Confirmada', 'Producto enviado'):
            nuevo.update({'estado': 'Publicó', 'fechaPub': d.get('fechaPub') or posts[0]['fecha'], 'linkPub': d.get('linkPub') or posts[0]['url'],
                          'editadoPor': AUTOR, 'actualizado': ahora})
        if nuevo != d:
            tocar('influencers', i, nuevo)
            informe['influencers'].append(d.get('nombre', i))
    return cambios, informe


def guardar(cambios):
    ahora = datetime.now(timezone.utc).isoformat()
    filas = [{'coleccion': c, 'id': i, 'data': d, 'actualizado': ahora} for (c, i), d in cambios.items()]
    for k in range(0, len(filas), 200):
        pedir('POST', '/rest/v1/registros?on_conflict=coleccion,id', filas[k:k + 200],
              {'Prefer': 'resolution=merge-duplicates,return=minimal'})


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    m = json.load(open(sys.argv[1], encoding='utf-8'))
    for k, v in list(m.items()):
        if isinstance(v, dict) and 'rows' in v:
            m[k] = v['rows']
    notion = json.load(open(sys.argv[2], encoding='utf-8')) if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None
    if isinstance(notion, dict):
        notion = notion.get('results') or notion.get('rows') or []
    cambios, inf = sincronizar(m, leer_base(), notion=notion)
    print(f"Tareas marcadas como hechas: {len(inf['hechas'])}" + (f" ({', '.join(inf['hechas'])})" if inf['hechas'] else ''))
    print(f"Tareas con métricas actualizadas: {inf['metricas']}")
    print(f"Publicaciones sin tarea para asignar: {inf['sin_tarea']}")
    print(f"Piezas del calendario de Notion: {sum(1 for (c, _) in cambios if c == 'calendario')} con cambios")
    print(f"Influencers actualizadas: {len(inf['influencers'])}" + (f" ({', '.join(inf['influencers'])})" if inf['influencers'] else ''))
    if '--prueba' in sys.argv:
        print('Modo prueba: no se guardó nada.')
        return
    guardar(cambios)
    print(f'Guardado: {len(cambios)} registros.')


if __name__ == '__main__':
    main()
