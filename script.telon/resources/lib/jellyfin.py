# Consultas a Jellyfin con la sesión de Kofin.
import json
from urllib.parse import quote

import xbmcaddon
import xbmcvfs


def server():
    return xbmcaddon.Addon('plugin.video.kofin').getSetting('serverAddress').rstrip('/')


def ask(path, query='', temp='telon.json'):
    """La hace Kodi (xbmcvfs), sin cargar los módulos de Kofin: eso ocupaba Python y retrasaba «Reproducir» (con
    kofin2, en la tele, los vídeos no se abrían). temp: uno por script, que pueden coincidir."""
    kofin = xbmcaddon.Addon('plugin.video.kofin')
    url = '%s%s?userId=%s%s|Authorization=%s&Accept=application/json&connection-timeout=5' % (
        server(), path, kofin.getSetting('userId'), query,
        quote('MediaBrowser Token="%s"' % kofin.getSetting('accessToken'), safe=''))
    temp = 'special://temp/' + temp  # File.read() no lee nada si el servidor no dice el tamaño; copy sí
    try:
        if not xbmcvfs.copy(url, temp):
            raise OSError('sin respuesta')
        with xbmcvfs.File(temp) as f:
            return json.loads(f.read())
    finally:
        xbmcvfs.delete(temp)
