# Studio-OPL
Herramienta para gestionar OPL, arts y creacion de themes
# Lauchón OPL Studio

Una colección de scripts con utilidades para la gestión de OPL: transformar carátulas de juegos en cajas 3D de PS2, crear artes personalizadas (carátulas, discos, fondos, screens, logos) a partir de imágenes propias, creación intuitiva y fácil del código de temas para OPL, y calculador de espacio en pendrives para juegos de PS2.

## Descripción

Lauchón OPL Studio es una herramienta todo-en-uno para la creación y gestión de recursos visuales para Open PS2 Loader (OPL). Permite generar cajas 3D, artes personalizadas (carátulas, discos, fondos, screens, logos), editar temas completos y calcular el espacio necesario en un pendrive para tus ISOs.

## Características principales

### Box 3D
Convierte cualquier carátula (140×200) en una caja tridimensional de PlayStation 2 con efecto realista. Ideal para temas OPL que usan covers con relieve.

### Generador de Artes Personalizadas
Crea carátulas, discos, fondos, pantallas (screens) y logos a partir de tus propias imágenes, combinándolas con plantillas predefinidas (se incluyen 5 plantillas en la carpeta `templates`).

### Editor Visual de Temas OPL
Editor completo con lienzo interactivo para diseñar o modificar temas OPL:
- Arrastra y redimensiona elementos directamente sobre el fondo.
- Ajusta colores, fuentes, coordenadas y patrones.
- Gestiona la pantalla de información (Info Screen).
- Guarda proyectos en formato `.opltheme` y exporta temas listos para copiar a la PS2.

### Calculador de Espacio para Pendrive
Selecciona una unidad (pendrive), agrega tus ISOs y el programa te indicará si entran, cuánto espacio sobra o falta, mostrando además un gráfico de torta con la distribución de tamaños.

### Tutoriales integrados
Cada herramienta incluye un botón "Tutorial" que abre un archivo de texto explicativo (se genera automáticamente en la carpeta `tutoriales`). Los archivos son editables para que puedas personalizarlos.

### Interfaz moderna y profesional
Desarrollada con `customtkinter`, la herramienta tiene un aspecto oscuro, botones redondeados y una disposición clara.

## Requisitos

- **Sistema operativo**: Windows (funciona también en Linux/Mac con las dependencias adecuadas, pero la detección de unidades del pendrive es nativa de Windows).
- **Python 3.8 o superior** (solo si ejecutas desde código, no necesario para el ejecutable).

### Librerías necesarias (si ejecutas desde código)
- customtkinter
- pillow
- numpy
- matplotlib
- pyperclip

Se pueden instalar con `pip install -r requirements.txt`.

Para los usuarios finales que solo usen el `.exe` no se necesita instalar nada.

## Instalación y ejecución

### Opción 1: Usar el ejecutable (recomendado para usuarios finales)

1. Descarga la última versión desde la sección [Releases](https://github.com/LauchonAR/Studio-OPL/releases).
2. Extrae el contenido de `Lauchon_OPL_Studio.zip`.
3. Ejecuta `Lauchon_OPL_Studio.exe`.

> **Nota**: El programa necesita las carpetas `templates` y el archivo `caja ps2_2.png` en la misma carpeta que el `.exe`. Estas se incluyen en el `.zip` de la release.

### Opción 2: Ejecutar desde el código fuente

Clona el repositorio:

```bash
git clone https://github.com/LauchonAR/Studio-OPL.git
cd Studio-OPL
