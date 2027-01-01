# Ajusta Kodi una sola vez para que funcione bien con Telon.
# Lo lanza Home.xml mientras no exista la marca Skin.HasSetting(telon.setup8).
import xbmc


def kodi_setting(name, value):
    xbmc.executeJSONRPC('{"jsonrpc":"2.0","id":1,"method":"Settings.SetSettingValue","params":{"setting":"%s","value":%s}}' % (name, value))


# Izquierda/derecha en el vídeo, como en el skin de Kodi: cada pulsación seguida salta al siguiente
# valor (10 s, 30 s, 1 min, 5 min, 10 min, 30 min; pasado el final, suma 30 min). «Seguida» = antes de
# 1,5 s (Kodi trae 0,75 s, poco para el mando de la tele).
kodi_setting('videoplayer.seeksteps', '[-1800,-600,-300,-60,-30,-10,10,30,60,300,600,1800]')
kodi_setting('videoplayer.seekdelay', '1500')
# Sin sonidos al moverse por los menús (se pueden volver a activar en Ajustes › Interfaz › Skin)
kodi_setting('lookandfeel.soundskin', '""')
# Sin la casilla «..» al principio de los listados (en la TV se vuelve con Atrás)
kodi_setting('filelists.showparentdiritems', 'false')
# Hora en 24 h (la región España de Kodi la da en 12 h, con AM/PM): reloj y «Termina a las» del reproductor
kodi_setting('locale.use24hourclock', '"24hours"')

xbmc.executebuiltin('Skin.SetBool(telon.setup8)')
