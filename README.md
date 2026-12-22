# Telon — skin de Kodi para Jellyfin con JellyCon

Skin para Android TV y Fire TV con funcionamiento tipo plataforma de streaming. Todo el contenido se carga desde JellyCon, sin pasar por sus menús. Funciona en Kodi 21 (Omega) y en Kodi 22 (Piers).

## Qué hace

- **Inicio** con menú superior (Inicio, Series, Películas, Mi lista y Buscar) y filas horizontales. Cada fila es un widget de JellyCon o una consulta propia a Jellyfin.
- **Bloque principal**: fondo, logo o título, año, clasificación, duración, nota y sinopsis del elemento seleccionado.
- **Intro**: al arrancar Kodi, el logo sobre un telón que se abre (menos de 3 s), con la versión del skin debajo. Va encima de Inicio, así que las filas se cargan mientras dura; solo sale la primera vez que se abre Inicio tras arrancar Kodi (no al volver a Inicio ni al retomar Kodi desde segundo plano en Android). Se puede quitar en los ajustes del skin.
- **Destacado**: arriba, en Inicio, Series y Películas, uno de 7 títulos con imagen de fondo que cambia cada 10 s: en Inicio lo más reciente, películas y series alternadas; en Series las series con contenido nuevo y en Películas las películas recientes, sin repetir las de Inicio (`scripts/hero.py`). No sale nada visto entero; lo empezado sí, con «Continuar viendo»: en una película, en lugar de «Reproducir»; en una serie, si su próximo episodio está en la fila «Continuar viendo», que lo reproduce. Además, «Reproducir» (no en series) y «Más información». Mientras el foco está en esos botones no cambia; izquierda en el primero y derecha en el último pasan al destacado anterior o al siguiente; unas flechas ‹ › a los lados lo indican mientras el foco está en los botones.
- **Catálogo completo, como en Netflix**: al pulsar OK sobre «Series» o «Películas» (o en «Ver todas» al final de sus filas) se abre la cuadrícula con todo, lo último añadido primero y sin filtros. Bajo el título, una fila de botones: género; edad (todas, todos los públicos, hasta 7, 12 o 16 años, con la clasificación de Jellyfin; con una edad elegida no salen los títulos sin clasificar); década (de los años 2020 a los 1980, o antes de 1980); «Solo no vistas»; campo de orden (título, añadidos recientemente, año o valoración) y ascendente o descendente. Arriba a la derecha, «Sorpréndeme» elige un título no visto al azar entre los que cumplen los filtros y abre su ficha; al cerrarla (o al terminar lo que se reprodujo desde ella) vuelve la cuadrícula completa. Los filtros se mantienen mientras se está en el catálogo y se quitan al volver a entrar desde Inicio. Atrás vuelve al inicio. La lista de géneros se pide una vez por sesión. Como Jellyfin guarda los géneros tal cual llegan de la fuente de metadatos (a veces en inglés, o repetidos como «Comedia» y «Comedy»), el selector los traduce al idioma de Kodi y junta los repetidos en una sola entrada; de momento hay tabla para el español (`GENRE_NAMES` en `scripts/catalog.py`).
- **Al pulsar una película o una serie se abre su ficha**, en Inicio y en el catálogo, y un episodio se reproduce directamente. El catálogo es una capa de Inicio (`xml/Includes_Catalog.xml`) y no la ventana de Vídeos de Kodi, porque allí OK reproduce sin preguntar: los títulos de JellyCon no son «reproducibles» para Kodi y no siguen su ajuste de «Acción al seleccionar».
- **Ficha**: Reproducir o Reanudar (y, si está empezada, «Reproducir desde el inicio»; al pulsarlos la ficha se queda con «Cargando el vídeo…» hasta que arranca, porque JellyCon tarda unos segundos), Tráiler y Más opciones (el menú de JellyCon: favoritos, visto o no visto…). En las series también salen las temporadas y los episodios (con un indicador mientras cargan) y, al acabar o parar un episodio, se vuelve a la ficha de la serie, con el foco en ese episodio. JellyCon 1.1 cierra la ficha de Kodi y abre la suya para añadir el reparto (`info_monitor.py`); como aquí no se muestra, el skin pone `plugin.video.jellycon-jellycon_info_fallback` antes de abrirla para que la deje como está.
- **Reproductor**: a la izquierda el tiempo que lleva, en medio la barra roja con un punto rojo en la posición actual y a la derecha lo que falta; arriba, la hora y «Termina a las…» (en 24 h: la configuración inicial pone el reloj de Kodi en 24 h, porque la región España lo trae en 12 h). Botones de botones de «Empezar desde el principio», -10 s y +10 s, reproducir/pausa (el icono cambia según el estado), audio y subtítulos, y una ficha superpuesta al estar 5 s en pausa. Izquierda y derecha sobre el vídeo saltan como en el skin de Kodi: 1 pulsación, 10 s; 2 seguidas, 30 s; 3, 1 min; 4, 5 min; 5, 10 min; 6, 30 min (y 30 min más por cada una de más). Cuentan como seguidas si no pasa más de 1,5 s entre una y otra, y mientras se pulsa la barra dice cuánto salta («+30 s», «-1 min»…), el punto rojo y el tiempo de la izquierda van adonde se va a llegar, y lo que falta sigue a la derecha. Arriba y abajo saltan 10 min (o al capítulo siguiente o anterior, si el vídeo los tiene; en vídeos cortos, un 10 %) y la barra también dice cuánto. Las ventanas de «siguiente episodio», reanudar y saltar intro son las de JellyCon.
- **Ligero**: un solo tipo de letra y texturas pequeñas que se tiñen por GPU. Solo se piden las filas de la pestaña abierta (o ya visitada) y, dentro de ella, las tres primeras; el resto se pide a medida que bajas. Kodi pide el contenido de todas las listas al abrir una ventana, estén visibles o no, así que cada ruta está en `xml/Includes_Rows.xml` y queda vacía hasta que toca cargarla. Las imágenes se piden a Jellyfin ya reducidas (tarjetas a 480 px de ancho, fondos a 1280 px) en lugar del original.
- **Primero lo que se ve, el resto por turnos**: las listas de arriba de cada pestaña no se piden todas a la vez, sino en cola (`scripts/hero.py`, propiedades `q<id>`): primero el destacado de Inicio, solo; después, de dos en dos, «Continuar viendo» y las películas empezadas, «Novedades», el destacado y las primeras filas de Series, los de Películas y los primeros títulos de los catálogos. Lo de la pestaña en la que estás (medio segundo en ella; al pasar por encima no cuenta) se adelanta a todo lo demás. Cada fila es una llamada a JellyCon que arranca Python, y en una tele lenta varias a la vez se frenan entre sí. Medido en el PC limitado a 2 núcleos, desde que sale Inicio: el destacado llega en 5-7 s (antes 9-16 s) y Series está lista en 17-22 s (antes 31-35 s). El número de títulos casi no influye (20, 60 o los 1347 tardan lo mismo, 2,5-3,4 s): lo que cuesta es cada llamada, por eso no se trocean en bloques pequeños. La caché de JellyCon se deja como está: sin ella el destacado tardaba el doble.
- **Rápido al cambiar de pestaña**: Series y Películas quedan cargadas en segundo plano, así al entrar ya están. Después, igual, los primeros 60 títulos del catálogo de Películas y luego los del de Series, tal como se abren con OK (lo último añadido primero, sin filtros), en la propia cuadrícula del catálogo, que es parte de Inicio: al pulsar OK salen al momento y el resto llega detrás (en el PC, unos 2 s; un icono girando junto al contador lo indica, y el foco no se mueve). Una vez completo, se queda cargado: la segunda vez está todo al momento. Si se sale con filtros puestos, vuelve a pedir todo en segundo plano. Las filas no se recargan mientras navegas: solo al volver al inicio desde otra ventana (por ejemplo, al acabar un vídeo), y solo si JellyCon ha visto contenido nuevo.

