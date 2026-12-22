# Destacado de Inicio, Series y Películas: cada 10 s pasa al siguiente título de la lista oculta
# de la pestaña visible (2180, 2280, 2380). Los botones ‹ › piden un paso con la propiedad
# telon_hero_step (-1 / 1) y este bucle lo hace. En Inicio la lista trae películas y series por
# fecha; aquí se recorren alternadas (película, serie, película…) y, si un tipo se acaba, el resto.
# Solo rotan títulos con imagen de fondo, y como mucho SHOWN.
# Se lanza una sola vez desde Home.xml y acaba con Kodi. No avanza solo si se está mirando:
# foco en sus botones, una ventana encima o fuera de Inicio.
import json
from urllib.parse import parse_qs, urlparse

import xbmc
import xbmcgui

import catalog

LISTS = {'home': 2180, '': 2180, 'series': 2280, 'movies': 2380}
ALTERNATE = 2180
SECONDS = 10
SHOWN = 7  # títulos que rotan en el destacado
TICK = 0.2

# Cola de carga: cada lista de arriba de las pestañas espera su turno (propiedad q<id>, que su ruta en
# Includes_Rows.xml necesita) y se pide de una en una, por orden de lo que antes se ve: el destacado,
# luego las filas de arriba de Inicio, después Series, Películas y los primeros títulos de los catálogos
# (catalog.preview_url, en las cuadrículas 1151 y 1152). Cada llamada a JellyCon arranca Python y, en una
# tele lenta, varias a la vez se frenan entre sí: de una en una, la primera llega mucho antes.
# Lo de la pestaña que se está mirando se adelanta, aunque haya otra cosa cargando.
# Las filas de más abajo siguen yendo aparte: se piden al bajar (depth, en Includes_Rows.xml).
QUEUE = (('home', 2180), ('home', 2101), ('home', 2102), ('home', 2103),
         ('series', 2280), ('series', 2201), ('series', 2202), ('series', 2203),
         ('movies', 2380), ('movies', 2301), ('movies', 2302),
         ('catalog', 1151), ('catalog', 1152))
CATALOG = {1151: 'movies', 1152: 'tvshows'}
PARALLEL = 2  # llamadas a la vez tras el destacado
LOAD_MAX = 30  # una lista que no acaba en este tiempo deja pasar a la siguiente

# Serie empezada en el destacado: su próximo episodio sale en la fila «Siguiente» de la pestaña
# (2101 en Inicio, 2201 en Series). Su ruta va a la propiedad telon_hero_resume, que usa el botón
# «Continuar viendo»; vacía si la serie no está empezada.
NEXTUP = {2180: 2101, 2280: 2201}

home = xbmcgui.Window(10000)
cache = {}
resume_cache = {}
loading = {}  # listas pedidas que aún cargan: id -> cuándo se pidieron
current_tab = ['home', -1.0]  # pestaña mirada y desde cuándo (Inicio, ya al arrancar)
play_wait = [None]  # cuándo se pulsó Reproducir en la ficha (DialogVideoInfo.xml)
videos = [0, 0, '']  # vídeos ya recargados, vídeos vistos y último aviso de JellyCon (reload_rows)
back = {}  # ficha de serie a la que volver al acabar el vídeo


def close_info_on_play(elapsed):
    """La ficha se queda abierta, con un indicador, hasta que arranca el vídeo; entonces se cierra.
    Si se cierra a mano o el vídeo no llega en 45 s, se quita el indicador."""
    if not home.getProperty('telon_play_wait'):
        play_wait[0] = None
        return
    if play_wait[0] is None:
        play_wait[0] = elapsed
        remember_show()  # ya, no al arrancar: Kodi puede cerrar la ficha antes
    if xbmc.getCondVisibility('Player.HasVideo'):
        if xbmc.getCondVisibility('Window.IsActive(movieinformation)'):
            xbmc.executebuiltin('Dialog.Close(movieinformation)')
        if back:
            back['played'] = True
        home.clearProperty('telon_play_wait')
    elif (elapsed - play_wait[0] > 45
          or not xbmc.getCondVisibility('Window.IsActive(movieinformation)')):
        back.clear()  # no ha llegado a verse nada
        home.clearProperty('telon_play_wait')


