# Ajusta JellyCon una sola vez para que funcione bien con Telón.
# Lo lanza Home.xml mientras no exista la marca Skin.HasSetting(telon.jcsetup3).
import xbmc
import xbmcaddon

try:
    jc = xbmcaddon.Addon('plugin.video.jellycon')
    jc.setSetting('use_cached_widget_data', 'true')   # inicio instantáneo tras la primera carga
    jc.setSetting('flatten_single_season', 'false')   # la ficha necesita la lista de temporadas
    jc.setSetting('episode_name_format', '{ItemName}')  # la tarjeta ya muestra la serie; sin repetirla
    jc.setSetting('simple_new_content_check', 'false')  # recargar filas solo si hay contenido nuevo de verdad
    xbmc.executebuiltin('Skin.SetBool(telon.jcsetup3)')
    xbmc.log('Telón: JellyCon configurado', xbmc.LOGINFO)
except Exception as e:  # JellyCon no instalado o API distinta: se reintenta en el próximo inicio
    xbmc.log('Telón: no se pudo configurar JellyCon: %s' % e, xbmc.LOGWARNING)
