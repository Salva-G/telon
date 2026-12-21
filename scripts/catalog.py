# Catálogo completo al estilo Netflix: se abre todo, lo último añadido primero, y se filtra con los botones.
# Es una capa de Inicio (xml/Includes_Catalog.xml): la cuadrícula de cada tipo (GRIDS) carga la ruta de
# telon_cat_url_<tipo>, o si está vacía la precarga de hero.py (preview_url, los primeros títulos).
#   catalog.py open,movies|tvshows  -> abre todo, sin filtros (desde las pestañas)
#   catalog.py genre                -> cambia el género de la cuadrícula abierta
#   catalog.py sort                 -> cambia el campo de orden (se recuerda)
#   catalog.py dir                  -> alterna ascendente / descendente (se recuerda)
#   catalog.py age                  -> filtro por edad (se recuerda)
#   catalog.py decade               -> filtro por década (se recuerda)
#   catalog.py unwatched            -> alterna «solo no vistas» (se recuerda)
#   catalog.py surprise             -> un título al azar con los filtros elegidos y su ficha
# Las rutas son GET_CONTENT de JellyCon, igual que las filas del inicio (xml/Includes_Rows.xml).
# sort=none: JellyCon deja a Kodi el orden que da Jellyfin (si no, Kodi reordena por título).
import json
import re
import sys
import time
import unicodedata
from urllib.parse import quote, unquote

import xbmc
import xbmcgui

HOME = xbmcgui.Window(10000)
L = xbmc.getLocalizedString

# media_type de Kodi -> (tipo en Jellyfin, tipo para el listado de géneros de JellyCon, título)
KINDS = {'movies': ('Movie', 'movie', 20342), 'tvshows': ('Series', 'tvshow', 36903)}
# (texto, SortBy, SortOrder); el primero es el orden por defecto
SORTS = [(556, 'SortName', 'Ascending'),
         (20382, 'DateCreated', 'Descending'),
         (562, 'ProductionYear,SortName', 'Descending'),
         (563, 'CommunityRating', 'Descending')]


def prop(name, value=None):
    if value is None:
        return HOME.getProperty('telon_cat_' + name)
    HOME.setProperty('telon_cat_' + name, value)


def genres(kind):
    """Géneros de la biblioteca: [(nombre, id)]. Se guardan durante la sesión (pedirlos cuesta 1-2 s)."""
    cached = prop('genres_' + kind)
    if cached:
        return json.loads(cached)
    path = 'plugin://plugin.video.jellycon/?mode=GENRES&item_type=' + KINDS[kind][1]
    xbmc.executebuiltin('ActivateWindow(busydialognocancel)')
    try:
        res = json.loads(xbmc.executeJSONRPC(json.dumps({
            'jsonrpc': '2.0', 'id': 1, 'method': 'Files.GetDirectory',
            'params': {'directory': path, 'media': 'files'}})))
    finally:
        xbmc.executebuiltin('Dialog.Close(busydialognocancel)')
    # Jellyfin guarda los géneros tal cual se los dio la fuente de metadatos: hay repetidos
    # («Comedia» y «Comedy») y TMDb deja algunos de series en inglés («Sci-Fi & Fantasy»).
    # Se traducen al idioma de Kodi y se juntan en una sola entrada que pide todos sus ids.
    names = GENRE_NAMES.get(xbmc.getLanguage(xbmc.ISO_639_1), {})
    merged = {}
    for item in res.get('result', {}).get('files') or []:
        m = re.search(r'GenreIds=([0-9a-fA-F]+)', unquote(unquote(item.get('file', ''))))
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
    i = xbmcgui.Dialog().select(L(KINDS[kind][2]), [o[0] for o in options], preselect=pre)
    return options[i] if i >= 0 else None


# Edad: (clasificación máxima en Jellyfin, años). Jellyfin entiende las clasificaciones españolas
# (ES-APTA, ES-7…) y las compara también con las de otros países. Con una edad elegida se dejan
# fuera los títulos sin clasificar, para que no se cuelen en un filtro infantil.
AGES = [('', None), ('ES-APTA', 0), ('ES-7', 7), ('ES-12', 12), ('ES-16', 16)]


