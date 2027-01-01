# Catálogo completo al estilo Netflix: se abre todo, lo último añadido primero, y se filtra con los botones.
# Es una capa de Inicio (xml/Includes_Catalog.xml): la cuadrícula de cada tipo (GRIDS) carga la ruta de
# telon_cat_url_<tipo>, o si está vacía la precarga de hero.py (preview_url, los primeros títulos).
#   catalog,open,movies|tvshows  -> abre todo, sin filtros (desde las pestañas)
#   catalog,genre                -> cambia el género de la cuadrícula abierta
#   catalog,sort                 -> cambia el campo de orden (se recuerda)
#   catalog,dir                  -> alterna ascendente / descendente (se recuerda)
#   catalog,unwatched            -> alterna «solo no vistas» (se recuerda; quita el género)
#   catalog,surprise             -> un título al azar con los filtros elegidos y su ficha
#   catalog,sets                 -> las sagas (colecciones de Jellyfin); otra vez, vuelve a las películas
#   catalog,set                  -> las películas de la saga enfocada, por año
#   catalog,person,<n>           -> desde la ficha, películas y series de la persona n del reparto
#   catalog,back                 -> Atrás: de una saga a la lista de sagas, y de ahí a las películas; de una
#                                      persona, a donde se estaba antes de abrir la ficha
#   catalog,age                  -> filtro por edad, en Películas (se recuerda)
#   catalog,default              -> ajuste del skin: orden con el que se abre Películas
# Rutas de Kofin: admiten un solo filtro (género o no vistas; con edad, el listado es de este complemento: listing.py) y siempre vienen por título, así que
# el orden y el límite los pone Kodi con los atributos de <content> (order_props).
import json
import re
import time
import unicodedata

import xbmc
import xbmcgui

MONITOR = xbmc.Monitor()

HOME = xbmcgui.Window(10000)
L = xbmc.getLocalizedString

KINDS = {'movies': 20342, 'tvshows': 36903}  # tipo en Kofin -> título
# (texto, sortby de Kodi, sentido natural)
SORTS = [(556, 'sorttitle', 'Ascending'),
         (20382, 'dateadded', 'Descending'),
         (562, 'year', 'Descending'),
         (563, 'rating', 'Descending')]


def prop(name, value=None):
    if value is None:
        return HOME.getProperty('telon_cat_' + name)
    HOME.setProperty('telon_cat_' + name, value)


def genres(kind):
    """Géneros de la biblioteca: [(nombre, id)]. Se guardan durante la sesión (pedirlos cuesta 1-2 s)."""
    cached = prop('genres_' + kind)
    if cached:
        return json.loads(cached)
    xbmc.executebuiltin('ActivateWindow(busydialognocancel)')
    try:
        res = json.loads(xbmc.executeJSONRPC(json.dumps({
            'jsonrpc': '2.0', 'id': 1, 'method': 'Files.GetDirectory',
            'params': {'directory': plugin_url(kind, 'genres'), 'media': 'files'}})))
    finally:
        xbmc.executebuiltin('Dialog.Close(busydialognocancel)')
    # Jellyfin guarda los géneros tal cual se los dio la fuente de metadatos: hay repetidos
    # («Comedia» y «Comedy») y TMDb deja algunos de series en inglés («Sci-Fi & Fantasy»).
    # Se traducen al idioma de Kodi y se juntan en una sola entrada que pide todos sus ids.
    names = GENRE_NAMES.get(xbmc.getLanguage(xbmc.ISO_639_1), {})
    merged = {}
    for item in res.get('result', {}).get('files') or []:
        m = re.search(r'genre-([0-9a-fA-F]+)', item.get('file', ''))
        if not m:
            continue
        label = item.get('label', '')
        for name in names.get(label.lower(), [label]):
            merged.setdefault(name.lower(), [name, []])[1].append(m.group(1))
    found = sorted(((n, ','.join(ids)) for n, ids in merged.values()), key=lambda g: sort_key(g[0]))
    if found:
        prop('genres_' + kind, json.dumps(found))
    return found


def sort_key(text):
    """Orden alfabético sin que las tildes manden «Bélica» al final."""
    return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()


