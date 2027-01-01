# Destacado de Inicio, Series y Películas: cada 10 s pasa al siguiente título de la lista oculta
# de la pestaña visible (2180, 2280, 2380). Los botones ‹ › piden un paso con la propiedad
# telon_hero_step (-1 / 1) y este bucle lo hace. En Inicio la lista trae películas y series por
# fecha; aquí se recorren alternadas (película, serie, película…) y, si un tipo se acaba, el resto.
# Solo rotan títulos con imagen de fondo, y como mucho SHOWN.
# Se lanza una sola vez desde Home.xml y acaba con Kodi. No avanza solo si se está mirando:
# foco en sus botones, una ventana encima o fuera de Inicio.
import json
import re
from urllib.parse import quote

import xbmc
import xbmcaddon
import xbmcgui

from . import catalog
from .jellyfin import ask, server

LISTS = {'home': 2180, '': 2180, 'series': 2280, 'movies': 2380}
ALTERNATE = 2180
SECONDS = 10  # como mínimo: con una sinopsis larga, lo que tarda en pasar (reading_time)
SHOWN = 7  # títulos que rotan en el destacado
TICK = 0.2

# Cola de carga: toda lista de Inicio espera su turno (propiedad q<id>, de la que depende su ruta en
# Includes_Rows.xml) y se pide de una en una, por orden de lo que antes se ve. Lo de la pestaña que se está
# mirando se adelanta. De una en una, siempre: con Kofin, dos rutas pedidas en el mismo instante cierran Kodi
# (github.com/xbmc/xbmc/issues/21653). Acabado en «b»: segunda ruta de la lista (series, tras las películas).
QUEUE = (('home', '2180'), ('home', '2101'), ('home', '2102'), ('home', '2180b'), ('home', '2103'), ('home', '2103b'),
         ('home', '2105'), ('home', '2105b'), ('home', '2106'), ('home', '2107'),
         ('mylist', '2401'), ('mylist', '2401b'), ('search', '2501'), ('search', '2502'), ('search', '2503'),
         ('series', '2280'), ('series', '2201'), ('series', '2202'), ('series', '2204'),
         ('movies', '2380'), ('movies', '2301'), ('movies', '2302'), ('movies', '2309'),
         ('catalog', '1151'), ('catalog', '1152'))
CATALOG = {'1151': 'movies', '1152': 'tvshows'}  # primeros títulos de los catálogos (catalog.preview_url)
# filas que se piden al bajar: (propiedad con la fila más baja visitada, desde cuál); como «need» en Home.xml
DEPTH = {'2105': ('depth21', 2), '2105b': ('depth21', 2), '2106': ('depth21', 3), '2107': ('depth21', 4),
         '2204': ('depth22', 1), '2309': ('depth23', 1)}
# secciones que se pueden quitar del menú (SkinSettings.xml): pestaña o lista -> ajuste
HIDDEN = {'series': 'noseries', '2106': 'noseries', '1152': 'noseries', 'movies': 'nomovies', '2107': 'nomovies',
          '1151': 'nomovies', 'mylist': 'nomylist', '2105': 'nomylist', '2105b': 'nomylist'}
ONCE = ('2180', '2180b', '2280', '2380', '2106', '2107', '2204', '2309')  # no cambian tras un vídeo
LOAD_MAX = 30  # una lista que no acaba en este tiempo deja pasar a la siguiente

# Serie empezada en el destacado: su próximo episodio sale en la fila «Siguiente» de la pestaña
# (2101 en Inicio, 2201 en Series). Su ruta va a la propiedad telon_hero_resume, que usa el botón
# «Continuar viendo»; vacía si la serie no está empezada.
NEXTUP = {2180: 2101, 2280: 2201}

home = xbmcgui.Window(10000)
cache = {}
resume_cache = {}
loading = {}  # lista pedida que aún carga: clave de QUEUE -> cuándo se pidió
intro_asked = [0.0]  # última vez que se volvió a pedir el destacado (open_intro)
mylist_visits = [0]  # «Mi lista» se vuelve a pedir en cada visita: los favoritos cambian también fuera de Telon
current_tab = ['home', -1.0]  # pestaña mirada y desde cuándo (Inicio, ya al arrancar)
login_seen = [-1.0]  # última vez que se miró si Kofin tiene sesión (watch_login); None: ya no hace falta
play_wait = [None]  # cuándo se pulsó Reproducir en la ficha (DialogVideoInfo.xml)
videos = [0, 0, 0.0]  # vídeos ya recargados, vídeos vistos y segundos desde que paró (reload_rows)
back = {}  # ficha a la que volver al acabar el vídeo (serie, o película si era su tráiler)
movie = {'id': ''}  # película cuyo reparto y tráiler se han pedido (movie_details)
collections = {}  # id de TMDb de cada saga -> id en Jellyfin; se piden una vez (saga_of)
CAST = 20  # personas en la ficha; las mismas que CastItem en DialogVideoInfo.xml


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
        back.update(id=xbmc.getInfoLabel('ListItem.Property(kofin.id)'), stopped=0.0)