def age_label(i):
    years = AGES[i][1]
    if years is None:
        return L(31031)                      # Todas las edades
    if years == 0:
        return L(31032)                      # Todos los públicos
    return L(31033).replace('{0}', str(years))  # Hasta N años


def setting(name, count):
    """Índice guardado (sort, age): primero el de esta sesión, si no el del skin. Fuera de rango -> 0."""
    raw = prop(name) or xbmc.getInfoLabel('Skin.String(telon.%s)' % name)
    try:
        return min(max(int(raw or 0), 0), count - 1)
    except ValueError:
        return 0


def save(name, value):
    """Para esta sesión (inmediato) y para la siguiente (Skin.SetString no es inmediato)."""
    prop(name, str(value))
    xbmc.executebuiltin('Skin.SetString(telon.%s,%s)' % (name, value))


# Década: año de inicio; 0 = anteriores a 1980; None = todas. Se filtra con Years= de Jellyfin.
DECADES = [None, 2020, 2010, 2000, 1990, 1980, 0]


def decade_label(i):
    d = DECADES[i]
    if d is None:
        return L(31040)                           # Todas
    if d == 0:
        return L(31036).replace('{0}', '1980')    # Antes de 1980
    return L(31035).replace('{0}', str(d))        # Años 2020


def decade_years(i):
    d = DECADES[i]
    years = range(1900, 1980) if d == 0 else range(d, d + 10)
    return ','.join(str(y) for y in years)


def direction(s):
    """Orden efectivo: el elegido con el botón, o el natural del campo (A-Z, lo más nuevo primero…)."""
    d = prop('dir') or xbmc.getInfoLabel('Skin.String(telon.dir)')
    return d if d in ('Ascending', 'Descending') else SORTS[s][2]


# Orden al entrar en el catálogo: lo último añadido primero (índice en SORTS y sentido)
DEFAULT_SORT = 1
DEFAULT_DIR = 'Descending'


def query(kind, by, order):
    return ('/Users/{userid}/Items?Recursive=true&IsMissing=false&ImageTypeLimit=1&Fields={field_filters}'
            '&IncludeItemTypes=%s&SortBy=%s&SortOrder=%s' % (KINDS[kind][0], by, order))


def plugin_url(q, kind):
    return 'plugin://plugin.video.jellycon/?url=%s&mode=GET_CONTENT&media_type=%s&sort=none' % (quote(q, safe=''), kind)


GRIDS = {'movies': 1151, 'tvshows': 1152}
PREVIEW = 60  # títulos que hero.py precarga desde Inicio; el resto se pide al entrar


def default_url(kind):
    """Lo que pide el catálogo al entrar: todo, lo último añadido primero."""
    return plugin_url(query(kind, SORTS[DEFAULT_SORT][1], DEFAULT_DIR), kind)


def preview_url(kind):
    """Los primeros títulos de default_url, para que el catálogo salga al momento."""
    return plugin_url(query(kind, SORTS[DEFAULT_SORT][1], DEFAULT_DIR) + '&Limit=%d' % PREVIEW, kind)


