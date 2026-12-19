# Destacado de Inicio, Series y Películas: cada 10 s pasa al siguiente título de la lista oculta
# de la pestaña visible (2180, 2280, 2380). Los botones ‹ › piden un paso con la propiedad
# telon_hero_step (-1 / 1) y este bucle lo hace. En Inicio la lista trae películas y series por
# fecha; aquí se recorren alternadas (película, serie, película…) y, si un tipo se acaba, el resto.
# Solo rotan títulos con imagen de fondo, y como mucho SHOWN.
# Se lanza una sola vez desde Home.xml y acaba con Kodi. No avanza solo si se está mirando:
# foco en sus botones, una ventana encima o fuera de Inicio.
import xbmc
import xbmcgui

LISTS = {'home': 2180, '': 2180, 'series': 2280, 'movies': 2380}
ALTERNATE = 2180
SECONDS = 10
SHOWN = 7  # títulos que rotan en el destacado
TICK = 0.2

# Precarga de Series y Películas: cada una espera a que acabe de cargar la anterior (Inicio,
# luego Series). Así las llamadas a JellyCon no compiten con las filas que se están viendo,
# que en una tele lenta tardaban mucho más. Si algo no carga, se precarga igual al minuto.
PRELOAD = (('seen_series', (2180, 2101, 2102, 2103)), ('seen_movies', (2280, 2201, 2202, 2203)))
PRELOAD_MAX = 60

home = xbmcgui.Window(10000)
cache = {}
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
        xbmc.executebuiltin('Control.Move(%d,%d)' % (lid, target - current))


def preload(elapsed):
    """Marca la siguiente pestaña para precargar cuando la anterior ya tiene su destacado
    y ninguna de sus filas se está actualizando."""
    for prop, rows in PRELOAD:
        if home.getProperty(prop):
            continue
        ready = int(label(rows[0], 'NumItems') or 0) and not any(
            xbmc.getCondVisibility('Container(%d).IsUpdating' % r) for r in rows)
        if ready or elapsed > PRELOAD_MAX:
            home.setProperty(prop, '1')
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