def return_to_show():
    """Al acabar el vídeo (1 s parado, por si Kofin enlaza con el siguiente) reabre la ficha de la serie, que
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
    if (label(hero, 'ListItem.Property(kofin.id)') if hero else xbmc.getInfoLabel('ListItem.Property(kofin.id)')) != back['id']:
        back.clear()  # la fila ha cambiado y ya no está ahí
        return
    back['opened'] = 25
    # en el destacado, como si se pulsara «Más información»; en las filas y el catálogo, la tecla de información
    # (OK sobre una película puede estar puesto en reproducir)
    xbmc.executeJSONRPC('{"jsonrpc":"2.0","id":1,"method":"Input.%s"}' % ('Select' if hero else 'Info'))


def movie_details(elapsed):
    """Al abrir la ficha de una película pide su reparto y su tráiler, que las listas de Kofin no traen."""
    if not xbmc.getCondVisibility('Window.IsActive(movieinformation)'):
        if movie.get('failed'):  # al volver a abrirla, otro intento
            movie.clear()
            movie['id'] = ''
        return
    mid = xbmc.getInfoLabel('ListItem.Property(kofin.id)')
    if mid and mid == movie['id'] and movie.get('tmdb') and not loading and not home.getProperty('telon_play_wait'):
        saga_of(movie.pop('tmdb'))  # en otra vuelta, para atender antes «Reproducir»
    if not mid or mid == movie['id'] or not xbmc.getCondVisibility('String.IsEqual(ListItem.DBType,movie)'):
        return
    if movie.get('open') != mid:
        movie.update(open=mid, at=elapsed)
    # Jellyfin tarda 1-2 s la primera vez y mientras este bucle no atiende «Reproducir»: a quien lo pulsa
    # nada más abrir la ficha no se le hace esperar
    elif elapsed - movie['at'] >= 0.5 and not home.getProperty('telon_play_wait'):
        movie.clear()
        movie['id'] = mid
        fetch_movie(mid)


def fetch_movie(mid):
    """Si falla (o una versión de Kofin guarda la sesión de otra forma), la ficha sale sin reparto ni tráiler."""
    try:
        item = ask('/Items', '&ids=%s&fields=People,RemoteTrailers,LocalTrailerCount,ProviderIds' % mid)['Items'][0]  # solo eso: la ficha entera tarda más
        people = cast_of(item, server())
        trailer = trailer_of(item)
    except Exception as error:
        xbmc.log('Telon: sin reparto ni tráiler: %s' % type(error).__name__, xbmc.LOGWARNING)
        movie['failed'] = True
        return
    home.clearProperty('telon_movie')
    for i in range(CAST):
        for name, value in zip(('name', 'role', 'img', 'id'), people[i] if i < len(people) else ('', '', '', '')):
            home.setProperty('telon_cast_%d_%s' % (i + 1, name), value)
    home.setProperty('telon_trailer', trailer)
    home.clearProperty('telon_saga')
    movie['tmdb'] = (item.get('ProviderIds') or {}).get('TmdbCollection')
    home.setProperty('telon_movie', mid)  # lo último: la ficha espera a que sea la suya


def saga_of(tmdb):
    """Ruta de Kofin con las películas de la saga. Jellyfin no dice a qué colección pertenece una película: se
    busca la que tenga el mismo id de TMDb, que es como las crea su complemento TMDb Box Sets."""
    try:
        if not collections:
            for c in ask('/Items', '&IncludeItemTypes=BoxSet&Recursive=true&fields=ProviderIds'
                                   '&EnableImages=false&EnableUserData=false')['Items']:
                collections[(c.get('ProviderIds') or {}).get('Tmdb')] = c['Id']
    except Exception as error:
        xbmc.log('Telon: sin sagas: %s' % type(error).__name__, xbmc.LOGWARNING)
    if tmdb in collections:
        home.setProperty('telon_saga', catalog.plugin_url('boxset', collections[tmdb]))


def cast_of(item, address):
    """(nombre, papel, foto, id): dirección, actores, guion y producción. Quien hace varias cosas sale una vez."""
    crew = {'Director': 20339, 'Writer': 20417, 'Producer': 31047}
    everyone = item.get('People') or []
    groups = [[p for p in everyone if p.get('Type') in kinds]
              for kinds in (('Director',), ('Actor', 'GuestStar'), ('Writer',), ('Producer',))]
    found = {}
    for p in groups[0] + groups[1][:CAST - 5] + groups[2] + groups[3]:
        role = xbmc.getLocalizedString(crew[p['Type']]) if p['Type'] in crew else p.get('Role') or ''
        tag = p.get('PrimaryImageTag')
        entry = found.setdefault(p.get('Id') or p.get('Name'), [p.get('Name') or '', [], (
            '%s/Items/%s/Images/Primary?tag=%s&MaxWidth=200' % (address, p['Id'], tag)) if tag else '', p.get('Id') or ''])
        if role and role not in entry[1]:
            entry[1].append(role)
    return [(name, ', '.join(roles), img, pid) for name, roles, img, pid in found.values()][:CAST]


def trailer_of(item):
    """Ruta que abre el tráiler dentro de Kodi (del servidor, o con el complemento de YouTube) o, en Android, el
    id del vídeo para la aplicación de YouTube. Vacío si no hay o no se puede abrir."""
    if item.get('LocalTrailerCount'):
        local = ask('/Items/%s/LocalTrailers' % item['Id'])
        if local:
            return 'plugin://plugin.video.kofin/?mode=play&id=' + local[0]['Id']
    for t in item.get('RemoteTrailers') or []:
        vid = re.search(r'(?:[?&]v=|youtu\.be/|/embed/)([\w-]{11})', t.get('Url') or '')
        if vid and xbmc.getCondVisibility('System.HasAddon(plugin.video.youtube)'):
            return 'plugin://plugin.video.youtube/play/?video_id=' + vid.group(1)
        if vid and xbmc.getCondVisibility('System.Platform.Android'):
            return vid.group(1)
    return ''


def trailer_requested(elapsed):
    if not home.getProperty('telon_trailer_play'):
        return
    home.clearProperty('telon_trailer_play')
    trailer = home.getProperty('telon_trailer')
    if trailer.startswith('plugin://'):  # como Reproducir, y al acabar se vuelve a la ficha
        back.clear()
        back.update(id=movie['id'], stopped=0.0)
        play_wait[0] = elapsed
        home.setProperty('telon_play_wait', '1')
        home.setProperty('telon_play', trailer + '&auto_resume=0')
    elif trailer:  # Android TV y Fire TV: responde la que esté instalada
        for app in ('com.google.android.youtube.tv', 'com.amazon.firetv.youtube'):
            xbmc.executebuiltin('StartAndroidActivity("%s","android.intent.action.VIEW","",'
                                '"https://www.youtube.com/watch?v=%s")' % (app, trailer))


def reload_rows():
    """Tras un vídeo, las filas que dependen de lo visto vuelven a la cola (wanted usa videos[0]). Solo con
    Inicio a la vista."""
    if xbmc.getCondVisibility('Player.HasVideo'):
        videos[1] = videos[0] + 1
        return
    if (videos[1] != videos[0] and not home.getProperty('kofin.playing.id') and not back and xbmc.getCondVisibility(
            'Window.IsActive(home) + !System.HasActiveModalDialog')):
        videos[2] += TICK
        if videos[2] < 1.5:  # Kofin apunta en el servidor lo visto, en segundo plano
            return
        videos[2] = 0.0
        videos[0] = videos[1]

home_titles = set()  # los que rotan en Inicio, para no repetirlos en Series y Películas


def label(lid, what):
    return xbmc.getInfoLabel('Container(%d).%s' % (lid, what))


def order(lid):
    """Índices (desde 0) en el orden de paso: solo los que tienen imagen de fondo y no están vistos, alternando
    película y serie en Inicio, y como mucho SHOWN."""
    n = int(label(lid, 'NumItems') or 0)
    key = (n, label(lid, 'ListItemAbsolute(0).Label'), lid != ALTERNATE and frozenset(home_titles))
    if cache.get(lid, (None,))[0] != key:
        ok = [i for i in range(n) if label(lid, 'ListItemAbsolute(%d).Art(fanart)' % i)
              and label(lid, 'ListItemAbsolute(%d).PlayCount' % i) in ('', '0')]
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


def reading_time(lid):
    """Segundos que necesita la sinopsis para pasar entera: como <autoscroll> en HeroBlock, más 2 s al final.
    Se ven 2 líneas de unos 55 caracteres."""
    lines = len(label(lid, 'ListItem.Plot')) // 55 + 1
    return min(3 + 2.5 * (lines - 2) + 2, 45) if lines > 2 else 0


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
    """El skin deja en telon_play la ruta de Kofin; si acaba en &auto_resume=0, desde el principio; si no, por
    donde iba. Player.Open y no PlayMedia, que solo reanuda lo que Kodi tiene en su propia base de datos."""
    url = home.getProperty('telon_play')
    if not url:
        return
    home.clearProperty('telon_play')
    path = url.replace('&auto_resume=0', '')
    xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'Player.Open', 'params': {
        'item': {'file': path}, 'options': {'resume': path == url}}}))


def watch_login(elapsed):
    """Sin sesión en Kofin, Inicio invita a conectar (telon_login, NoSession en Includes.xml). Se mira cada segundo
    hasta que la haya, y entonces se vuelve a pedir todo. Si ya hay títulos, hay sesión (por si Kofin la guarda de
    otra forma). Después no se mira más: abrir los ajustes de Kofin cuesta en los aparatos lentos."""
    if login_seen[0] is None or elapsed - login_seen[0] < 1 or loading:
        return
    login_seen[0] = elapsed
    waiting = home.getProperty('telon_login')
    if (int(label(2180, 'NumItems') or 0) or not xbmc.getCondVisibility('System.AddonIsEnabled(plugin.video.kofin)')
            or xbmcaddon.Addon('plugin.video.kofin').getSetting('accessToken')):
        login_seen[0] = None
    elif waiting:
        return
    focused = xbmc.getCondVisibility('ControlGroup(2010).HasFocus()')
    if login_seen[0] is not None:
        home.setProperty('telon_login', '1')
    elif waiting:
        home.clearProperty('telon_login')
        for _, key in QUEUE:
            home.clearProperty(queue_prop(key))
    else:
        return
    if focused:  # el botón que tenía el foco acaba de desaparecer
        xbmc.sleep(50)
        xbmc.executebuiltin('SetFocus(%d)' % (2012 if waiting else 2014))


def open_intro(elapsed):
    """La intro (Home.xml) espera con el telón cerrado a que Kofin dé los primeros títulos. Si responde vacío (al
    encender la tele puede no haber red todavía), se le vuelve a pedir. Sin sesión iniciada o a los 30 s, se abre."""
    if home.getProperty('telon_intro_go') or elapsed < 1:
        return
    if (elapsed > 30 or int(label(2180, 'NumItems') or 0)
            or xbmc.getCondVisibility('Skin.HasSetting(telon.nowait) | Skin.HasSetting(telon.nointro)'
                                      ' | !String.IsEmpty(Window(Home).Property(telon_intro_seen))'
                                      ' | !System.AddonIsEnabled(plugin.video.kofin)')
            or home.getProperty('telon_login')):
        home.setProperty('telon_intro_go', '1')
    elif home.getProperty('q2180b') and not loading and elapsed - intro_asked[0] > 4:
        intro_asked[0] = elapsed
        home.clearProperty('q2180')
        home.clearProperty('q2180b')


def queue_prop(key):
    return 'telon_cat_pre_' + CATALOG[key] if key in CATALOG else 'q' + key


def wanted(tab, key):
    """Valor que debe tener la propiedad de esa lista ahora; vacío si aún no toca pedirla."""
    hidden = HIDDEN.get(key) or HIDDEN.get(tab)  # sección quitada del menú: no se pide
    if hidden and xbmc.getCondVisibility('Skin.HasSetting(telon.%s)' % hidden):
        return ''
    if key in CATALOG:
        return catalog.preview_url(CATALOG[key])
    if tab in ('mylist', 'search') and home.getProperty('tab') != tab:
        return ''  # ocultas en las demás pestañas: Kodi no las cargaría
    if tab == 'search':
        return quote(xbmc.getInfoLabel('Skin.String(telon.search)'))
    if key in DEPTH and int(home.getProperty(DEPTH[key][0]) or 0) < DEPTH[key][1]:
        return ''
    if key in ONCE:
        return '1'
    value = '%d-%s' % (videos[0] + 1, home.getProperty('telon_changed'))  # lo cambiado en «Más…» (mas.py)
    if key[:4] in ('2105', '2401'):
        value += '-%s-%d' % (home.getProperty('telon_favs'), mylist_visits[0] if tab == 'mylist' else 0)
    return value


def still_loading(key, elapsed):
    """Pedida y sin terminar. Una lista vacía no avisa: se da por acabada si a los 1,5 s no está cargando."""
    since, lid = loading[key], int(key[:4])
    if elapsed - since < LOAD_MAX and (xbmc.getCondVisibility('Container(%d).IsUpdating' % lid)
                                       or (elapsed - since < 1.5 and not int(label(lid, 'NumItems') or 0))):
        return True
    del loading[key]
    return False


def load_next(elapsed):
    """Pide la siguiente lista de la cola cuando no hay otra cargando."""
    if not xbmc.getInfoLabel('Skin.String(telon.search)'):  # búsqueda nueva: fuera los resultados anteriores
        for key in ('2501', '2502', '2503'):
            home.clearProperty('q' + key)
    # la pestaña cuenta como «mirada» tras medio segundo en ella: al pasar por encima no se pide nada
    tab = home.getProperty('tab') or 'home'
    if tab != current_tab[0]:
        current_tab[:] = [tab, elapsed]
        mylist_visits[0] += tab == 'mylist'
    if elapsed - current_tab[1] < 0.5:
        return
    if tab != 'search' and xbmc.getCondVisibility('!Skin.HasSetting(telon.keepsearch) + !String.IsEmpty(Skin.String(telon.search))'):
        xbmc.executebuiltin('Skin.Reset(telon.search)')
    if any([still_loading(key, elapsed) for key in list(loading)]):
        return
    # con una ficha u otra ventana delante, la cola espera: allí también se piden listas (temporadas, géneros)
    if xbmc.getCondVisibility('!Window.IsActive(home) | System.HasActiveModalDialog | Player.HasVideo'
                              ' | Container(1151).IsUpdating | Container(1152).IsUpdating'):
        return
    pending = [(t, key, value) for t, key in QUEUE for value in [wanted(t, key)]
               if value and home.getProperty(queue_prop(key)) != value]
    if not home.getProperty('telon_intro_go'):  # aún sin respuesta de Kofin (open_intro): solo el destacado
        pending = [p for p in pending if p[1][:4] == '2180']
    if not pending:
        return
    t, key, value = next((p for p in pending if p[0] == tab), pending[0])
    if t in ('home', 'series', 'movies'):
        home.setProperty('seen_' + t, '1')  # su pestaña pasa a «visible» (transparente) para que Kodi la cargue
    if key in CATALOG:
        catalog.order_props(CATALOG[key])
    home.setProperty(queue_prop(key), value)
    loading[key] = elapsed


class Seeks(xbmc.Player):
    """Cuánto ha saltado el vídeo, para la barra (SeekStep en Includes.xml). Player.SeekOffset, de Kodi,
    sale vacío en el primer salto de cada vídeo."""
    left = 0.0  # lo que le queda al texto (la barra se ve 3 s)

    def onPlayBackSeek(self, time, offset):
        s = int(round(abs(offset) / 1000.0))
        text = '%d s' % s if s < 60 else '%d min' % (s // 60) if s % 60 == 0 else '%d:%02d' % divmod(s, 60)
        home.setProperty('telon_seek', ('-' if offset < 0 else '+') + text)
        self.left = 3.0


def main():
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
                close_info_on_play(elapsed)  # antes: play_requested no vuelve hasta que Kofin responde
                trailer_requested(elapsed)
                play_requested()
                movie_details(elapsed)
                return_to_show()
                reload_rows()
                watch_login(elapsed)  # antes de load_next: con una lista cargando no mira
                load_next(elapsed)
                open_intro(elapsed)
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
                if waited < SECONDS or lid and waited < reading_time(lid):
                    continue
                waited = 0.0
                if lid and xbmc.getCondVisibility('Window.IsActive(home) + !System.HasActiveModalDialog'
                                                   ' + !ControlGroup(2010).HasFocus() + !Control.HasFocus(%d)' % lid):
                    move(lid, 1)
        finally:
            home.clearProperty('telon_hero_running')