Código: https://github.com/Salva-G/telon · Repositorio de Kodi: https://salva-g.github.io/telon/

## Instalación

Telon necesita JellyCon, que está en el repositorio oficial de Jellyfin. El repositorio de Telon incluye el de Jellyfin, así que al instalar el skin Kodi instala JellyCon solo.

1. En Kodi, activa *Ajustes › Sistema › Complementos › Orígenes desconocidos*.
2. *Ajustes › Explorador de archivos › Añadir fuente*: `https://salva-g.github.io/telon/`.
3. *Complementos › Instalar desde un archivo zip*: esa fuente › `repository.telon-<versión>.zip`.
4. *Complementos › Instalar desde repositorio › Telon Repository › Aspecto › Telon*. Kodi instala también JellyCon y ofrece cambiar al skin. Las versiones nuevas llegan solas.
5. Abre JellyCon una vez para conectar con tu servidor Jellyfin (Quick Connect o usuario y contraseña).

Instalar solo el zip del skin (`skin.telon-<versión>.zip`) funciona únicamente si JellyCon ya está instalado.

## Ajustes de JellyCon

La primera vez que se abre el inicio, Telon ajusta Kodi y JellyCon solo (`scripts/jellycon_setup.py`, se ejecuta una vez y no vuelve a lanzarse):