def show(kind, genre, surprise=False):
    """Abre (o sustituye) la cuadrícula con los filtros y el orden actuales.
    surprise: un solo título al azar entre los que cumplen los filtros, y se abre su ficha."""
    s = setting('sort', len(SORTS))
    a = setting('age', len(AGES))
    dec = setting('decade', len(DECADES))
    unwatched = setting('unwatched', 2)
    order = direction(s)
    by = 'Random' if surprise else SORTS[s][1]
    q = query(kind, by, order)
    if genre[1]:
        q += '&GenreIds=' + genre[1]
    if AGES[a][0]:
        q += '&MaxOfficialRating=%s&HasParentalRating=true' % AGES[a][0]
    if DECADES[dec] is not None:
        q += '&Years=' + decade_years(dec)
    if unwatched or surprise:  # «Sorpréndeme» elige siempre entre lo no visto
        q += '&IsPlayed=false'
    if surprise:
        q += '&Limit=1'
    url = plugin_url(q, kind)
    if surprise:
        url += '&n=%d' % int(time.time() * 1000)  # ruta distinta cada vez: Kodi no reutiliza la anterior
    prop('genre_id', genre[1])
    title = L(KINDS[kind][2]) + ('  ·  ' + genre[0] if genre[1] else '')
    prop('title', title + ('  ·  ' + L(31039) if surprise else ''))
    prop('decade_label', decade_label(dec))
    prop('unwatched_label', L(31038 if unwatched else 31037))
    prop('genre', genre[0])
    prop('sort_label', L(SORTS[s][0]))  # «sort» es el índice (save). Solo el campo: «Ordenar por: …» no cabía en la fila
    prop('age_label', age_label(a))
    prop('dir_label', L(584 if order == 'Ascending' else 585))
    grid = GRIDS[kind]
    prop('url_' + kind, url)
    # si queda filtrado, Atrás vuelve a pedir todo (Includes_Catalog.xml)
    prop('full_' + kind, default_url(kind))
    prop('filtered_' + kind, '' if url == default_url(kind) else '1')
    prop('kind', kind)  # ya están los textos: se ven los filtros
    if surprise:
        # cuando llegue el título (la lista pasa a tener uno solo), foco en la cuadrícula y abrir su ficha
        for _ in range(75):
            xbmc.sleep(200)
            if xbmc.getCondVisibility('!Container(%d).IsUpdating + Integer.IsEqual(Container(%d).NumItems,1)' % (grid, grid)):
                # la cuadrícula tarda un instante en aceptar el foco: se reintenta hasta ver la ficha
                for _ in range(15):
                    xbmc.executebuiltin('SetFocus(%d,0)' % grid)
                    xbmc.sleep(150)
                    if xbmc.getCondVisibility('Control.HasFocus(%d)' % grid):
                        HOME.setProperty('plugin.video.jellycon-jellycon_info_fallback', '99999999999')  # ver DialogVideoInfo.xml
                        xbmc.executebuiltin('Action(Info)')
                        xbmc.sleep(500)
                        if xbmc.getCondVisibility('Window.IsActive(movieinformation)'):
                            back_to_grid(kind, genre)
                            break
                break
        else:
            xbmcgui.Dialog().notification(L(31039), L(31041), xbmcgui.NOTIFICATION_INFO, 3000)
    else:
        focus_grid(kind)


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
        xbmc.sleep(200)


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


# hero.py importa este módulo (default_url): sin argumentos no hace nada
args = (sys.argv[1] if len(sys.argv) > 1 else '').split(',') + sys.argv[2:]
action = args[0] if __name__ == '__main__' else ''
if action == 'open' and len(args) > 1 and args[1] in KINDS:
    # Al entrar, todo el catálogo, lo último añadido primero; los filtros se eligen después con los botones
    for name, value in (('sort', DEFAULT_SORT), ('dir', DEFAULT_DIR), ('age', 0), ('decade', 0), ('unwatched', 0)):
        save(name, value)
    show(args[1], (L(593), ''))
elif action == 'genre' and prop('kind') in KINDS:
    g = pick_genre(prop('kind'))
    if g:
        show(prop('kind'), g)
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
elif action == 'decade' and prop('kind') in KINDS:
    i = xbmcgui.Dialog().select(L(31034), [decade_label(n) for n in range(len(DECADES))],
                                preselect=setting('decade', len(DECADES)))
    if i >= 0:
        save('decade', i)
        show(prop('kind'), (prop('genre'), prop('genre_id')))
elif action == 'unwatched' and prop('kind') in KINDS:
    save('unwatched', 0 if setting('unwatched', 2) else 1)
    show(prop('kind'), (prop('genre'), prop('genre_id')))
elif action == 'surprise' and prop('kind') in KINDS:
    show(prop('kind'), (prop('genre'), prop('genre_id')), surprise=True)
elif action == 'age' and prop('kind') in KINDS:
    i = xbmcgui.Dialog().select(L(31030), [age_label(n) for n in range(len(AGES))],
                                preselect=setting('age', len(AGES)))
    if i >= 0:
        save('age', i)
        show(prop('kind'), (prop('genre'), prop('genre_id')))
