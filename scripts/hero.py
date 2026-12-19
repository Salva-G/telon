# Rota el destacado de Inicio, Series y Películas: cada 10 s avanza un título la lista oculta
# de la pestaña visible (2180, 2280, 2380). Se lanza una sola vez desde Home.xml y acaba con Kodi.
# No avanza si se está mirando: foco en sus botones, una ventana encima o fuera de Inicio.
import xbmc
import xbmcgui

LISTS = {'home': 2180, '': 2180, 'series': 2280, 'movies': 2380}
SECONDS = 10

home = xbmcgui.Window(10000)
if not home.getProperty('telon_hero_running'):
    home.setProperty('telon_hero_running', '1')
    monitor = xbmc.Monitor()
    try:
        while not monitor.waitForAbort(SECONDS):
            tab = home.getProperty('tab')
            if tab not in LISTS:
                continue
            if xbmc.getCondVisibility('Window.IsActive(home) + !System.HasActiveModalDialog'
                                      ' + !ControlGroup(2010).HasFocus() + !Control.HasFocus(%d)' % LISTS[tab]):
                xbmc.executebuiltin('Control.Move(%d,1)' % LISTS[tab])
    finally:
        home.clearProperty('telon_hero_running')
