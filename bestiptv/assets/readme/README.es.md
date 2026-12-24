# Best IPTV

Un reproductor de listas IPTV M3U para Windows. Versión 1.2.1.
Abre una lista desde un archivo o un enlace directo, muestra la guía de programación XMLTV (de la lista
o de fuentes externas) y el archivo y el avance/retroceso para canales con catchup.

## Datos y privacidad

- **La aplicación no recopila nada**: sin servidores propios, cuentas, analítica, telemetría ni envío
  de informes. El registro de errores se guarda solo en tu ordenador (`%APPDATA%\BestIPTV`).
- Acceso a la red: flujos, logotipos y guía de tu lista; listas y direcciones XMLTV que hayas
  indicado tú; videolan.org (descarga y verificación del VLC integrado).
- Best IPTV no contiene ni vende canales: es un reproductor para tu propia lista.

## Apariencia

Una barra de título propia con búsqueda (Ctrl+K), una barra lateral «Canales / Favoritos / Recientes», tarjetas de
canal con el programa actual y su progreso, el vídeo con una barra de control encima, tarjetas «Ahora / Después»,
una guía de programación por días y un modo de pantalla completa con una tira de canales (←/→ cambian de canal, ↑/↓ el
volumen; los paneles se ocultan tras 3 s sin mover el ratón; el tiempo, de 0,5 a 5 s, se ajusta en «Ajustes →
Ocultar el panel tras»).
En la ventana, la barra de control y las insignias «● LIVE» / nombre del canal también se ocultan: mientras el cursor
está sobre el vídeo, siempre se ven; si el cursor sale del vídeo, desaparecen pasado el mismo tiempo y reaparecen al
instante cuando vuelve. No se ocultan mientras el vídeo está en pausa (o no hay canal elegido), hay un menú de la
barra abierto (audio, calidad…), se arrastra un control deslizante o el cursor está sobre la propia barra; las
teclas del reproductor (flechas, Espacio, Retroceso) muestran la barra durante ese tiempo. Para que en la ventana la
barra esté siempre visible: «Ajustes → No ocultar el panel en la ventana» (en pantalla completa la barra se oculta
como siempre). También hay «Imagen en imagen». Si la ventana es estrecha, el panel «Programación» se quita
automáticamente y en la barra de control se ocultan los botones secundarios (volumen, PiP, relación de aspecto).
La ventana se minimiza y se restaura con un clic en su icono de la barra de tareas de Windows, con las animaciones
del sistema, la sombra y el ajuste a los bordes de la pantalla (la barra de título propia se mantiene). En pantalla
completa la barra tiene los mismos botones que en la ventana: «EN DIRECTO», volumen, relación de aspecto, imagen en
imagen, audio, subtítulos, calidad (más «Programación»); si la pantalla es estrecha, el volumen se oculta el último.
La barra de control y la tira de canales son semitransparentes (20 % por defecto): la transparencia de cada una se
ajusta por separado en «Ajustes → Paneles sobre el vídeo», de 0 % (opaca) a 80 %, con vista previa inmediata. Solo
el fondo se vuelve transparente: los botones y el texto siguen nítidos. Para ello los paneles son ventanas sin
marco que pertenecen a la ventana principal (VLC dibuja el vídeo en su propia ventana de Windows y los widgets
normales no se transparentan a través de ella): están siempre sobre el vídeo, se mueven y se minimizan junto con el
programa y no toman el foco. El fondo en pantalla completa es negro, sin marco de Windows: en portátiles con escala
del 125–150 % no queda una franja clara en los bordes.
Arriba a la derecha está el avatar: un círculo con degradado y la primera letra del
nombre de la lista; cada lista tiene su propio color constante.
El programa se ejecuta en una sola instancia: al volver a iniciarlo (acceso directo, menú Inicio, exe) no se abre una
segunda copia, sino que se muestra y se trae al primer plano la ventana ya abierta, incluso si estaba minimizada. Si
en ese momento la copia anterior se está cerrando (la ventana ya no está, pero el proceso aún detiene la emisión de
VLC: hasta unos segundos), responde «me estoy cerrando», y el nuevo inicio la espera y abre la ventana por sí mismo:
el programa se abre a la primera. El bloqueo de «una sola copia» se libera en cuanto se cierra la ventana; una copia
bloqueada que no responde tampoco impide el inicio.
El menú principal (compacto, filas de 30 px): una cabecera con el avatar, el nombre de la lista y su origen; elementos con
iconos, el atajo de teclado en una insignia a la derecha («Ctrl P»); el elemento resaltado (ratón o flechas) va en
azul. «Acerca de» → «Descripción (README)…»: este mismo texto dentro del programa, con búsqueda (Ctrl+F, Intro:
siguiente).
La ventana de ajustes es compacta: dos columnas (a la izquierda, origen, apariencia, paneles sobre el vídeo; a la
derecha, reproducción, programación y acceso), sin barra de título: se arrastra por cualquier hueco libre.
El menú principal (avatar arriba a la derecha) y la ventana de ajustes son opacos; su sombra y sus esquinas
redondeadas son las del sistema, como en las ventanas y menús de Windows 11 (en Windows 10, sombra del sistema y
esquinas rectas).

Las fuentes Inter (versión con hinting para Windows) y JetBrains Mono están integradas (licencia SIL OFL; los
archivos de licencia están en `bestiptv/assets/fonts`).

## Fondo de Windows 11 (Mica)

