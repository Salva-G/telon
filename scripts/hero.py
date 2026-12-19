# Destacado de Inicio, Series y Películas: cada 10 s pasa al siguiente título de la lista oculta
# de la pestaña visible (2180, 2280, 2380). Los botones ‹ › piden un paso con la propiedad
# telon_hero_step (-1 / 1) y este bucle lo hace. En Inicio la lista trae películas y series por
# fecha; aquí se recorren alternadas (película, serie, película…) y, si un tipo se acaba, el resto.
# Se lanza una sola vez desde Home.xml y acaba con Kodi. No avanza solo si se está mirando:
# foco en sus botones, una ventana encima o fuera de Inicio.
import xbmc
import xbmcgui

LISTS = {'home': 2180, '': 2180, 'series': 2280, 'movies': 2380}
ALTERNATE = 2180
SECONDS = 10
TICK = 0.2

home = xbmcgui.Window(10000)
cache = {}


def label(lid, what):
    return xbmc.getInfoLabel('Container(%d).%s' % (lid, what))


def order(lid):
    """Índices (desde 0) en el orden de paso: alternando película y serie en Inicio."""
    n = int(label(lid, 'NumItems') or 0)
    key = (n, label(lid, 'ListItemAbsolute(0).Label'))
    if cache.get(lid, (None,))[0] != key:
        if lid == ALTERNATE:
            types = [label(lid, 'ListItemAbsolute(%d).DBType' % i) for i in range(n)]
            movies = [i for i, t in enumerate(types) if t != 'tvshow']
            shows = [i for i, t in enumerate(types) if t == 'tvshow']
            seq = []
            for i in range(max(len(movies), len(shows))):
                seq += movies[i:i + 1] + shows[i:i + 1]
        else:
            seq = list(range(n))
        cache[lid] = (key, seq)
    return cache[lid][1]


def move(lid, step):
    seq = order(lid)
    if not seq:
        return
    current = int(label(lid, 'CurrentItem') or 1) - 1
    pos = seq.index(current) if current in seq else 0
    target = seq[(pos + step) % len(seq)]
    # «Reproducir» no existe para series: si tiene el foco, pasa antes a «Más información»
    # (si se hace después, el botón ya ha desaparecido y Kodi manda el foco a la primera fila)
    if (xbmc.getCondVisibility('Control.HasFocus(2011)')
            and label(lid, 'ListItemAbsolute(%d).DBType' % target) == 'tvshow'):
        xbmc.executebuiltin('SetFocus(2012)')
        xbmc.sleep(30)
    if target != current:
        xbmc.executebuiltin('Control.Move(%d,%d)' % (lid, target - current))


if not home.getProperty('telon_hero_running'):
    home.setProperty('telon_hero_running', '1')
    monitor = xbmc.Monitor()
    waited = 0.0
    try:
        while not monitor.waitForAbort(TICK):
            lid = LISTS.get(home.getProperty('tab'))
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
