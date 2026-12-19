# Ajusta Kodi y JellyCon una sola vez para que funcionen bien con Telon.
# Lo lanza Home.xml mientras no exista la marca Skin.HasSetting(telon.jcsetup5).
import xbmc
import xbmcaddon

# Izquierda/derecha en el vídeo acumulan 10 s por pulsación (10, 20, 30…). Con la lista por defecto
# cada pulsación salta al siguiente valor (10, 30, 60, 180 s…); pasado el final de la lista, Kodi suma el último.
xbmc.executeJSONRPC('{"jsonrpc":"2.0","id":1,"method":"Settings.SetSettingValue","params":{"setting":"videoplayer.seeksteps","value":[-10,10]}}')
# Sin sonidos al moverse por los menús (se pueden volver a activar en Ajustes › Interfaz › Skin)
xbmc.executeJSONRPC('{"jsonrpc":"2.0","id":1,"method":"Settings.SetSettingValue","params":{"setting":"lookandfeel.soundskin","value":""}}')
# Sin la casilla «..» al principio de los listados (en la TV se vuelve con Atrás)
xbmc.executeJSONRPC('{"jsonrpc":"2.0","id":1,"method":"Settings.SetSettingValue","params":{"setting":"filelists.showparentdiritems","value":false}}')

try:
    jc = xbmcaddon.Addon('plugin.video.jellycon')
    jc.setSetting('use_cached_widget_data', 'true')   # inicio instantáneo tras la primera carga
    jc.setSetting('flatten_single_season', 'false')   # la ficha necesita la lista de temporadas
    jc.setSetting('episode_name_format', '{ItemName}')  # la tarjeta ya muestra la serie; sin repetirla
    jc.setSetting('simple_new_content_check', 'false')  # recargar filas solo si hay contenido nuevo de verdad
    xbmc.executebuiltin('Skin.SetBool(telon.jcsetup5)')
    xbmc.log('Telon: JellyCon configurado', xbmc.LOGINFO)
except Exception as e:  # JellyCon no instalado o API distinta: se reintenta en el próximo inicio
    xbmc.log('Telon: no se pudo configurar JellyCon: %s' % e, xbmc.LOGWARNING)