# Idioma de Kodi -> {género tal como llega (en minúsculas): [nombre(s) que se muestran]}.
# Un género compuesto se reparte en dos («Action & Adventure» sale en Acción y en Aventura).
GENRE_NAMES = {
    'es': {
        'action': ['Acción'], 'adventure': ['Aventura'], 'action & adventure': ['Acción', 'Aventura'],
        'animation': ['Animación'], 'children': ['Infantil'], 'kids': ['Infantil'],
        'comedy': ['Comedia'], 'crime': ['Crimen'], 'documentary': ['Documental'],
        'family': ['Familia'], 'fantasy': ['Fantasía'], 'fantástico': ['Fantasía'],
        'science fiction': ['Ciencia ficción'], 'sci-fi': ['Ciencia ficción'],
        'sci-fi & fantasy': ['Ciencia ficción', 'Fantasía'],
        'history': ['Historia'], 'horror': ['Terror'], 'music': ['Música'], 'mystery': ['Misterio'],
        'war': ['Bélica'], 'war & politics': ['Bélica', 'Política'], 'politics': ['Política'],
        'news': ['Noticias'], 'reality': ['Telerrealidad'], 'soap': ['Telenovela'],
        'talk': ['Entrevistas'], 'sport': ['Deporte'], 'sports': ['Deporte'],
        'tv movie': ['Película de TV'], 'thriller': ['Suspense'],
    },
}


def pick_genre(kind):
    """Devuelve (nombre, id) o None si se cancela. «Todos» tiene id vacío."""
    options = [(L(593), '')] + genres(kind)
    current = prop('genre_id') if prop('kind') == kind else ''
    pre = next((i for i, o in enumerate(options) if o[1] == current), 0)
    i = xbmcgui.Dialog().select(L(KINDS[kind]), [o[0] for o in options], preselect=pre)
    return options[i] if i >= 0 else None


# Edad: clasificación española hasta la que se filtra (Jellyfin traduce las de otros países) y años
AGES = [('', None), ('ES-APTA', 0), ('ES-7', 7), ('ES-12', 12), ('ES-16', 16)]


def age_label(i):
    years = AGES[i][1]
    return L(31031) if years is None else L(31032) if years == 0 else L(31033).replace('{0}', str(years))


def setting(name, count):
    """Índice guardado (sort, unwatched): primero el de esta sesión, si no el del skin. Fuera de rango -> 0."""
    raw = prop(name) or xbmc.getInfoLabel('Skin.String(telon.%s)' % name)
    try:
        return min(max(int(raw or 0), 0), count - 1)
    except ValueError:
        return 0


def save(name, value):
    """Para esta sesión (inmediato) y para la siguiente (Skin.SetString no es inmediato)."""
    prop(name, str(value))
    xbmc.executebuiltin('Skin.SetString(telon.%s,%s)' % (name, value))


def direction(s):
    """Orden efectivo: el elegido con el botón, o el natural del campo (A-Z, lo más nuevo primero…)."""
    d = prop('dir') or xbmc.getInfoLabel('Skin.String(telon.dir)')
    return d if d in ('Ascending', 'Descending') else SORTS[s][2]


RECENT = 1  # en SORTS: lo último añadido primero


def default_sort(kind):
    """Orden al entrar en el catálogo (índice en SORTS, sentido): lo último añadido o, en Películas, el elegido en
    los ajustes del skin."""
    raw = xbmc.getInfoLabel('Skin.String(telon.defsort)') if kind == 'movies' else ''
    s = int(raw) if raw in ('0', '1', '2', '3') else RECENT
    return s, SORTS[s][2]


def plugin_url(kind, folder):
    return 'plugin://plugin.video.kofin/?mode=browse&type=%s&folder=%s' % (kind, folder)


def order_props(kind, by='', order='', limit=10000):
    """Orden (si no se dice, el de entrada) y límite de la cuadrícula (Includes_Catalog.xml)."""
    s, way = default_sort(kind)
    prop('defby_' + kind, SORTS[s][1])  # los que repone Atrás
    prop('deforder_' + kind, way.lower())
    by, order = by or SORTS[s][1], order or way
    prop('by_' + kind, by)
    prop('order_' + kind, order.lower())
    prop('limit_' + kind, str(limit))


