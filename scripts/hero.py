# Destacado de Inicio, Series y Películas: cada 10 s pasa al siguiente título de la lista oculta
# de la pestaña visible (2180, 2280, 2380). Los botones ‹ › piden un paso con la propiedad
# telon_hero_step (-1 / 1) y este bucle lo hace. En Inicio la lista trae películas y series por
# fecha; aquí se recorren alternadas (película, serie, película…) y, si un tipo se acaba, el resto.
# Solo rotan títulos con imagen de fondo, y como mucho SHOWN.
# Se lanza una sola vez desde Home.xml y acaba con Kodi. No avanza solo si se está mirando:
# foco en sus botones, una ventana encima o fuera de Inicio.
import xbmc
import xbmcgui

import catalog

LISTS = {'home': 2180, '': 2180, 'series': 2280, 'movies': 2380}
ALTERNATE = 2180
SECONDS = 10
SHOWN = 7  # títulos que rotan en el destacado
TICK = 0.2

# Precarga, por turnos: cada paso espera a que acabe de cargar el anterior (Inicio, Series, Películas,
# catálogo de Películas). Así las llamadas a JellyCon no compiten con las filas que se están viendo,
# que en una tele lenta tardaban mucho más. Si algo no carga, se pasa al siguiente al minuto.
# Los dos últimos pasos cargan los primeros títulos del catálogo (catalog.preview_url) en sus cuadrículas
# de Home.xml (1151 y 1152): al entrar ya se ven, y catalog.py pide el resto.
PRELOAD = (('seen_series', (2180, 2101, 2102, 2103)),
           ('seen_movies', (2280, 2201, 2202, 2203)),
           ('telon_cat_pre_movies', (2380, 2301, 2302)),
           ('telon_cat_pre_tvshows', (1151,)))
PRELOAD_MAX = 60

# Serie empezada en el destacado: su próximo episodio sale en la fila «Siguiente» de la pestaña
# (2101 en Inicio, 2201 en Series). Su ruta va a la propiedad telon_hero_resume, que usa el botón
# «Continuar viendo»; vacía si la serie no está empezada.
NEXTUP = {2180: 2101, 2280: 2201}

home = xbmcgui.Window(10000)
cache = {}
resume_cache = {}
started = [0.0]  # cuándo empezó el paso de precarga en curso
home_titles = set()  # los que rotan en Inicio, para no repetirlos en Series y Películas


def label(lid, what):
    return xbmc.getInfoLabel('Container(%d).%s' % (lid, what))


def order(lid):
    """Índices (desde 0) en el orden de paso: solo los que tienen imagen de fondo, alternando
    película y serie en Inicio, y como mucho SHOWN."""
    n = int(label(lid, 'NumItems') or 0)
    key = (n, label(lid, 'ListItemAbsolute(0).Label'), lid != ALTERNATE and frozenset(home_titles))
    if cache.get(lid, (None,))[0] != key:
        ok = [i for i in range(n) if label(lid, 'ListItemAbsolute(%d).Art(fanart)' % i)]
        if lid == ALTERNATE:
            movies = [i for i in ok if label(lid, 'ListItemAbsolute(%d).DBType' % i) != 'tvshow']
            shows = [i for i in ok if i not in movies]
            seq = []
            for i in range(max(len(movies), len(shows))):
                seq += movies[i:i + 1] + shows[i:i + 1]
            seq = seq[:SHOWN]
            if seq:  # fuera de Inicio la lista se vacía: se guarda lo último que rotó allí
                home_titles.clear()
                home_titles.update(label(lid, 'ListItemAbsolute(%d).Label' % i) for i in seq)
        else:
            # en Series y Películas, nada de lo que ya rota en Inicio
            seq = [i for i in ok if label(lid, 'ListItemAbsolute(%d).Label' % i) not in home_titles][:SHOWN]
        cache[lid] = (key, seq)
    return cache[lid][1]


def move(lid, step):
    seq = order(lid)
    if not seq:
        return
    current = int(label(lid, 'CurrentItem') or 1) - 1
    if current in seq:
        target = seq[(seq.index(current) + step) % len(seq)]
    else:  # el que sale al cargar la lista no está entre los elegidos
        target = seq[0] if step >= 0 else seq[-1]
    # «Reproducir» no existe para series: si tiene el foco, pasa antes a «Más información»
    # (si se hace después, el botón ya ha desaparecido y Kodi manda el foco a la primera fila)
    if (xbmc.getCondVisibility('Control.HasFocus(2011)')
            and label(lid, 'ListItemAbsolute(%d).DBType' % target) == 'tvshow'):
        xbmc.executebuiltin('SetFocus(2012)')
        xbmc.sleep(30)
    if target != current:
        home.clearProperty('telon_hero_resume')  # se recalcula para el nuevo en el siguiente paso
        xbmc.executebuiltin('Control.Move(%d,%d)' % (lid, target - current))


def resume_path(lid):
    row = NEXTUP.get(lid)
    if not row or label(lid, 'ListItem.DBType') != 'tvshow':
        return ''
    show = label(lid, 'ListItem.Label')
    n = int(label(row, 'NumItems') or 0)
    key = (show, n, label(row, 'ListItemAbsolute(0).Label'))
    if resume_cache.get(lid, (None,))[0] != key:
        resume_cache[lid] = (key, next((label(row, 'ListItemAbsolute(%d).FileNameAndPath' % i) for i in range(n)
                                        if label(row, 'ListItemAbsolute(%d).TVShowTitle' % i) == show), ''))
    return resume_cache[lid][1]


def preload(elapsed):
    """Marca la siguiente pestaña para precargar cuando la anterior ya tiene su destacado
    y ninguna de sus filas se está actualizando."""
    for prop, rows in PRELOAD:
        if home.getProperty(prop):
            continue
        ready = int(label(rows[0], 'NumItems') or 0) and not any(
            xbmc.getCondVisibility('Container(%d).IsUpdating' % r) for r in rows)
        if ready or elapsed - started[0] > PRELOAD_MAX:
            started[0] = elapsed
            home.setProperty(prop, catalog.preview_url(prop[14:]) if prop.startswith('telon_cat_pre_') else '1')
        return


if not home.getProperty('telon_hero_running'):
    home.setProperty('telon_hero_running', '1')
    monitor = xbmc.Monitor()
    waited = 0.0
    elapsed = 0.0
    try:
        while not monitor.waitForAbort(TICK):
            elapsed += TICK
            preload(elapsed)
            lid = LISTS.get(home.getProperty('tab'))
            if lid:
                # que se vea desde el primer momento uno de los elegidos (y que Inicio
                # apunte los suyos aunque aún no haya rotado)
                seq = order(lid)
                if seq and int(label(lid, 'CurrentItem') or 1) - 1 not in seq:
                    move(lid, 0)
            path = resume_path(lid) if lid else ''
            if home.getProperty('telon_hero_resume') != path:
                home.setProperty('telon_hero_resume', path)
            step = home.getProperty('telon_hero_step')
            if step:
                home.clearProperty('telon_hero_step')
                if lid:
                    move(lid, int(step))
                waited = 0.0
                continue
            waited += TICK
            if waited < SECONDS:
                continue
            waited = 0.0
            if lid and xbmc.getCondVisibility('Window.IsActive(home) + !System.HasActiveModalDialog'
                                               ' + !ControlGroup(2010).HasFocus() + !Control.HasFocus(%d)' % lid):
                move(lid, 1)
    finally:
        home.clearProperty('telon_hero_running')