Por defecto, bajo la ventana se ve el fondo de escritorio desenfocado, teñido según el tema (oscuro: casi negro,
claro: casi blanco), como en las aplicaciones de Windows 11; los paneles y las tarjetas encima son semitransparentes.
El fondo «se queda quieto»: al mover la ventana se ve la parte del fondo sobre la que está. Una ventana inactiva tiene
el color liso del tema (Windows hace lo mismo). El fondo de escritorio se vuelve a leer cuando la ventana vuelve a
estar activa. Se desactiva en «Ajustes → Apariencia → Fondo de Windows 11 (Mica)» (al instante; «Cancelar» lo
revierte). El Mica real del sistema no se usa a propósito: Windows exige para él una ventana transparente, y en una
ventana así no se muestra el vídeo de VLC; por eso es el propio programa quien dibuja el fondo (el fondo de escritorio
se reduce y se desenfoca una vez, en segundo plano).
Cuánto fondo se transparenta se ajusta en «Ajustes → Apariencia → Transparencia del fondo Mica» (0–40 %, 10 % por
defecto; 0 %: fondo sólido). Los paneles «Canales» y «Programación» son más densos que el centro de la ventana: bajo
el texto el fondo es tranquilo. El texto gris (rótulos, horas, números) se adapta al fondo: el programa busca la zona
más clara (en el tema claro, la más oscura) bajo los paneles y aclara (oscurece) los rótulos lo bastante para que el
contraste no baje de 4,5:1.

**Alto contraste del texto** («Ajustes → Apariencia»): el texto principal es blanco (negro en el tema claro), los
rótulos y las horas tienen un contraste de al menos 7:1 y son algo más gruesos.

## Lista de canales

- Al cambiar de categoría la lista se abre desde el primer canal; al actualizar la lista dentro de la misma categoría,
  se conserva la posición de desplazamiento.
- Los logotipos de los canales se cargan solo para las filas visibles (al desplazarse, conforme aparecen), y no para
  toda la categoría de golpe. La imagen se decodifica y se reduce a 144 px en un hilo en segundo plano; en memoria se
  guarda una copia pequeña, así que dibujar la lista es barato. Los logotipos descargados están en una caché en disco
  (carpeta `icons`).
- «Qué hay ahora» en las filas de la lista: al cambiar de categoría se cancelan las solicitudes de la anterior (en la
  cola quedan solo los canales visibles de la nueva) y las respuestas redibujan la lista en un solo bloque, no una a
  una.

### Mosaicos

El botón de la derecha, sobre la lista de canales, cambia la vista: «Lista» ⇄ «Mosaicos» (la elección se recuerda,
clave `channel_view`). Un mosaico es un logotipo grande, el nombre, lo que hay ahora (en los medianos y grandes) y una
barra de progreso del programa; el canal que se reproduce tiene un marco del color de énfasis, ★ es un favorito. La
sugerencia al pasar el ratón muestra el nombre y el programa con su hora. El tamaño se ajusta en «Ajustes →
Apariencia → Tamaño de los mosaicos» (pequeños / medianos / grandes, se ve al instante, clave `tile_size`); hay tantas
columnas como caben en el ancho del panel: ensancha el panel en una pantalla grande y cabrán más mosaicos por fila. Es
la misma lista: la búsqueda, las categorías, los favoritos, el clic derecho y Intro / doble clic funcionan como siempre.
Cuando el foco está en los mosaicos, las flechas mueven la selección por la cuadrícula (Intro reproduce el canal); en
el resto de la ventana ← / → siguen pasando de canal. El orden de los favoritos se cambia arrastrando solo en la vista
«Lista». La tira de canales en pantalla completa no cambia.

## Color de énfasis

«Ajustes → Apariencia → Color de énfasis»: verde (por defecto), azul, naranja, morado o «Como Windows» (el color de
«Personalización → Colores», que se vuelve a leer cuando la ventana vuelve a estar activa). El color cambia al
instante, «Cancelar» devuelve el anterior; clave `accent`. Todos los tonos (botones, controles deslizantes, canal y
día seleccionados, progreso, texto) se derivan de un solo color por separado para el tema oscuro y el claro, de modo
que el texto siga siendo legible (contraste de al menos 4,5:1); el texto de un botón de énfasis es negro o blanco
según el brillo. «● LIVE» y los errores siguen en rojo.

## Búsqueda

El campo de búsqueda (Ctrl+K) busca canales por nombre y por programa actual, siempre entre todos los canales de la
lista, aunque haya una categoría seleccionada. Hasta 8 categorías se ven todas; si hay más, se muestran las 8
primeras y el resto está en «Más». A partir de 3 letras, bajo la lista de canales aparece una sección
**«Programas»**: una búsqueda por títulos de programas de todos los canales de la lista en los días hacia delante
(«Programación hacia delante, días») y hacia atrás (para los canales con archivo): «¿Dónde hay fútbol hoy?». Arriba va
lo que se emite ahora (la etiqueta «EN DIRECTO»), después los futuros por hora y luego los pasados («ARCHIVO»). Clic:
se emite ahora, el canal en directo; ya pasó, el canal desde el archivo, desde el principio del programa; aún está
por llegar, el canal en directo y el programa se resalta en la guía de la derecha. No importan las mayúsculas ni
«ё/е». La programación de los canales que aún no está, la carga el programa en segundo plano (4 solicitudes a la vez,
el avance en el título «buscando en la programación 120/350…»), los resultados aparecen a medida que se cargan; la
programación cargada se usa para la búsqueda durante 3 horas. La coincidencia se resalta en los nombres de canales y
programas.

Desde el teclado: **↓** desde el campo de búsqueda, a los resultados (↑ al principio de la lista, de vuelta),
**Intro** en el campo, reproducir el primer canal (o programa) encontrado, **Esc**, borrar la búsqueda.

## Guía de programación