def remember_show():
    """Kodi no deja la ficha abierta bajo el vídeo: se apunta de qué serie era para volver a abrirla."""
    back.clear()
    if xbmc.getCondVisibility('String.IsEqual(ListItem.DBType,tvshow)'):
        back.update(id=xbmc.getInfoLabel('ListItem.Property(id)'), stopped=0.0)


def return_to_show():
    """Al acabar el vídeo (1 s parado, por si JellyCon enlaza con el siguiente) reabre la ficha de la serie, que
    en Inicio sigue con el foco. Kodi conserva sus listas en la temporada y el episodio que se veían."""
    if 'played' not in back:
        return
    if back.get('opened'):  # abierta: el foco, al episodio
        back['opened'] -= 1
        if xbmc.getCondVisibility('Window.IsActive(movieinformation) + String.IsEqual('
                                  'Container(5002).ListItemAbsolute(0).TVShowTitle,ListItem.Label)'):
            xbmc.executebuiltin('SetFocus(5002)')
            back.clear()
        elif not back['opened']:
            back.clear()
        return
    if xbmc.getCondVisibility('Player.HasVideo | System.HasActiveModalDialog | !Window.IsActive(home)'):
        back['stopped'] = 0.0
        return
    back['stopped'] += TICK
    if back['stopped'] < 1:
        return
    hero = LISTS.get(home.getProperty('tab')) if xbmc.getCondVisibility('Control.HasFocus(2012)') else None
    if (label(hero, 'ListItem.Property(id)') if hero else xbmc.getInfoLabel('ListItem.Property(id)')) != back['id']:
        back.clear()  # la fila ha cambiado y ya no está ahí
        return
    back['opened'] = 25
    # como si se pulsara OK sobre la serie: vale igual para las filas, el catálogo y el destacado
    xbmc.executeJSONRPC('{"jsonrpc":"2.0","id":1,"method":"Input.Select"}')


def reload_rows():
    """Tras un vídeo, o si JellyCon avisa de un cambio, recarga las filas que dependen de lo visto (las que
    llevan telon_reload en su ruta). Solo con Inicio a la vista: con la ficha abierta harían cola delante de
    sus episodios."""
    if xbmc.getCondVisibility('Player.HasVideo'):
        videos[1] = videos[0] + 1
        return
    new = home.getProperty('plugin.video.jellycon-jellycon_widget_reload')
    if ((new != videos[2] or videos[1] != videos[0]) and not back and xbmc.getCondVisibility(
            'Window.IsActive(home) + !System.HasActiveModalDialog')):
        videos[0], videos[2] = videos[1], new
        home.setProperty('telon_reload', '%s-%d' % (new, videos[0]))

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


def play_requested():
    """Reproducir sin RunPlugin: el skin deja en telon_play la ruta de JellyCon (…?item_id=…&mode=PLAY) y
    aquí se manda la misma orden que manda JellyCon (jellycon_play_action) a su servicio, que ya está en
    marcha. RunPlugin arranca un Python nuevo y carga JellyCon entero solo para mandarla: segundos en la tele."""
    url = home.getProperty('telon_play')
    if not url:
        return
    home.clearProperty('telon_play')
    query = parse_qs(urlparse(url).query)
    item_id = query.get('item_id', [''])[0]
    if query.get('mode', [''])[0] != 'PLAY' or not item_id:
        xbmc.executebuiltin('RunPlugin(%s)' % url)  # otra cosa: como antes
        return
    if xbmc.Player().isPlaying():
        xbmc.Player().stop()  # lo mismo que hace JellyCon antes de reproducir
    info = {'action': 'play', 'item_id': item_id, 'auto_resume': query.get('auto_resume', ['-1'])[0],
            'force_transcode': False, 'media_source_id': '', 'subtitle_stream_index': None,
            'audio_stream_index': None}
    data = json.dumps(info).replace('"', '\\"')
    xbmc.executebuiltin('NotifyAll(plugin.video.jellycon, jellycon_play_action, "[%s]")' % data)


