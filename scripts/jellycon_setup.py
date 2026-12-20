# Ajusta Kodi y JellyCon una sola vez para que funcionen bien con Telon.
# Lo lanza Home.xml mientras no exista la marca Skin.HasSetting(telon.jcsetup7).
import xbmc
import xbmcaddon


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

try:
    jc = xbmcaddon.Addon('plugin.video.jellycon')
    jc.setSetting('use_cached_widget_data', 'true')   # inicio instantáneo tras la primera carga
    jc.setSetting('flatten_single_season', 'false')   # la ficha necesita la lista de temporadas
    jc.setSetting('episode_name_format', '{ItemName}')  # la tarjeta ya muestra la serie; sin repetirla
    jc.setSetting('simple_new_content_check', 'false')  # recargar filas solo si hay contenido nuevo de verdad
    xbmc.executebuiltin('Skin.SetBool(telon.jcsetup7)')
    xbmc.log('Telon: JellyCon configurado', xbmc.LOGINFO)
except Exception as e:  # JellyCon no instalado o API distinta: se reintenta en el próximo inicio
    xbmc.log('Telon: no se pudo configurar JellyCon: %s' % e, xbmc.LOGWARNING)