Un clic en un programa de la guía de la derecha: uno pasado, se ve de inmediato desde el archivo; el que se emite, en
directo (como antes), y a la vez se abre abajo una **tarjeta**: día y hora, duración, descripción; «Desde el
principio» en el que se emite ahora (con archivo), «Empieza en 2 h 10 min» en uno futuro, «Sin archivo» en uno pasado
sin archivo. Un clic en la propia tarjeta: ver este programa (uno pasado, desde el archivo). Si en lugar de la
programación el proveedor envía marcadores («EPG not found», «No EPG», «N/A»…), no se muestran: el canal dice «Sin
programación».

## EPG externa

La guía principal viene de la lista (`url-tvg` / `x-tvg-url` o el enlace indicado en la fuente).
Una EPG externa (XMLTV) la completa: para canales sin guía en la lista (sin EPG, vacía, solo textos de
relleno como «EPG not found» / «N/A», un error o una guía desfasada) y para canales donde la EPG
externa tiene un archivo más largo. Si es igual, se queda la guía de la lista; los huecos de una se
rellenan con la otra.

- **Ajustes → Reproducción, guía y acceso → EPG externa → «Configurar…»**: enlaces (`.xml` /
  `.xml.gz`) y archivos XMLTV por orden; la casilla activa o desactiva una fuente sin borrarla. Para
  cada una: canales del archivo, coincidencias con los tuyos o un error. «Actualizar ahora»; las
  fuentes se descargan de nuevo cada 12 h (ajuste «Actualizar»; caché — carpeta `epg`).
- Los canales se emparejan por nombre (sin mayúsculas, espacios, signos ni sufijos HD/FHD/4K/+2).
  **«Emparejar canales…»** — tabla «canal → canal de la EPG externa» (por defecto solo canales sin
  guía en la lista); doble clic para elegir a mano.
- Cuando la guía viene de la EPG externa, aparece una etiqueta amarilla «EPG». El archivo funciona
  como siempre (si el canal tiene archivo).
- El archivo se analiza en segundo plano; el resultado se guarda (`epg/ext_snapshot.json.gz`) y en el
  siguiente inicio la guía aparece en un segundo.

## Icono del programa

Un solo icono: blanco, una pantalla hecha de corchetes rojo y azul oscuro, un «play» y una insignia roja LIVE
(ventanas, barra de tareas, exe, accesos directos, instalador). Los archivos de origen están en
`packaging/icon_source` (ICO 16–256 px con los tamaños pequeños dibujados aparte, PNG 256/512, SVG);
`python packaging/make_icons.py` los copia en `bestiptv/assets` y crea las imágenes del instalador. Tras la
instalación, el Explorador actualiza de inmediato los iconos de los accesos directos (sin reiniciar).

## Origen de la lista

En el primer inicio (y mediante «Ajustes → Cambiar» o «Cambiar de origen…» en el menú)
se abre una ventana de elección:

- **Archivo**: una lista M3U/M3U8/TXT en el equipo.
- **Enlace directo**: la dirección de la lista (http/https) y, si se quiere, un enlace a una programación XMLTV
  (`.xml` o `.xml.gz`). Un botón «Pegar del portapapeles»; un enlace del portapapeles se rellena solo. Descarga con
  un tiempo de espera de 25 s; errores en lenguaje claro (404, sin red, no es una lista, vacía…).

Debajo, **recientes**: todas las listas abiertas (clic derecho: renombrar, indicar el enlace del EPG,
quitar de la lista; Supr: quitar). Las listas M3U guardadas se ven en la lista de listas de la ventana principal y se
puede cambiar entre ellas (Ctrl+P). El último origen se abre automáticamente en el siguiente inicio; si el archivo ha
desaparecido o el enlace no responde, la ventana muestra un error y un botón «Cambiar de origen…».

Lo que entiende el analizador M3U: `#EXTINF` con `tvg-id`, `tvg-name`, `tvg-logo`, `group-title`, `#EXTGRP`,
`url-tvg` / `x-tvg-url` en la cabecera (varios enlaces separados por comas), `catchup`, `catchup-source`,
`catchup-days`, `tvg-rec`, valores por defecto del archivo en la cabecera `#EXTM3U`, una lista comprimida (`.gz`),
las codificaciones UTF-8 / Windows-1251. Los enlaces `file://`, `smb://`, `\\servidor\…` se omiten.

**Archivo y retroceso en M3U** (línea de tiempo, ±10/±30 s, retroceso desde el directo): en los canales con catchup:
`shift` (`?utc=…&lutc=…`), `flussonic` / `fs` / `flussonic-hls` / `flussonic-ts`, `xc` (Xtream Codes), `append` y
`default` con una plantilla `catchup-source` (`{utc}`, `${start}`, `{lutc}`, `${end}`, `{duration}`, `{duration:60}`,
`{offset}`, `{Y}{m}{d}{H}{M}{S}`, `${(b)yyyy-MM-dd}`, etc.). La profundidad del archivo es `catchup-days` (7 días por
defecto); más atrás no llega el retroceso.

**Actualización**: una lista por enlace se guarda en disco (`%APPDATA%\BestIPTV\playlists`) y se vuelve a descargar
según el intervalo «Actualizar la lista» (cada 1/3/6/12 horas, a diario por defecto, cada 3 días, cada semana), con
F5 o con el botón «Actualizar la lista» de los ajustes. Al iniciar se abre la copia guardada si es más reciente que
ese intervalo; si no, se descarga la lista. Sin red, se abre la copia guardada con un aviso. La programación XMLTV se
guarda en caché en `%APPDATA%\BestIPTV\epg` (se actualiza al menos cada 12 horas). Los canales con EPG se asocian por
`tvg-id`; si no, por nombre.

## Tema e idioma