def queue_prop(lid):
    return 'telon_cat_pre_' + CATALOG[lid] if lid in CATALOG else 'q%d' % lid


def still_loading(lid, elapsed):
    """Pedida y sin terminar. Una lista vacía no avisa: se da por acabada si a los 1,5 s no está cargando."""
    since = loading[lid]
    if elapsed - since < LOAD_MAX and (xbmc.getCondVisibility('Container(%d).IsUpdating' % lid)
                                       or (elapsed - since < 1.5 and not int(label(lid, 'NumItems') or 0))):
        return True
    del loading[lid]
    return False


def request(tab, lid, elapsed):
    if tab in ('home', 'series', 'movies'):
        home.setProperty('seen_' + tab, '1')  # su pestaña pasa a «visible» (transparente) para que Kodi la cargue
    home.setProperty(queue_prop(lid), catalog.preview_url(CATALOG[lid]) if lid in CATALOG else '1')
    loading[lid] = elapsed


def load_next(elapsed):
    """Pide la siguiente lista de la cola cuando no hay otra cargando (lo de la pestaña que se mira, siempre)."""
    busy = [lid for lid in list(loading) if still_loading(lid, elapsed)]
    pending = [(tab, lid) for tab, lid in QUEUE if not home.getProperty(queue_prop(lid))]
    if not pending:
        return
    # la pestaña cuenta como «mirada» tras medio segundo en ella: al pasar por encima no se pide nada
    tab = home.getProperty('tab') or 'home'
    if tab != current_tab[0]:
        current_tab[:] = [tab, elapsed]
    if elapsed - current_tab[1] < 0.5:
        return
    mine = [p for p in pending if p[0] == tab]
    if mine:  # lo suyo, de uno en uno, y nada más mientras le quede algo
        if not any(lid for t, lid in QUEUE if t == tab and lid in busy):
            request(mine[0][0], mine[0][1], elapsed)
    elif len(busy) < PARALLEL and 2180 not in busy:  # el destacado de Inicio va solo
        request(pending[0][0], pending[0][1], elapsed)


class Seeks(xbmc.Player):
    """Cuánto ha saltado el vídeo, para la barra (SeekStep en Includes.xml). Player.SeekOffset, de Kodi,
    sale vacío en el primer salto de cada vídeo."""
    left = 0.0  # lo que le queda al texto (la barra se ve 3 s)

    def onPlayBackSeek(self, time, offset):
        s = int(round(abs(offset) / 1000.0))
        text = '%d s' % s if s < 60 else '%d min' % (s // 60) if s % 60 == 0 else '%d:%02d' % divmod(s, 60)
        home.setProperty('telon_seek', ('-' if offset < 0 else '+') + text)
        self.left = 3.0

if not home.getProperty('telon_hero_running'):
    home.setProperty('telon_hero_running', '1')
    monitor = xbmc.Monitor()
    seeks = Seeks()  # hay que guardarlo para que Kodi le avise
    waited = 0.0
    elapsed = 0.0
    was_hidden = False
    try:
        while not monitor.waitForAbort(TICK):
            elapsed += TICK
            play_requested()
            close_info_on_play(elapsed)
            return_to_show()
            reload_rows()
            load_next(elapsed)
            seeks.left -= TICK
            if seeks.left < 0:
                home.clearProperty('telon_seek')  # que el próximo salto no empiece con el texto de este
            if xbmc.getCondVisibility('Window.IsActive(fullscreenvideo)'):
                continue  # el destacado no se ve, y calcularlo retrasa el aviso de los saltos
            lid = LISTS.get(home.getProperty('tab'))
            # tras un vídeo abierto desde el destacado, Kodi deja el foco en su lista oculta: al botón
            # (dos pasos seguidos, para no estorbar a «Más información», que pasa por ella)
            hidden = bool(lid) and xbmc.getCondVisibility(
                'Window.IsActive(home) + !System.HasActiveModalDialog + Control.HasFocus(%d)' % lid)
            if hidden and was_hidden:
                xbmc.executebuiltin('SetFocus(2012)')
            was_hidden = hidden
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