GRIDS = {'movies': 1151, 'tvshows': 1152}


def default_url(kind):
    """Lo que pide el catálogo al entrar: todo."""
    return plugin_url(kind, 'all')


def preview_url(kind):
    """Los primeros títulos de default_url, para que el catálogo salga al momento. Kofin solo sabe dar los últimos
    añadidos: con otro orden de entrada se precarga todo."""
    return plugin_url(kind, 'recent') if default_sort(kind)[0] == RECENT else default_url(kind)


def show(kind, genre, surprise=False):
    """Abre (o sustituye) la cuadrícula con los filtros y el orden actuales.
    surprise: un solo título al azar entre los que cumplen los filtros, y se abre su ficha."""
    s = setting('sort', len(SORTS))
    unwatched = setting('unwatched', 2)
    order = direction(s)
    age = setting('age', len(AGES)) if kind == 'movies' else 0
    if age:
        url = 'plugin://script.telon/?age=%s&genre=%s%s' % (
            AGES[age][0], genre[1], '&unwatched=1' if unwatched or (surprise and not genre[1]) else '')
    elif genre[1]:
        url = plugin_url(kind, 'genre-' + genre[1])
    else:  # «Sorpréndeme» elige entre lo no visto, salvo con un género
        url = plugin_url(kind, 'unwatched' if unwatched or surprise else 'all')
    if surprise:
        url += '&n=%d' % int(time.time() * 1000)  # ruta distinta cada vez: Kodi no reutiliza la anterior
    prop('genre_id', genre[1])
    title = L(KINDS[kind]) + ('  ·  ' + genre[0] if genre[1] else '')
    prop('title', title + ('  ·  ' + L(31039) if surprise else ''))
    prop('age_label', age_label(age))
    prop('unwatched_label', L(31038 if unwatched else 31037))
    prop('genre', genre[0])
    prop('sort_label', L(SORTS[s][0]))  # «sort» es el índice (save). Solo el campo: «Ordenar por: …» no cabía en la fila
    prop('dir_label', L(584 if order == 'Ascending' else 585))
    grid = GRIDS[kind]
    if surprise:
        order_props(kind, 'random', order, 1)
    else:
        order_props(kind, SORTS[s][1], order)
    prop('url_' + kind, url)
    # si queda filtrado, Atrás vuelve a pedir todo (Includes_Catalog.xml)
    prop('full_' + kind, default_url(kind))
    prop('filtered_' + kind, '' if (url, s, order) == (default_url(kind),) + default_sort(kind) else '1')
    prop('sets', '')
    prop('wait', '')
    prop('kind', kind)  # ya están los textos: se ven los filtros
    if surprise:
        # cuando llegue el título (la lista pasa a tener uno solo), foco en la cuadrícula y abrir su ficha
        for _ in range(75):
            if MONITOR.waitForAbort(0.2):
                return
            if xbmc.getCondVisibility('!Container(%d).IsUpdating + Integer.IsEqual(Container(%d).NumItems,1)' % (grid, grid)):
                # la cuadrícula tarda un instante en aceptar el foco: se reintenta hasta ver la ficha
                for _ in range(15):
                    xbmc.executebuiltin('SetFocus(%d,0)' % grid)
                    if MONITOR.waitForAbort(0.15):
                        return
                    if xbmc.getCondVisibility('Control.HasFocus(%d)' % grid):
                        xbmc.executebuiltin('Action(Info)')
                        if MONITOR.waitForAbort(0.5):
                            return
                        if xbmc.getCondVisibility('Window.IsActive(movieinformation)'):
                            back_to_grid(kind, genre)
                            break
                break
        else:
            xbmcgui.Dialog().notification(L(31039), L(31041), xbmcgui.NOTIFICATION_INFO, 3000)
    else:
        focus_grid(kind)