- **Tema** («Ajustes → Tema»): *Como en el sistema* (por defecto), *Claro*, *Oscuro*. Cambia al instante, sin
  reiniciar y sin detener el vídeo. En el modo «Como en el sistema» el programa cambia por sí mismo cuando Windows
  cambia el tema claro/oscuro. La barra de control y los iconos sobre el vídeo son siempre oscuros.
- **Idioma** («Ajustes → Idioma»): *Como en el sistema* (por defecto; si el idioma de Windows no está en la lista,
  inglés), Русский, English, Français, Deutsch, Nederlands, Español, Українська. Cambia al instante, sin reiniciar:
  la ventana se reconstruye en el nuevo idioma, el canal sigue reproduciéndose desde el mismo punto (en el archivo,
  desde el mismo segundo) y se conserva la categoría seleccionada. Los botones estándar de Qt (Sí/No, Cancelar) están
  en el mismo idioma. **Este README también se muestra en el idioma de la interfaz** («Acerca de → Descripción
  (README)…»). Los nombres de canales, grupos y programas vienen del servidor y no se traducen. Las traducciones
  están en `bestiptv/translations.py` y `bestiptv/translations_es_uk.py`; los README, en `bestiptv/assets/readme`.
  «Como en el sistema» significa el idioma de visualización de Windows («Configuración → Hora e idioma → Idioma y
  región → Idioma de visualización de Windows»), después «Idiomas preferidos» por orden; el formato de fecha y la
  distribución del teclado no se tienen en cuenta. El idioma encontrado se ve en la propia lista: «Como en el sistema
  (Español)»; la sugerencia del elemento enumera todos los idiomas del sistema.

## Pistas de audio

El botón **«Audio 1/2»** de la barra de control del reproductor (y el elemento «Pista de audio» del menú del clic
derecho sobre el vídeo) elige la pista de sonido del canal; la tecla **A**, la pista siguiente. Si el canal tiene una
sola pista, el botón está inactivo. La elección se recuerda para cada canal y se aplica sola la próxima vez que se
abre (clave `audio_tracks` en los ajustes).

## Subtítulos

El botón **«CC»** de la barra de control (aparece cuando la emisión tiene subtítulos) y el elemento «Subtítulos» del
menú del clic derecho sobre el vídeo: elegir una pista de subtítulos o «Desactivados»; la tecla **C**, la pista
siguiente. Los subtítulos activados resaltan el botón. La elección se recuerda para cada canal (clave
`subtitle_tracks`). Con VLC, los subtítulos los dibuja VLC; sin VLC (Qt Multimedia) los dibuja el propio programa:
texto blanco con contorno en la parte inferior del fotograma.

## Calidad de vídeo (HLS)

Si la emisión es HLS con varias variantes de calidad (una lista maestra `.m3u8` con `#EXT-X-STREAM-INF`), en la barra
aparece un botón **«Auto» / «1080p» / «720p»…** (y el elemento «Calidad de vídeo» en el menú del clic derecho).
*Auto*: el reproductor se adapta por sí mismo a la velocidad de la red; *1080p / 720p / 480p*: la mejor variante no
superior a la elegida (si todas son superiores, la más baja). La elección es común a todos los canales («Ajustes →
Calidad de vídeo (HLS)», clave `video_quality`); el cambio se aplica al instante: la emisión se reabre en el mismo
punto. Las variantes se conocen por la lista maestra, que descarga el propio programa (hasta 512 KB, tiempo de espera
de 6 s); para las emisiones TS normales no hay conexiones adicionales, de modo que el proveedor no lo cuenta como una
segunda visualización.

## Pausa del directo y velocidad del archivo

- **Pausar la televisión en directo** en un canal con archivo: tras «Reanudar», la reproducción continúa desde el
  punto de la pausa (a través del archivo), no desde el momento actual; la línea de tiempo se queda en el momento de
  la pausa. Una pausa corta (menos de 30 s) simplemente reanuda la emisión en directo. «EN DIRECTO» vuelve a la
  televisión en directo.
- **«⏮ Desde el inicio»** en la barra (canales con archivo): el programa en pantalla empieza de nuevo desde su
  inicio a través del archivo; «● IR EN DIRECTO» vuelve al directo.
- **Pausa con VLC.** VLC no puede pausar muchas emisiones en directo (una emisión sin posibilidad de desplazarse); en
  ese caso el programa pausa por sí mismo: el sonido se silencia al instante, el último fotograma se queda en
  pantalla y la emisión se detiene. «Reanudar»: en un canal con archivo, desde el momento de la pausa (como arriba);
  sin archivo, en directo; en el archivo, desde el mismo segundo. Si VLC aceptó la pausa pero la emisión sigue, la
  misma pausa se aplica pasados 0,7 s.
- **Velocidad del archivo**: el botón «1×» de la barra (visible solo en el archivo) y el elemento «Velocidad» del menú
  del vídeo: 1×, 1,25×, 1,5×, 2×. La velocidad se mantiene al desplazarse; en directo es siempre 1×.

## Información de la emisión

La tecla **I** o «Información de la emisión» en el menú del clic derecho sobre el vídeo: resolución, fotogramas por
segundo, códec de vídeo y de audio, velocidad de bits actual, variante HLS, búfer, fotogramas perdidos, servidor,
reproductor. Se actualiza una vez por segundo; el botón «Copiar» copia todo como texto.

## Emisiones pesadas (4K)

- Si una emisión no arranca en más de 5 s (conectando o llenando el búfer), en el centro del vídeo aparece «Conexión
  lenta con el servidor del canal… Espera o elige otro canal»: se ve claramente que el programa no se ha colgado, sino
  que espera al servidor. Reproduciendo, detenido, un error u otro canal: la sugerencia desaparece.

