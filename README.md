# Telón — skin de Kodi para Jellyfin con JellyCon

Skin para Android TV y Fire TV con funcionamiento tipo plataforma de streaming. Todo el contenido se carga desde JellyCon, sin pasar por sus menús. Funciona en Kodi 21 (Omega) y en Kodi 22 (Piers).

## Qué hace

- **Inicio** con menú superior (Inicio, Series, Películas, Mi lista y Buscar) y filas horizontales. Cada fila es un widget de JellyCon o una consulta propia a Jellyfin.
- **Bloque principal**: fondo, logo o título, año, clasificación, duración, nota y sinopsis del elemento seleccionado.
- **Al pulsar una película o una serie se abre su ficha**, y un episodio se reproduce directamente.
- **Ficha**: Reproducir o Reanudar, Tráiler y Más opciones (el menú de JellyCon: favoritos, visto o no visto…). En las series también salen las temporadas y los episodios.
- **Reproductor**: barra roja de progreso, botones de -10 s y +10 s, audio y subtítulos, y una ficha superpuesta al estar 5 s en pausa. Las ventanas de «siguiente episodio», reanudar y saltar intro son las de JellyCon.
- **Ligero**: un solo tipo de letra, ningún script propio y texturas pequeñas que se tiñen por GPU. Solo se cargan las filas de la pestaña visible.

## Instalación

1. En Kodi, activa *Ajustes › Sistema › Complementos › Orígenes desconocidos*.
2. Copia `skin.telon-<versión>.zip` al aparato o a una carpeta compartida.
3. Ve a *Complementos › Instalar desde un archivo zip* y elige el fichero.
4. Kodi te ofrecerá cambiar al skin. Si no, ve a *Ajustes › Interfaz › Skin*.

## Ajustes recomendados de JellyCon

En *Ajustes (engranaje) › JellyCon*:

| Ajuste | Valor | Motivo |
|---|---|---|
| Usar datos en caché para widgets | Sí | El inicio carga al instante después de la primera vez |
| Aplanar temporada única (*flatten single season*) | No | La ficha de la serie necesita la lista de temporadas |
| Número de elementos filtrados | 20–25 | Filas más cortas, menos peticiones |

## Ajustes del skin

*Engranaje › Telón*:

- **Ocultar las filas por género**: quita cuatro peticiones de la pestaña Películas. Úsalo si el aparato va justo.
- **Borrar la última búsqueda**.

Las filas por género (Acción, Comedia, Ciencia ficción y Animación) usan los nombres en español que guarda Jellyfin. Si tu biblioteca usa otros nombres, esas filas quedan vacías y se ocultan solas.

## Desarrollo

- `tools/make_media.ps1` regenera las texturas de `media/`.
- `tools/build.ps1` genera `dist/skin.telon-<versión>.zip`.

Para cambiar las filas, edita `xml/Home.xml`. Cada fila es un `<include content="Row">` con su ruta de JellyCon. Los tipos de widget disponibles son `nextup_episodes`, `inprogress_movies`, `inprogress_episodes`, `recent_movies`, `recent_tvshows`, `recent_episodes`, `recent_all`, `movie_recommendations`, `random_movies`, `random_tvshows`, `random_all` y `favorites_all`.

Tipo de letra: Noto Sans (licencia OFL, ver `fonts/noto_license.txt`).