| Ajuste | Valor | Motivo |
|---|---|---|
| Usar datos en caché para widgets | Sí | El inicio carga al instante después de la primera vez |
| Aplanar temporada única (*flatten single season*) | No | La ficha de la serie necesita la lista de temporadas |
| Formato del nombre del episodio | `{ItemName}` | La tarjeta ya muestra el nombre de la serie |
| Sonidos de navegación (Kodi, *Ajustes › Interfaz › Skin*) | Desactivados | Como en las plataformas de streaming |
| Mostrar el elemento «..» en los listados (Kodi, *Ajustes › Medios*) | No | En la TV se vuelve con Atrás |
| Pasos de salto (Kodi, *Ajustes › Reproductor › Vídeos*) | 10 s, 30 s, 1, 5, 10 y 30 min, hacia delante y hacia atrás | Kodi pasa al siguiente valor de la lista en cada pulsación seguida y, pasado el último, lo va sumando |
| Retardo de los saltos (Kodi, *Ajustes › Reproductor › Vídeos*) | 1,5 s | Tiempo para que una pulsación cuente como seguida; los 0,75 s de Kodi se quedan cortos con el mando |
| Comprobación simple de contenido nuevo | No | Con «Sí», JellyCon manda recargar todas las filas cada vez que refresca una; con «No», solo si hay algo añadido o visto de verdad |

Si cambias esos ajustes a mano después, Telon no los vuelve a tocar. Para que los aplique de nuevo, reinstala el skin o borra sus ajustes.

Opcional: *Número de elementos filtrados* entre 20 y 25 (filas más cortas, menos peticiones).

## Ajustes del skin

*Engranaje › Telon*:

- **Ocultar las filas por género**: quita cuatro peticiones de la pestaña Películas. Úsalo si el aparato va justo.
- **Mostrar la intro al arrancar**: activado por defecto. Desactívalo para entrar directo a Inicio.
- **Borrar la última búsqueda**.

Las filas por género (Acción, Comedia, Ciencia ficción y Animación) usan los nombres en español que guarda Jellyfin. Si tu biblioteca usa otros nombres, esas filas quedan vacías y se ocultan solas.

## Cambios