- El cambio de canal no espera a que la emisión anterior se detenga en el hilo principal del programa: el reproductor
  VLC anterior se detiene en segundo plano (su sonido se silencia al instante y su ventana de vídeo se oculta), y el
  nuevo canal empieza en cuanto termina la detención. Mientras tanto, el programa no toca libVLC en absoluto: al
  detenerse, la ventana de vídeo de VLC envía mensajes a la ventana del programa y espera una respuesta; si el hilo
  principal estuviera esperando en ese momento dentro de libVLC, el programa se colgaría. Si la emisión anterior no se
  ha detenido en 1,5 s, la nueva empieza en una instancia de libVLC aparte. Al cambiar rápidamente de canal, solo
  empieza el último elegido. Al salir, el programa espera la detención no más de 3 s.
- Sin VLC (Qt Multimedia), el vídeo hasta Full HD se muestra como antes: cada fotograma al instante. Los fotogramas
  mayores (4K) se convierten en imagen al llegar, pero no más a menudo de lo que permite el presupuesto: la conversión
  ocupa como máximo la mitad del tiempo del hilo principal, y entre medias se omiten fotogramas (el último omitido se
  muestra después a partir del fotograma que conserva el propio QVideoSink: el programa no retiene fotogramas), y el 4K
  se reduce de inmediato al tamaño de la ventana. La conversión se hace solo en el hilo principal.
- Vídeo sin VLC detenido (la emisión «se llena» durante más de 3 s tras reproducirse): los detalles se escriben en el
  registro: cuántos fotogramas llegaron y se mostraron, el tipo y el formato del fotograma, el estado del reproductor.
- «Información de la emisión» (tecla I) → sección «Red y pantalla»: el retardo hasta el servidor de la emisión (tiempo
  de conexión TCP, como un «ping»), la velocidad de descarga, el margen de velocidad sobre la velocidad de bits de la
  emisión (HLS: según los últimos segmentos; por debajo de ×1, internet es más lento que la emisión; hasta ×1,5,
  apenas basta), cuántas veces y cuánto tiempo se detuvo el vídeo, cuántos fotogramas por segundo se muestran de
  verdad, y una conclusión: qué va con retraso, internet, el servidor o el ordenador. En HLS la red se comprueba en
  cuanto se abre la ventana; en una emisión continua, con el botón «Comprobar la red» (una segunda conexión con el
  servidor: con proveedores que limitan las conexiones, la visualización puede interrumpirse un instante).
- Vigilante de bloqueos: si la ventana no responde durante más de 8 s, en el registro de errores se escribe «El
  programa no responde desde hace N s» con la pila de todos los hilos: se ve exactamente dónde se detuvo el programa.

## Búfer y reconexión

- **Búfer de red** («Ajustes → Búfer de red»): 0,5 s, 1 s (por defecto), 1,5 s, 3 s, 5 s, 10 s. Un búfer mayor
  significa menos tirones con internet lento, pero el canal arranca más despacio; 0,5 s, solo para una conexión rápida
  y estable. Un valor por defecto de 1,5 s guardado antes se cambia a 1 s al actualizar. Funciona con VLC
  (`:network-caching`); el nuevo tamaño se aplica al instante, desde el mismo punto.
- **Reconexión automática**: si la emisión se interrumpe (un error, el servidor cerró la emisión, el fotograma está
  congelado más de 15 s o la conexión se cuelga más de 30 s), el programa hace 3 intentos con pausas de 2, 4 y 8 s
  («Se perdió la conexión con la emisión: reconectando (1/3)…»). En el archivo, la reproducción continúa desde el
  mismo segundo. Tras 3 fallos, un mensaje en la barra de estado; elegir un canal, pausar o «Detener» cancela los
  intentos. Si tras la recuperación la emisión se reproduce de forma estable durante 20 s, el contador de intentos se
  reinicia.

## Volumen y relación de aspecto por canal

- **Normalización del volumen** («Ajustes → Reproducción», activada por defecto): los canales bajos y los altos suenan
  casi igual: el filtro «normalizador de volumen» de VLC (`normvol`). Solo funciona con VLC; al cambiarla, la emisión
  se reabre en el mismo punto.
- **Volumen por canal**: el volumen fijado en un canal se recuerda para él y se restaura la próxima vez que se
  reproduce. Un canal sin volumen propio conserva el actual.
- **Relación de aspecto por canal**: la elegida (16:9, 4:3, «Recortar» o «Estirar») se recuerda para el canal y se
  aplica sola; «Original», nada que recordar. Desactiva el interruptor y la relación de aspecto vuelve a ser común a
  todos los canales.
- **«Recortar»** es una nueva opción de relación de aspecto: el vídeo llena toda la ventana y se cortan los bordes que
  sobran (útil para 4:3 con barras negras incrustadas en 16:9). «Recortar» y «Estirar» se adaptan al tamaño de la
  ventana.
- Se guarda en `settings.json` (clave `chan_prefs`, como máximo 2000 canales; los más antiguos se desplazan).

## Imagen en imagen

La ventana se puede arrastrar por el vídeo a cualquier lugar de la pantalla (con ajuste a los bordes, como las
ventanas normales de Windows); un doble clic sigue ampliando el vídeo. El lugar y el tamaño se recuerdan: la próxima
vez la ventana se abre en el mismo sitio (si esa pantalla está conectada).

## Dispositivo de salida de audio

El sonido va al dispositivo de salida predeterminado de Windows. Si lo cambias (altavoces ↔ auriculares, Bluetooth,
HDMI), el programa pasa el sonido al nuevo dispositivo al instante, sin reiniciar: en la barra de estado aparece
«Sonido cambiado a: …». Con VLC el cambio se hace sobre la marcha; si VLC no conoce el nuevo dispositivo, la emisión
se reabre en el mismo punto (en el archivo, desde el mismo segundo).

