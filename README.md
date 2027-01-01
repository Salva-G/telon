# Telon

Skin de Kodi para ver tu Jellyfin como en una plataforma de streaming, pensado para Android TV y Fire TV.

**Necesita** Kodi 22 (Piers), un servidor Jellyfin 10.11 y el complemento Kofin, que está en el repositorio oficial de Kodi y se instala solo. No sincroniza bibliotecas.

![Inicio](resources/screenshot-01.jpg)

| Ficha | Catálogo |
|---|---|
| ![Ficha](resources/screenshot-02.jpg) | ![Catálogo](resources/screenshot-03.jpg) |

<sub>Títulos y carátulas inventados.</sub>

## Instalación

1. **Permite orígenes externos**: *Ajustes (engranaje) › Sistema › Add-ons › Orígenes desconocidos*. Acepta el aviso con «Sí».
2. **Añade la dirección**: *Ajustes › Explorador de archivos › Añadir fuente*. Escribe `https://salva-g.github.io/telon/` y ponle de nombre `telon`.
3. **Instala el repositorio**: *Ajustes › Add-ons › Instalar desde un archivo .zip › telon › `repository.telon-….zip`*.
4. **Instala Telon**: *Instalar desde repositorio › Telon Repository › Aspecto › Skin › Telon › Instalar*. Acepta también Kofin y contesta «Sí» a las dos preguntas sobre el skin.
5. **Conecta con tu servidor**: en Telon, pulsa *Conectar*. Pon la dirección de Jellyfin (por ejemplo `http://192.168.1.10:8096`) y pulsa *Iniciar sesión*, con tu usuario o con Quick Connect. El inicio se llena solo. No hace falta elegir bibliotecas para sincronizar.

Las versiones nuevas llegan solas.

**Si algo falla**

- *Inicio sale vacío*: el servidor no responde desde ese aparato. Si acabas de iniciar sesión, cierra Kodi y vuelve a abrirlo.
- *Pide Kofin y no lo encuentra*: no es Kodi 22, o Kodi aún no ha actualizado su repositorio; prueba pasados unos minutos.
- *Volver al skin de antes*: *engranaje › Interfaz › Skin*.

## Qué hace

- **Inicio** con títulos destacados, «Continuar viendo» y lo último añadido.
- **Catálogo** de películas y series con filtros por género, edad y no vistas, orden, sagas y «Sorpréndeme».
- **Ficha** con tráiler, reparto, temporadas y episodios. Al pulsar un actor se ve lo que tienes de él; en las películas, también el resto de su saga.
- **Mi lista**, con tus favoritos de Jellyfin.
- **Búsqueda** de películas, series y episodios.
- **Reproductor** sencillo, con saltos de 10 s, 30 s, 1 min o más al pulsar varias veces seguidas.
- **Música** de Jellyfin, TV y radio en directo, imágenes y el resto de Kodi, con el mismo aspecto. Estas secciones se activan en *engranaje › Telon*.

En español e inglés.

## Ajustes

En *engranaje › Telon* puedes quitar la intro o el reparto, elegir si al pulsar una película se abre su ficha o se reproduce, el orden del catálogo, si se conserva la última búsqueda y qué secciones salen en el menú.

La primera vez, Telon pregunta si puede cambiar algunos ajustes de Kodi (reloj de 24 horas, sin sonidos en los menús, sin «..» en las listas y pasos de salto). Puedes decir que no.

## Novedades

- **0.3.1**: botón para conectar con el servidor al empezar; las sinopsis largas pasan enteras; en el menú, de fábrica, solo Series, Películas, Mi lista y Buscar.
- **0.3.0**: se eligen las secciones del menú; nuevas: Música, TV, Radio, Imágenes, Favoritos y Meteorología. Ahora son dos complementos, que se instalan juntos.
- **0.2.8**: la página de un actor ya no enseña la lista anterior mientras carga.
- **0.2.7**: el filtro de edad ya no incluye películas sin calificación.
- **0.2.6**: página de cada actor, filtro de edad y más ajustes.
- **0.2.5**: pestañas «Reparto» y «De la misma saga» en la ficha.
- **0.2.4**: sagas.
- **0.2.3**: primera versión para Kodi 22.

## Licencia

GPL-2.0 o posterior. Tipo de letra: Noto Sans (OFL).