def show_sets(url='', title='', pos=0):
    """Sagas en la cuadrícula de Películas: la lista (sin url) o las películas de una. telon_cat_sets dice cuál
    de las dos se ve (list, one); mientras no esté vacía, Includes_Catalog.xml esconde los filtros."""
    grid = GRIDS['movies']
    prop('title', title or L(31048))
    order_props('movies', 'year' if url else 'sorttitle', 'ascending')
    prop('url_movies', url or plugin_url('movies', 'sets'))
    prop('filtered_movies', '1')
    prop('sets', 'one' if url else 'list')
    # Kodi enseña lo anterior hasta que llega lo nuevo: entonces, foco en la primera (o en la saga de la que se sale)
    loaded = '%sString.IsEqual(Container(%d).ListItemAbsolute(0).DBType,set) + Integer.IsGreater(Container(%d).NumItems,0)' % (
        '!' if url else '', grid, grid)
    wanted = prop('url_movies')
    for _ in range(100):
        if MONITOR.waitForAbort(0.1):
            return
        if prop('url_movies') != wanted or HOME.getProperty('telon_catalog') != 'movies':
            return
        if xbmc.getCondVisibility(loaded):
            xbmc.executebuiltin('SetFocus(%d,%d,absolute)' % (grid, pos))
            return


def reset(kind):
    """Sin filtros y con el orden de entrada."""
    s, way = default_sort(kind)
    for name, value in (('sort', s), ('dir', way), ('unwatched', 0), ('age', 0)):
        save(name, value)


def show_person(n):
    """Cierra la ficha y enseña en la cuadrícula de Películas lo que hay de esa persona (telon_cat_sets = person)."""
    pid, name = (HOME.getProperty('telon_cast_%s_%s' % (n, what)) for what in ('id', 'name'))
    if not pid:
        return
    grid = GRIDS['movies']
    xbmc.executebuiltin('Dialog.Close(movieinformation,true)', True)
    for _ in range(20):
        if not xbmc.getCondVisibility('Window.IsActive(movieinformation)'):
            break
        if MONITOR.waitForAbort(0.05):
            return
    if prop('sets') != 'person':  # de una persona a otra, Atrás sigue yendo al principio
        prop('person_from', HOME.getProperty('telon_catalog'))
        prop('person_focus', xbmc.getInfoLabel('System.CurrentControlID'))
    prop('wait', '1')  # lo anterior no se ve mientras llega lo suyo
    prop('title', name)
    prop('sets', 'person')
    prop('kind', 'movies')
    prop('filtered_movies', '1')
    order_props('movies', 'year', 'descending')
    url = 'plugin://script.telon/?person=' + pid
    prop('url_movies', url)
    HOME.setProperty('telon_catalog', 'movies')
    for i in range(300):
        if prop('url_movies') != url or not prop('wait'):  # Atrás, u otra persona
            return
        # el foco, fuera de lo de debajo y de la cuadrícula, que aún tiene lo anterior
        if not xbmc.getCondVisibility('Control.HasFocus(1169)'):
            xbmc.executebuiltin('SetFocus(1169)')
        if MONITOR.waitForAbort(0.1):
            return
        if i > 4 and not xbmc.getCondVisibility('Container(%d).IsUpdating' % grid):
            break
    if prop('url_movies') != url or not prop('wait'):
        return
    prop('wait', '')
    if xbmc.getCondVisibility('Integer.IsGreater(Container(%d).NumItems,0)' % grid):
        xbmc.executebuiltin('SetFocus(%d,0,absolute)' % grid)


def leave_person():
    prop('wait', '')
    if prop('person_from') == 'movies':
        show('movies', (prop('genre') or L(593), prop('genre_id')))
        return
    HOME.setProperty('telon_catalog', prop('person_from'))
    xbmc.executebuiltin('SetFocus(%s)' % (prop('person_focus') or '9000'))
    reset('movies')
    show('movies', (L(593), ''))  # la cuadrícula, como estaba, para la próxima vez


def focus_grid(kind):
    """Si la cuadrícula estaba vacía al abrir (la precarga aún no había llegado), Kodi no le dio el foco:
    se le da en cuanto tenga algo, si el catálogo sigue abierto y el foco no está ya en sus botones."""
    grid = GRIDS[kind]
    for _ in range(100):
        if (HOME.getProperty('telon_catalog') != kind
                or xbmc.getCondVisibility('Control.HasFocus(%d) | ControlGroup(1160).HasFocus() | Control.HasFocus(1167)' % grid)):
            return
        if xbmc.getCondVisibility('Integer.IsGreater(Container(%d).NumItems,0)' % grid):
            xbmc.executebuiltin('SetFocus(%d,0)' % grid)
        if MONITOR.waitForAbort(0.2):
            return