## Actualización de categorías y listas

- «Volver a la última categoría elegida al iniciar»: al iniciar se abre el grupo (o «Favoritos») elegido la última
  vez; si está desactivado, «Todos los canales».
- «Actualizar la lista»: cada hora / 3 horas / 6 horas / 12 horas, a diario (por defecto), cada tres días, cada
  semana. Lista por enlace: al iniciar se toma
  la copia guardada si es más reciente que el intervalo. Mientras el programa está abierto, la lista se actualiza en
  segundo plano con el intervalo elegido (se tiene en cuenta la suspensión del equipo). El canal actual no se
  interrumpe, se conservan la categoría y la búsqueda. F5: actualizar a mano.

## Paneles laterales

«Canales» y «Programación» cambian de ancho con el ratón: arrastra el divisor (el cursor se convierte en ↔, la línea
se resalta).

| | mínimo | máximo | por defecto |
|---|---|---|---|
| Canales | 240 px | 480 px | 300 px |
| Programación | 260 px | 520 px | 340 px |
| Reproductor (centro) | 480 px | — | todo el espacio restante |

- Un doble clic en el divisor: el ancho por defecto del panel vecino.
- Si arrastras un panel por debajo del mínimo, se colapsa. Para recuperarlo: arrastra desde el borde, Ctrl+[
  (canales), Ctrl+] (programación), los elementos de menú «Mostrar canales / programación» o el botón «Canales» de la
  barra lateral.
- En pantalla completa los paneles se ocultan; tras salir, vuelven con su ancho anterior.
- Los anchos y el estado colapsado se conservan entre inicios; si no caben en la ventana, se usan los valores por
  defecto. El elemento del menú principal «Restablecer la disposición de los paneles» lo devuelve todo como estaba.
- Los tamaños están en píxeles lógicos; con una escala del 100–200 % las proporciones son las mismas.

## Densidad de las listas

«Ajustes → Apariencia → Densidad de la lista de programas»: **Compacta**, **Normal** (por defecto), **Espaciosa** y un
control deslizante «Espacio entre filas» de 0–24 px (un preajuste simplemente fija el control deslizante).

| preajuste | espacio | fila (px lógicos) | con escala del 125 % |
|---|---|---|---|
| Compacta | 2 px | 26 | ≈ 32 px |
| Normal | 8 px | 32 | ≈ 40 px |
| Espaciosa | 24 px | 48 | ≈ 60 px |

Un control deslizante aparte «Densidad de la lista de canales». Los cambios se ven al instante, «Cancelar» los
revierte. Los valores se guardan en `%APPDATA%\BestIPTV\settings.json`, claves `epg_spacing` y `channel_spacing`.

## Instalación (Windows)

1. Python 3.10+ — https://www.python.org/downloads/ (marca «Add to PATH»).
2. **VLC de 64 bits** — https://www.videolan.org/ (opcional: si VLC no está instalado, el programa descarga por sí
   mismo un VLC integrado, véase «VLC integrado»).
3. Ejecuta: doble clic en `run.bat` (instala las dependencias por sí mismo) o a mano:

```
pip install -r requirements.txt
python -m bestiptv
```

## VLC integrado

El orden en que se elige un reproductor: 1) el VLC instalado en Windows (como antes: si lo hay, se usa); 2) el VLC
integrado del programa; 3) Qt Multimedia. Si VLC no está instalado en Windows y aún no se ha descargado el integrado,
15 s después del inicio el programa **propone** descargarlo (una notificación «¿Descargar el VLC integrado?»:
«Descargar» / «Ahora no»; tras «Ahora no», de nuevo en 30 días; «Reproductor: VLC»: se descarga de inmediato, sin
preguntar). Se descarga del servidor oficial videolan.org (≈40 MB), en segundo plano, a
`%LOCALAPPDATA%\BestIPTV\vlc\<versión>`. Una vez por semana se comprueba si hay una nueva versión de VLC 3 (en la
misma dirección desde la que se actualiza el propio VLC) y, si la hay, se descarga; la nueva versión se activa en el
siguiente inicio del programa y la carpeta antigua se elimina. Verificación de la descarga: el SHA-256 del archivo del
servidor oficial (solo por HTTPS) y la firma de VideoLAN en libvlc.dll y libvlccore.dll; si no se pudo obtener la suma
de comprobación, la firma de VideoLAN en cada biblioteca. Un fallo: el programa sigue funcionando (con Qt Multimedia)
y lo intenta de nuevo una hora después. Solo se descomprime lo necesario para la reproducción (sin interfaz de VLC,
sin skins, sin traducciones, sin SDK).
Tras descomprimir, la caché de módulos de VLC (`plugins.dat`) se genera con el `vlc-cache-gen.exe` oficial del mismo
archivo (se comprueba la firma de VideoLAN y el archivo se elimina tras usarlo): la caché del archivo no sirve, porque
los archivos descomprimidos tienen otra fecha de modificación, y sin caché libVLC abría los ~250 módulos en cada
inicio (cada uno lo comprueba además el antivirus), de modo que el programa arrancaba segundos más lento. Un VLC
descargado por versiones anteriores (sin caché) se descarga una vez más. Un inicio lento (más de 5 s o libVLC más de
2 s) se escribe en el registro: «El inicio del programa tardó … s; libVLC se cargó en … s».
Mientras VLC se descarga, en la esquina inferior derecha de la ventana (sobre la programación, no sobre el vídeo) se
muestra una notificación «Descargando el VLC integrado»: la versión, cuántos MB de cuántos se han descargado, el
porcentaje. Al terminar, «VLC está listo» con los botones «Reiniciar» (el programa se cierra y se abre de nuevo al
instante en el mismo canal y la misma posición del archivo) y «Más tarde». Un error: «No se pudo descargar VLC» con el
motivo y un botón «Reintentar». La cruz oculta la notificación (la descarga continúa). En pantalla completa y en
imagen en imagen la notificación no se muestra: aparece al volver a la ventana normal. Si VLC ya está y no hay
actualizaciones, no hay notificaciones.

