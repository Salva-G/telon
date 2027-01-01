# Abre la ficha de la película enfocada en «De la misma saga» (DialogVideoInfo.xml, lista 5004).
# Kodi solo tiene una ficha y no sabe abrir otra desde ella: se cierra la actual y se abre una con una copia
# de ese elemento, hecha con lo que la ficha usa. Al cerrarla se vuelve a donde se estaba antes de la primera.
import xbmc
import xbmcgui

MONITOR = xbmc.Monitor()


def get(what):
    return xbmc.getInfoLabel('Container(5004).ListItem.' + what)


def number(text, kind=int):
    try:
        return kind(text.replace(',', '.'))
    except ValueError:
        return kind(0)


def main():
    li = xbmcgui.ListItem(get('Label'), path=get('FileNameAndPath'))
    li.setArt({name: get('Art(%s)' % name) for name in ('poster', 'fanart', 'clearlogo')})
    li.setProperty('kofin.id', get('Property(kofin.id)'))
    li.setProperty('IsPlayable', 'true')
    tag = li.getVideoInfoTag()
    tag.setMediaType('movie')
    tag.setTitle(get('Title') or get('Label'))
    tag.setPlot(get('Plot'))
    tag.setYear(number(get('Year')))
    tag.setMpaa(get('Mpaa'))
    tag.setRating(number(get('Rating'), float))
    tag.setGenres([g for g in get('Genre').split(' / ') if g])
    tag.setDirectors([d for d in get('Director').split(' / ') if d])
    tag.setPlaycount(number(get('PlayCount')))
    seconds = number(get('Duration(mins)')) * 60
    tag.setDuration(seconds)
    if seconds and number(get('PercentPlayed')):  # para «Reanudar»; el punto exacto lo sabe Kofin
        tag.setResumePoint(seconds * number(get('PercentPlayed')) / 100.0, seconds)

    info = 'Window.IsActive(movieinformation)'
    xbmc.executebuiltin('Dialog.Close(movieinformation)')
    for _ in range(30):
        if not xbmc.getCondVisibility(info):
            break
        if MONITOR.waitForAbort(0.1):
            return
    xbmcgui.Dialog().info(li)
