# Listados que Kofin no ofrece, servidos por este complemento (plugin://script.telon/):
#   ?person=<id>                               películas y series de una persona del reparto
#   ?age=<clasificación>&genre=<ids>&unwatched=1   películas hasta esa edad
# Los elementos llevan las rutas y la propiedad kofin.id de Kofin: la ficha y «Reproducir» no notan la diferencia.
from urllib.parse import parse_qsl, quote

import xbmc
import xbmcgui
import xbmcplugin

from .jellyfin import ask, server

KOFIN = 'plugin://plugin.video.kofin/?mode='


def art(item, address):
    url = address + '/Items/' + item['Id'] + '/Images/%s?tag=%s'
    tags = item.get('ImageTags') or {}
    found = {name: url % (kind, tags[kind]) for name, kind in (
        ('poster', 'Primary'), ('thumb', 'Primary'), ('clearlogo', 'Logo'), ('landscape', 'Thumb')) if tags.get(kind)}
    if item.get('BackdropImageTags'):
        found['fanart'] = url % ('Backdrop/0', item['BackdropImageTags'][0])
    return found


def build(item, address):
    series = item['Type'] == 'Series'
    li = xbmcgui.ListItem(item.get('Name', ''), offscreen=True)
    li.setArt(art(item, address))
    li.setProperty('kofin.id', item['Id'])
    tag = li.getVideoInfoTag()
    tag.setMediaType('tvshow' if series else 'movie')
    tag.setTitle(item.get('Name', ''))
    tag.setSortTitle(item.get('SortName', ''))
    tag.setPlot(item.get('Overview') or '')
    tag.setYear(item.get('ProductionYear') or 0)
    tag.setMpaa(item.get('OfficialRating') or '')
    tag.setGenres(item.get('Genres') or [])
    tag.setDateAdded((item.get('DateCreated') or '')[:19].replace('T', ' '))
    if item.get('CommunityRating'):
        tag.setRating(float(item['CommunityRating']))
    user = item.get('UserData') or {}
    tag.setPlaycount((user.get('PlayCount') or 1) if user.get('Played') else 0)
    if series:
        return KOFIN + 'browse&folder=%s&type=series' % item['Id'], li, True
    li.setProperty('IsPlayable', 'true')
    seconds = (item.get('RunTimeTicks') or 0) // 10000000
    tag.setDuration(seconds)
    if seconds:
        tag.setResumePoint((user.get('PlaybackPositionTicks') or 0) / 10000000.0, seconds)
    return KOFIN + 'play&id=' + item['Id'], li, False


def main(argv):
    handle = int(argv[1])
    q = dict(parse_qsl(argv[2].lstrip('?')))
    query = ('&Recursive=true&ImageTypeLimit=1&EnableTotalRecordCount=false'
             '&Fields=Overview,Genres,DateCreated,SortName')
    if q.get('person'):
        query += '&IncludeItemTypes=Movie,Series&PersonIds=' + quote(q['person'])
    else:
        query += '&IncludeItemTypes=Movie&MaxOfficialRating=' + quote(q.get('age', ''))
        if q.get('genre'):
            query += '&GenreIds=' + quote(q['genre'])
        if q.get('unwatched'):
            query += '&IsPlayed=false'
    try:
        address = server()
        unrated = set()
        if not q.get('person'):
            # En MaxOfficialRating Jellyfin incluye lo que no tiene calificación, o una que no entiende. Se pide cuáles
            # son y se quitan; si esto falla no sale nada, mejor que enseñar a un niño lo que no toca
            unrated = {item['Id'] for item in ask('/Items', '&Recursive=true&IncludeItemTypes=Movie&HasParentalRating=false'
                                                  '&EnableImages=false&EnableUserData=false', 'telon_lista.json')['Items']}
        rows = [build(item, address) for item in ask('/Items', query, 'telon_lista.json')['Items'] if item['Id'] not in unrated]
        xbmcplugin.addDirectoryItems(handle, rows, len(rows))
        xbmcplugin.setContent(handle, 'videos' if q.get('person') else 'movies')
        xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
    except Exception as error:
        xbmc.log('Telon: sin listado: %s' % type(error).__name__, xbmc.LOGWARNING)
        xbmcplugin.endOfDirectory(handle, succeeded=False)
