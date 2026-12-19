# Ajusta JellyCon una sola vez para que funcione bien con Telón.
# Lo lanza Home.xml mientras no exista la marca Skin.HasSetting(telon.jcsetup).
import xbmc
import xbmcaddon

try:
    jc = xbmcaddon.Addon('plugin.video.jellycon')
    jc.setSetting('use_cached_widget_data', 'true')   # inicio instantáneo tras la primera carga
    jc.setSetting('flatten_single_season', 'false')   # la ficha necesita la lista de temporadas
    xbmc.executebuiltin('Skin.SetBool(telon.jcsetup)')
    xbmc.log('Telón: JellyCon configurado', xbmc.LOGINFO)
except Exception as e:  # JellyCon no instalado o API distinta: se reintenta en el próximo inicio
    xbmc.log('Telón: no se pudo configurar JellyCon: %s' % e, xbmc.LOGWARNING)