def back_to_grid(kind, genre):
    """Al cerrar la ficha de «Sorpréndeme» (o al acabar lo que se reprodujo desde ella),
    vuelve la cuadrícula completa con los filtros, en vez de la lista de un solo título."""
    monitor = xbmc.Monitor()
    info = 'Window.IsActive(movieinformation)'
    for _ in range(30):                          # que llegue a abrirse
        if xbmc.getCondVisibility(info) or monitor.waitForAbort(0.1):
            break
    busy = lambda: xbmc.getCondVisibility(info) or xbmc.getCondVisibility('Player.HasMedia')
    while True:
        while busy():
            if monitor.waitForAbort(0.3):
                return
        if monitor.waitForAbort(1.5):            # «Reproducir» tarda un poco en arrancar
            return
        if not busy():
            break
    if '&n=' in prop('url_' + kind):   # seguimos en la lista del azar
        show(kind, genre)


def main(args):
    action = args[0] if args else ''
    if action == 'open' and len(args) > 1 and args[1] in KINDS:
        # Al entrar, todo el catálogo, lo último añadido primero; los filtros se eligen después con los botones
        reset(args[1])
        show(args[1], (L(593), ''))
    elif action == 'genre' and prop('kind') in KINDS:
        g = pick_genre(prop('kind'))
        if g:
            if g[1]:
                save('unwatched', 0)  # Kofin no combina los dos
            show(prop('kind'), g)
    elif action == 'age' and prop('kind') == 'movies':
        i = xbmcgui.Dialog().select(L(31030), [age_label(n) for n in range(len(AGES))], preselect=setting('age', len(AGES)))
        if i >= 0:
            save('age', i)
            show('movies', (prop('genre'), prop('genre_id')))
    elif action == 'default':
        i = xbmcgui.Dialog().select(L(31057), [L(s[0]) for s in SORTS], preselect=default_sort('movies')[0])
        if i >= 0:
            xbmc.executebuiltin('Skin.SetString(telon.defsort,%d)' % i)
    elif action == 'person' and len(args) > 1:
        show_person(args[1])
    elif action == 'sort' and prop('kind') in KINDS:
        i = xbmcgui.Dialog().select(L(550).replace('{0:s}', '').strip(' :'), [L(s[0]) for s in SORTS],
                                    preselect=setting('sort', len(SORTS)))
        if i >= 0:
            save('sort', i)
            save('dir', 'auto')  # al cambiar de campo, su orden natural (A-Z, lo más nuevo primero…)
            show(prop('kind'), (prop('genre'), prop('genre_id')))
    elif action == 'dir' and prop('kind') in KINDS:
        current = direction(setting('sort', len(SORTS)))
        save('dir', 'Descending' if current == 'Ascending' else 'Ascending')
        show(prop('kind'), (prop('genre'), prop('genre_id')))
    elif action == 'unwatched' and prop('kind') in KINDS:
        on = not setting('unwatched', 2)
        save('unwatched', int(on))
        show(prop('kind'), (L(593), '') if on else (prop('genre'), prop('genre_id')))
    elif action == 'surprise' and prop('kind') in KINDS:
        show(prop('kind'), (prop('genre'), prop('genre_id')), surprise=True)
    elif action == 'set' and prop('sets') == 'list':
        item = 'Container(%d).' % GRIDS['movies']
        prop('sets_pos', xbmc.getInfoLabel(item + 'CurrentItem'))
        show_sets(xbmc.getInfoLabel(item + 'ListItem.FolderPath'), xbmc.getInfoLabel(item + 'ListItem.Label'))
    elif action == 'back' and prop('sets') == 'person':
        leave_person()
    elif action == 'back' and prop('sets') == 'one':
        show_sets(pos=int(prop('sets_pos') or 1) - 1)
    elif action in ('sets', 'back') and prop('kind') == 'movies':
        if prop('sets'):
            show('movies', (prop('genre'), prop('genre_id')))
        else:
            show_sets()