- **0.1.30**: al saltar con arriba y abajo (10 min) la barra dice cuánto, como con izquierda y derecha. Kodi no da ese dato en el primer salto de cada vídeo, así que lo pone scripts/hero.py, que además deja de calcular el destacado mientras se ve un vídeo.
- **0.1.29**: al salir de un episodio se vuelve a la ficha de su serie, en la misma temporada y episodio (scripts/hero.py). Al abrir otra serie ya no se ven los episodios de la anterior: sale un indicador hasta que llegan los suyos. Al acabar un vídeo, Kodi ya no vuelve a pedir todas las filas de Inicio (17 en la prueba, unos 20 s de cola): solo las que cambian con lo visto, y cuando Inicio queda a la vista (`sortby` en `<content>`; ver Row en xml/Includes.xml). Catálogo: «Ordenar por» marca el orden que está puesto, y al cambiar género, edad, década o sentido ya no se pasa a ordenar por título.
- **0.1.28**: Reproducir arranca unos 3 s antes. El skin ya no lanza JellyCon desde cero para cada vídeo (RunPlugin): scripts/hero.py le pasa la orden a su servicio, que ya está en marcha.
- **0.1.27**: al pulsar Reproducir en la ficha ya no se vuelve a Inicio mientras JellyCon prepara el vídeo: la ficha muestra «Cargando el vídeo…» y se cierra al arrancar. Al saltar con izquierda/derecha se ve cuánto («+30 s», «-1 min»…) y el punto rojo va adonde se llegará. La barra es más corta, con el tiempo que lleva a la izquierda y lo que falta a la derecha (también al saltar). Arriba, junto a la hora, «Termina a las…», y las dos en 24 h.
- **0.1.26**: la ficha ya no se cierra y vuelve a abrirse al poco de entrar (era JellyCon cambiándola por la suya), y en las películas ya no pide a JellyCon la ruta de reproducir como si fuera la lista de temporadas. Botón «Reproducir desde el inicio» en lo que está a medias.
- **0.1.25**: Buscar sin el título grande: la barra va arriba, bajo el menú, y los resultados ocupan la pantalla (sin la ficha del título elegido encima).
- **0.1.24**: Inicio, Series y Películas cargan primero lo que se ve (el destacado, solo, y luego las filas de arriba de dos en dos) y el resto en cola, con prioridad para la pestaña en la que estás. Búsqueda arreglada: lo escrito no se veía (la barra no tenía color de texto), el teclado empezaba en «Aceptar» (un OK sin querer lo cerraba vacío) y lo tecleado se añadía a la búsqueda anterior; ahora empieza vacío, en las letras y con el título «Buscar».
- **0.1.23**: el catálogo de Películas y Series se abre al momento: es una capa de Inicio que precarga en segundo plano los 60 primeros títulos y pide el resto al entrar (antes, ventana aparte y 3-4 s de espera). Ya no asoma un instante la lista del otro catálogo al entrar.
- **0.1.22**: saltos como en el skin de Kodi (10 s, 30 s, 1 min, 5 min… con 1,5 s entre pulsaciones); punto rojo en la barra de progreso; los destacados no muestran lo visto entero y lo empezado sale con «Continuar viendo» (en las series, su próximo episodio); Series y Películas se abren con lo último añadido primero; «Sorpréndeme» solo elige títulos no vistos; botón «Empezar desde el principio» en el reproductor; OK sobre una película o serie del catálogo abre su ficha (antes la reproducía), con el catálogo en una ventana propia.
- **0.1.21**: en el reproductor desaparece el círculo rojo gigante (el control deslizante de la barra se dibujaba enorme) y se ve el icono de reproducir/pausa; izquierda y derecha suman 10 s por pulsación (el ajuste se aplica una vez más al arrancar, también a quien ya lo tenía); Series y Películas se precargan cuando acaba Inicio, no a los 4 y 7 s (en el PC, el destacado sale ~1,5 s antes y «Novedades» ~5 s antes).

- **0.1.20**: repositorio de Kodi propio (`repository.telon`, generado con `tools/repo.ps1`) que incluye el de Jellyfin; JellyCon pasa a ser obligatorio y se instala solo.
- **0.1.19**: el destacado rota 7 títulos y solo con imagen de fondo; Series y Películas tienen su propia lista y no repiten los de Inicio.
- **0.1.18**: Inicio se abre con el foco en el destacado (Reproducir / Más información), no en «Continuar viendo».
- **0.1.17**: la intro se ve de verdad al arrancar Kodi (antes se daba por terminada antes del primer fotograma) y dura menos de 3 s.
- **0.1.16**: ajuste «Mostrar la intro al arrancar» (activado por defecto).
- **0.1.15**: el nombre pasa a «Telon», sin tilde; logo nuevo (escenario con el telón abierto + «TELON») en la cabecera y en la intro, y el mismo símbolo como icono del complemento.
- **0.1.14**: intro al arrancar con la versión; el destacado de Inicio alterna película y serie; ‹ › siguen ese orden y el foco ya no se pierde al pasar a una serie.
- **0.1.13**: flechas ‹ › junto a los botones del destacado; en Inicio el destacado son películas y series recientes (antes salían también episodios).
- **0.1.12**: botones del destacado más pequeños y con letra menor.
- **0.1.11**: OK sobre «Series» o «Películas» abre todo de la A a la Z, sin pedir género; el destacado va cambiando y tiene botones «Reproducir» y «Más información», con anterior/siguiente; más aire entre el destacado y la primera fila.
- **0.1.10**: Atrás desde la ficha de «Sorpréndeme» vuelve a la cuadrícula con los filtros, no al inicio; la ficha se abre siempre (antes a veces no llegaba a abrirse).
- **0.1.9**: en el catálogo, filtros por década y «Solo no vistas», y botón «Sorpréndeme».
- **0.1.8**: en el catálogo, filtro por edad y botón ascendente/descendente; los botones pasan a una segunda fila bajo el título.
- **0.1.7**: géneros del catálogo en español y sin repetidos: «Comedy» se junta con «Comedia», «Sci-Fi & Fantasy» sale en Ciencia ficción y en Fantasía, «Thriller» en Suspense, etc. (Series: de 27 a 21; Películas: de 21 a 19).
- **0.1.6**: OK sobre «Series» o «Películas» pide el género y abre la cuadrícula, con botones de género y orden (`scripts/catalog.py`); en las ventanas de selección ya se ve la opción marcada (antes quedaba en blanco).
- **0.1.5**: pulsar OK sobre «Series» o «Películas» abre el catálogo completo (todas, por orden alfabético, en cuadrícula); al pasar por encima se siguen viendo las filas. El listado se titula con el nombre de la pestaña y ya no empieza por «..». Kodi queda sin sonidos de navegación.
- **0.1.4**: Series y Películas abren al instante (precarga en segundo plano); se acaba la recarga en bucle de todas las filas (la provocaban «Recomendadas» y las filas por género, que devuelven algo distinto en cada llamada); «Recomendadas» se pide al bajar, porque es la llamada más lenta de JellyCon (≈2,5 s); las filas por género muestran lo más reciente del género en lugar de un orden aleatorio.
- **0.1.3**: textos en el idioma de Kodi (cadenas propias de Kodi siempre que existen; las de Telon en `language/`, en inglés y español); ficha con fondo a pantalla completa, sin «Reproducir» en series y con los títulos de episodio enteros.
- **0.1.2** (probada en Kodi 21.3 para Windows con Jellyfin real): textos que no se veían (títulos de tarjetas, cabecera, ficha y diálogos), filas alineadas a 80 px, la fila elegida sube entera bajo la cabecera, marco completo y solo en la fila con foco, degradados sin corte, carga real solo de la pestaña abierta (antes se pedían todas las filas al abrir el inicio y las búsquedas vacías abrían el teclado), episodios sin repetir el nombre de la serie.
- **0.1.1**: JellyCon se configura solo; carga perezosa de filas; imágenes reducidas en el servidor; sin parpadeo del fondo al moverse; zoom de las tarjetas centrado.
- **0.1.0**: primera versión.

