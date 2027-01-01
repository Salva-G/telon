# «Más…» de la ficha: un menú encima de ella (el de Kodi solo se abre sobre la lista, y había que cerrarla).
# Lo que se elige lo hace Kofin; aquí se espera a que Jellyfin lo tenga para volver a pedir las filas (hero.py, wanted).
import xbmc
import xbmcgui

from .jellyfin import ask

MONITOR = xbmc.Monitor()

L = xbmc.getLocalizedString
HOME = xbmcgui.Window(10000)


def state(mid):
    user = ask('/Items', '&ids=' + mid, 'telon_mas.json')['Items'][0].get('UserData') or {}
    return bool(user.get('IsFavorite')), bool(user.get('Played')), bool(user.get('PlaybackPositionTicks'))


def menu():
    mid = xbmc.getInfoLabel('ListItem.Property(kofin.id)')
    before = state(mid)
    favorite, played, started = before
    options = []
    if not xbmc.getCondVisibility('Skin.HasSetting(telon.nomylist)'):
        options.append((L(31051 if favorite else 31050), 'unfavorite' if favorite else 'favorite', 'telon_favs'))
    options.append((L(16104 if played else 16103), 'unwatched' if played else 'watched', 'telon_changed'))
    if started:
        options.append((L(38209), 'resetresume', 'telon_changed'))
    i = xbmcgui.Dialog().contextmenu([o[0] for o in options])
    if i < 0:
        return
    text, mode, counter = options[i]
    xbmc.executebuiltin('RunPlugin(plugin://plugin.video.kofin/?mode=%s&id=%s)' % (mode, mid))
    for _ in range(20):
        if MONITOR.waitForAbort(0.3):
            return
        if state(mid) != before:
            HOME.setProperty(counter, str(int(HOME.getProperty(counter) or 0) + 1))
            xbmcgui.Dialog().notification('Telon', text, xbmcgui.NOTIFICATION_INFO, 2000, False)
            return


def main():
    try:
        menu()
    except Exception as error:
        xbmc.log('Telon: «Más» no disponible: %s' % type(error).__name__, xbmc.LOGWARNING)
        xbmcgui.Dialog().notification('Telon', L(31052), xbmcgui.NOTIFICATION_WARNING, 3000)
