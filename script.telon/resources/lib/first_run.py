# Propone una sola vez los ajustes de Kodi con los que Telon va mejor, y solo los cambia si se acepta.
# Lo lanza Home.xml mientras no exista la marca Skin.HasSetting(telon.setup8).
import json

import xbmc
import xbmcaddon
import xbmcgui

SETTINGS = (
    # Izquierda/derecha en el vídeo, como en el skin de Kodi: cada pulsación seguida salta al siguiente
    # valor (10 s, 30 s, 1 min, 5 min, 10 min, 30 min; pasado el final, suma 30 min). «Seguida» = antes de
    # 1,5 s (Kodi trae 0,75 s, poco para el mando de la tele).
    ('videoplayer.seeksteps', [-1800, -600, -300, -60, -30, -10, 10, 30, 60, 300, 600, 1800]),
    ('videoplayer.seekdelay', 1500),
    ('lookandfeel.soundskin', ''),  # sin sonidos al moverse por los menús
    ('filelists.showparentdiritems', False),  # sin la casilla «..» al principio de los listados
    ('locale.use24hourclock', '24hours'),
)


def main():
    home = xbmcgui.Window(10000)
    if home.getProperty('telon_setup'):  # ya está preguntando
        return
    home.setProperty('telon_setup', '1')
    monitor = xbmc.Monitor()
    try:
        # cuando acaba la intro, no encima de ella
        while not home.getProperty('telon_intro_go'):
            if monitor.waitForAbort(0.5):
                return
        if monitor.waitForAbort(3):
            return
        text = xbmcaddon.Addon().getLocalizedString
        if xbmcgui.Dialog().yesno('Telon', text(32000)):
            for name, value in SETTINGS:
                xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'Settings.SetSettingValue',
                                                'params': {'setting': name, 'value': value}}))
        if not monitor.abortRequested():
            xbmc.executebuiltin('Skin.SetBool(telon.setup8)')
    finally:
        home.clearProperty('telon_setup')