## Idiomas

Telon sigue el idioma de Kodi. Siempre que Kodi ya tiene el texto se usa su cadena (`$LOCALIZE[id]`), así que sale traducido a todos los idiomas de Kodi. Las frases propias del skin (ids 31000–31029) están en `language/resource.language.<idioma>/strings.po`, de momento en inglés y español; si falta un idioma, Kodi muestra el inglés. Para añadir otro idioma, copia `resource.language.en_gb` con el código del idioma y rellena los `msgstr`.

Los textos que vienen de JellyCon (como «Todo» en la lista de temporadas) los traduce JellyCon.

## Desarrollo

- `tools/make_media.ps1` regenera las texturas de `media/`.
- `tools/logo.ps1` regenera el logo (`media/logo.png`) y el icono (`resources/icon.png`).
- `tools/build.ps1` genera `dist/skin.telon-<versión>.zip`.
- `tools/repo.ps1 -BaseUrl <dirección>` genera en `dist/repo` el repositorio de Kodi (zips, `addons.xml` y su md5, iconos e `index.html`), listo para subir a la web. `repository.telon/` es el complemento del repositorio; su `@BASE@` se cambia por la dirección.
- `tools/publish.ps1` publica en GitHub (`Salva-G/telon`): el código en `main` y el repositorio de Kodi en `gh-pages`, que sirve GitHub Pages en https://salva-g.github.io/telon/. Antes, sube la versión en `addon.xml`. Usa el token de `~/.ssh/github_token`.

El catálogo (género y orden) está en `scripts/catalog.py`: construye rutas `GET_CONTENT` de JellyCon con `sort=none`, para que Kodi no reordene lo que devuelve Jellyfin, y las deja en las propiedades `telon_cat_url_movies` y `telon_cat_url_tvshows`, de las que cargan las cuadrículas 1151 y 1152 de `xml/Includes_Catalog.xml` (con ellas vacías, la precarga `telon_cat_pre_*` que pone `scripts/hero.py`).

Para cambiar las filas, edita `xml/Home.xml` (cada fila es un `<include content="Row">`) y su ruta en `xml/Includes_Rows.xml` (variable `RowPath<id>`). Los tipos de widget disponibles son `nextup_episodes`, `inprogress_movies`, `inprogress_episodes`, `recent_movies`, `recent_tvshows`, `recent_episodes`, `recent_all`, `movie_recommendations`, `random_movies`, `random_tvshows`, `random_all` y `favorites_all`.

Tipo de letra: Noto Sans (licencia OFL, ver `fonts/noto_license.txt`).
