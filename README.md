Una colección de scripts con utilidades para la gestión de OPL: transformar carátulas de juegos en cajas 3D de PS2, crear artes personalizadas (carátulas, discos, fondos, screens, logos) a partir de imágenes propias, creación intuitiva y fácil del código de temas para OPL, y calculador de espacio en pendrives para juegos de PS2.

Lauchón OPL Studio

Lauchón OPL Studio es una herramienta todo-en-uno para la creación y gestión de recursos visuales para Open PS2 Loader (OPL). Permite generar cajas 3D, artes personalizadas (carátulas, discos, fondos, screens, logos), editar temas completos y calcular el espacio necesario en un pendrive para tus ISOs.

Características principales

Box 3D
Convierte cualquier carátula (140×200) en una caja tridimensional de PlayStation 2 con efecto realista. Ideal para temas OPL que usan covers con relieve.

<img width="952" height="506" alt="001" src="https://github.com/user-attachments/assets/01773cd5-9d7b-489e-a435-56ee5b3afe65" />


-------------------------------------

Generador de Artes Personalizadas
Crea carátulas, discos, fondos, pantallas (screens) y logos a partir de tus propias imágenes, combinándolas con plantillas predefinidas (se incluyen 5 plantillas en la carpeta templates).

<img width="952" height="467" alt="002" src="https://github.com/user-attachments/assets/132327b4-a59f-43a7-a1ff-c3f33b09cdbc" />


-------------------------------------

Editor Visual de Temas OPL
Editor completo con lienzo interactivo para diseñar o modificar temas OPL:

<img width="946" height="502" alt="003" src="https://github.com/user-attachments/assets/b037b4fd-3ba4-4d5b-94ac-d8200509bff6" />


Arrastra y redimensiona elementos directamente sobre el fondo.

Ajusta colores, fuentes, coordenadas y patrones.

Gestiona la pantalla de información (Info Screen).

Guarda proyectos en formato .opltheme y exporta temas listos para copiar a la PS2.


-------------------------------------

Calculador de Espacio para Pendrive

<img width="954" height="502" alt="004" src="https://github.com/user-attachments/assets/e08d6991-5084-456e-afad-1344fc2a0c83" />

Selecciona una unidad (pendrive), agrega tus ISOs y el programa te indicará si entran, cuánto espacio sobra o falta, mostrando además un gráfico de torta con la distribución de tamaños.

-------------------------------------

Tutoriales integrados

<img width="951" height="508" alt="005" src="https://github.com/user-attachments/assets/df27261c-5121-4410-a450-3ff2c7455b92" />

Cada herramienta incluye un botón "Tutorial" que abre un archivo de texto explicativo (se genera automáticamente en la carpeta tutoriales). Los archivos son editables para que puedas personalizarlos.

Interfaz moderna y profesional
Desarrollada con customtkinter, la herramienta tiene un aspecto oscuro, botones redondeados y una disposición clara.

-------------------------------------

Requisitos

Sistema operativo: Windows (funciona también en Linux/Mac con las dependencias adecuadas, pero la detección de unidades del pendrive es nativa de Windows).

Python 3.8 o superior (solo si ejecutas desde código, no necesario para el ejecutable).

Librerías necesarias (si ejecutas desde código):

customtkinter

pillow

numpy

matplotlib

pyperclip

Se pueden instalar con pip install -r requirements.txt.

Para los usuarios finales que solo usen el .exe no se necesita instalar nada.

-------------------------------------

Instalación y ejecución

Opción 1: Usar el ejecutable (recomendado para usuarios finales)

Descarga la última versión desde la sección Releases.

Extrae el contenido de Lauchon_OPL_Studio.zip.

Ejecuta Lauchon_OPL_Studio.exe.

Nota: El programa necesita las carpetas templates y el archivo caja ps2_2.png en la misma carpeta que el .exe. Estas se incluyen en el .zip de la release.

-------------------------------------
Opción 2: Ejecutar desde el código fuente