**Desde el instalador.** En la página de componentes: «VLC integrado (≈40 MB) — para canales 4K», **sin marcar** por
defecto; sobre la lista, un consejo para marcarlo si ves 4K (con VLC, el 4K y las emisiones pesadas se reproducen con
fluidez). Si VLC ya está instalado en Windows (la misma clave HKLM que comprueba el programa), el elemento está
atenuado: «no hace falta (VLC … está en Windows)». Tras copiar los archivos, el instalador ejecuta
`BestIPTV.exe --install-vlc "<carpeta del programa>\vlc"`: el propio programa descarga y verifica VLC (como en una
actualización) y muestra una pequeña ventana con el progreso y un botón «Cancelar». VLC se coloca en la carpeta del
programa (solo un administrador escribe allí; disponible para todos los usuarios). Si no funcionó, la instalación
termina de todos modos, y la última página dice: «VLC no se descargó: el programa lo descargará él mismo al iniciar».
Al desinstalar el programa, la carpeta `vlc` se elimina solo si la creó Best IPTV (el archivo marcador
`bestiptv-vlc.txt`).

**Reproductor** («Ajustes → Reproducción»): «Auto: VLC si está disponible» (por defecto: el VLC de Windows, después el
integrado, y si no, el reproductor Qt integrado), «VLC» (solo VLC; si no hay, se descarga) o «Reproductor integrado
(Qt)» (sin VLC: no se descarga ni se actualiza). Bajo el nombre, por dónde pasa ahora el vídeo. Un cambio surte efecto
tras reiniciar: aparece una notificación con un botón «Reiniciar». Clave `player_backend`.

El estado y el botón «Descargar» / «Comprobar»: «Ajustes → Reproducción → VLC integrado»; qué VLC se usa (versión y
«integrado» / «VLC de Windows») está en «Acerca de» y en «Información de la emisión». Si junto a BestIPTV.exe hay una
carpeta `vlc` con VLC, también se considera integrado (se toma el más reciente de los dos).

## Funciones

| Función | Cómo funciona |
|---|---|
| Listas M3U/M3U8 | archivo o enlace directo, guía XMLTV (`.xml`/`.xml.gz`), archivo `catchup`, actualización automática, orígenes recientes |
| Archivo | ✔ la tarjeta del programa «Ver desde el archivo» o un doble clic (`?utc=…&lutc=…`), el botón «EN DIRECTO» |
| Retroceso en el archivo | ✔ línea de tiempo (clic/arrastre/rueda), botones ±10/±30 s, teclas, retroceso desde la televisión en directo |
| Pistas de audio | ✔ elección, se recuerda por canal |
| Subtítulos | elegir una pista, se recuerda por canal |
| Calidad HLS | auto / 1080p / 720p / 480p |
| Búsqueda en la guía de todos los canales | con salto al directo o al archivo |
| Pausa del directo | con reanudación a través del archivo, **velocidad del archivo** hasta 2× |
| Información de la emisión | ✔ |
| Búfer de red | 0,5–10 s y **reconexión automática** (3 intentos, en el archivo desde el mismo segundo) |
| Temas | como en el sistema / claro / oscuro: al instante, sin reiniciar |
| Idiomas | ruso, inglés, francés, alemán, neerlandés, español, ucraniano: al instante, sin reiniciar; el README, en el idioma de la interfaz |
| El sonido sigue al dispositivo de salida de Windows (altavoces ↔ auriculares) sin reiniciar | ✔ |
| Favoritos, contraseña parental, 18+ | ✔ (local); el orden de los favoritos, arrastrando con el ratón |
| Relación de aspecto (botón de la barra del reproductor), volumen, pantalla completa, imagen en imagen | ✔ |
| Último canal al iniciar | ✔ |

### Retroceso (archivo y retroceso de la televisión en directo)

Funciona con listas que tienen archivo (⏪ en el nombre).

- La **línea de tiempo** bajo el vídeo abarca el programa actual de la guía: un clic, salto a ese punto; arrastrar,
  con una sugerencia de la hora; la **rueda del ratón**, ±30 s por paso (con Mayús, ±5 min). Al cruzar el límite del
  programa, la línea de tiempo pasa al siguiente.
- **Botones** −10s · ⏮ canal anterior · ⏸ · canal siguiente ⏭ · +10s (mantén pulsado −10/+10 para un retroceso continuo).
- **Teclas**: Mayús+←/→, 10 s; Alt+←/→, 30 s; Ctrl+←/→, 1 min; Alt+Mayús+←/→, 5 min (← / → sin modificadores:
  canales).
- Desde la **televisión en directo** se puede retroceder: el reproductor pasa al archivo; avanzar hasta «ahora»
  vuelve al directo.

Cómo funciona (`bestiptv/timeline.py`): el archivo se abre como `href?utc=<inicio>&lutc=<ahora>`, la posición = `utc`
+ el tiempo reproducido por el reproductor. Al retroceder:
1. el destino está a menos de 30 s de «ahora» → televisión en directo;
2. la emisión permite desplazarse y el destino está dentro de la parte ya disponible (MP4 o HLS con
   `#EXT-X-ENDLIST`) → desplazamiento dentro de la emisión;
3. en otro caso (un HLS/TS «en directo» normal) → la emisión se reabre con un nuevo `utc`, `lutc` = la hora actual.

Las pulsaciones rápidas se unen en una sola solicitud (0,45 s). Si el servidor cerró la emisión del archivo (alcanzó
`lutc`), la reproducción continúa desde el mismo punto, no desde el principio ni en directo.

### Teclas
**← / →**: canal anterior / siguiente (en la ventana y en pantalla completa) · **Retroceso**: volver al canal visto
antes del actual (otra vez, de vuelta) · **↑ / ↓**: volumen ±5 %, esté donde esté el foco en la ventana (lista, guía,
botones); solo al escribir en la búsqueda ←/→ mueven el cursor, mientras que ↓ / ↑ pasan entre el campo de búsqueda y
los resultados · Espacio: pausa / reanudar (también esté donde esté el foco; al escribir en la búsqueda, un espacio
normal) · F / F11: pantalla completa · Esc: salir de ella · RePág/AvPág: canal · M: silenciar · Ctrl+↑/↓: volumen ·
A: pista de audio · C: subtítulos · I: información de la emisión · Ctrl+F / Ctrl+K: búsqueda · Ctrl+D: añadir a
favoritos · F5: actualizar.
Retroceso: Mayús+←/→, 10 s; Alt+←/→, 30 s; Ctrl+←/→, 1 min; Alt+Mayús+←/→, 5 min; la rueda del ratón sobre la línea
de tiempo.
Clic derecho en un canal: favoritos, contraseña parental, copiar el enlace.

## Seguridad

- Los enlaces de una lista solo se abren con los esquemas http(s), rtmp(s), rtsp, rtp, udp, mms; `file://`,
  `smb://`, `\\servidor\carpeta` y las cadenas que empiezan por `-` se rechazan (protección contra la lectura de
  archivos locales, la fuga de un hash NTLM y la inyección de opciones del reproductor). Iconos: solo http(s).
- El texto del servidor (nombres, descripciones de programas, errores) se escapa: el HTML y los enlaces que contenga
  no funcionan.
- Contraseña parental: PBKDF2-SHA256 (300 000 iteraciones, sal aleatoria); tras 3 errores, una pausa de 30 s que se
  duplica. Esto protege frente a los niños, no frente al administrador del equipo: la contraseña se guarda localmente.
- libvlc.dll se carga solo por ruta completa: desde la carpeta de VLC indicada en HKLM, o desde la carpeta del VLC
  integrado (no desde PATH ni desde la carpeta actual). El VLC integrado es solo uno verificado (suma de comprobación
  / firma de VideoLAN, véase «VLC integrado»).
- El desinstalador elimina solo sus propios archivos. El registro de errores está limitado a 1 MB.

## Compilar el .exe y el instalador

Un instalador listo: `BestIPTV-Setup-<versión>.exe` (Windows 10 1903+ / 11, 64 bits). El instalador pesa ~31 MB, el
programa instalado ~99 MB: `BestIPTV.spec` deja fuera las partes innecesarias de Qt (QML/Quick, OpenGL por software,
SVG, plataformas adicionales, estilos, formatos de imagen y traducciones de Qt de otros idiomas). No se usa UPX: las
bibliotecas de Qt comprimidas con él a menudo se rompen y asustan a los antivirus.

Código de la ventana: `modern.py` (construcción de la ventana, canales, menús, tema) y partes en `ui_*.py`:
`ui_widgets` (widgets comunes, el menú principal, la barra de título), `ui_delegates` (dibujo de filas), `ui_bar`
(la barra sobre el vídeo), `ui_program` (la guía y la tarjeta del programa), `ui_search` (búsqueda), `ui_fullscreen`
(pantalla completa, PiP, teclas del reproductor).
Para recompilar tú mismo (en Windows):

```
pip install -r requirements.txt pyinstaller
cd packaging
pyinstaller --noconfirm BestIPTV.spec           # -> packaging\dist\BestIPTV\BestIPTV.exe
"C:\Program Files (x86)\NSIS\makensis.exe" installer.nsi   # -> BestIPTV-Setup-<versión>.exe
```

## Registro de errores

«Acerca de» muestra cuántas entradas hay en el registro y cuántas de ellas son fallos; el botón **«Registro de
errores…»** abre una lista: hora, tipo de entrada, título y, debajo, los detalles (la pila de llamadas). Un filtro
«Todos / Fallos y cierres anómalos / Errores / Reproducción», los botones «Copiar entrada» (con las versiones del
programa y de Windows: útil para enviar), «Abrir carpeta», «Borrar registro».

Qué se registra (`%APPDATA%\BestIPTV\error.log`, hasta 1 MB, la parte más antigua en `error.log.1`):
- **fallo del programa**: un fallo dentro de Qt / VLC / Python: la pila de todos los hilos en el momento del fallo;
- **cierre anómalo**: el programa no se cerró por sí mismo (se colgó y se finalizó en el Administrador de tareas, se
  apagó el equipo); se ve en el siguiente inicio;
- **errores**: excepciones no controladas, también en hilos y tareas en segundo plano, mensajes críticos de Qt;
- **reproducción**: la emisión no se abrió, falló la reconexión (canal, modo, servidor); el mismo error de un canal,
  no más de una vez por minuto.
Las situaciones esperadas (sin red, el servidor no respondió) no se registran: las comunica la ventana del programa.

## Pruebas automáticas

`tests/test_*.py`, ejecución: `python tests/test_<nombre>.py`. Las ventanas se prueban con una lista
de prueba (`tests/fake_source.py`) sin red. `test_features.py` prueba las pistas de audio,
`test_playback.py` — subtítulos, calidad HLS, búfer, reconexión y cambio de idioma (algunas pruebas
necesitan ffmpeg).
