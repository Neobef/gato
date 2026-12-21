# Desktop Cat – Gatito de Escritorio para Windows

Proyecto de un gatito (o hasta 3) que vive en el escritorio de Windows 10/11.  
Interactúa con el mouse, ventanas, tiene animaciones, configuración completa y reacciona al clima de Chile.

## Objetivos del proyecto

- Hasta **3 gatos** simultáneos (configurable)
- Varios estilos de gatos (naranja, negro, blanco, atigrado, etc.)
- Configuración accesible desde un **icono de cama de gato** en la bandeja del sistema
- Todas las funciones principales **opcionales** desde la configuración
- Solo animaciones visuales con iconos (no mueve iconos reales)
- Interacciones controlables por el usuario (acariciar, dar de comer, etc.) opcionales
- **Clima de Chile**: muestra el clima de una ubicación configurable y modifica el comportamiento del gatito según el tiempo
- Portable / empaquetable en .exe (futuro con PyInstaller)

## Estructura del proyecto

```
desktop-cat/
├── README.md                 ← Este archivo (mantener actualizado)
├── requirements.txt
├── main.py                   ← Punto de entrada
├── config/
│   ├── settings.py           ← Carga/guarda configuración
│   └── default_config.json
├── core/
│   ├── pet.py                ← Clase principal del gatito
│   ├── window.py             ← Ventana transparente always-on-top
│   ├── animation.py          ← Sistema de sprites y animaciones
│   └── state_machine.py      ← Estados (idle, walk, sleep, chase...)
├── behaviors/
│   ├── mouse.py              ← Perseguir / jugar con el mouse
│   ├── idle.py
│   ├── window_interact.py    ← Subirse a barras de título (futuro)
│   └── weather_behaviors.py  ← Comportamientos según clima
├── ui/
│   └── config_window.py      ← Ventana de configuración (cama de gato)
├── weather/
│   └── weather_service.py    ← API de clima (Open-Meteo, gratis)
├── utils/
│   └── win32_helpers.py      ← Helpers de Windows API
├── assets/
│   └── cats/                 ← Sprites por tipo de gato
└── data/
    └── user_config.json      ← Configuración guardada del usuario
```

## Estado actual del proyecto

**Fase actual:** 11 – Listo para empaquetar (.exe)

### Completado
- [x] Estructura de carpetas modular
- [x] README.md con arquitectura y plan
- [x] requirements.txt inicial
- [x] default_config.json
- [x] weather_service.py (Open-Meteo, sin API key)
- [x] settings.py (carga/guarda config)
- [x] **core/window.py** → Ventana transparente, frameless, always-on-top, arrastrable
- [x] **core/animation.py** → Animaciones + placeholders por estilo
- [x] **core/state_machine.py** → Estados + mood del clima
- [x] **core/pet.py** → Clase Pet completa
- [x] **main.py** → Punto de entrada integrado
- [x] **ui/config_window.py** → Config + cama + clima + estilos por gato
- [x] **behaviors/mouse.py** → Perseguir el cursor
- [x] Clima visible
- [x] **Estilos**: naranja, negro, blanco, calico, gris atigrado, siamés (hasta 3 gatos)

### Próximos pasos (orden sugerido)
1. ~~Todo lo anterior~~ ✅
2. ~~Empaquetado PyInstaller~~ ✅ (scripts listos; generar el .exe en Windows)
3. Sprites reales (opcional)
4. Subirse a ventanas / más interacciones (futuro)

## Cómo generar el .exe portable (Windows)

**Requisitos:** Windows 10/11 + Python 3.10+ instalado.

```bat
cd desktop-cat
build.bat
```

O manualmente:

```bat
pip install -r requirements.txt
pyinstaller build.spec --noconfirm
```

El ejecutable quedará en:

```
dist\DesktopCat.exe
```

- Es **portable**: cópialo a otra PC (Windows) y ábrelo con doble clic.
- No necesita instalar Python en el PC de destino.
- La configuración se guarda en una carpeta `data` junto al `.exe`.
- Puede tardar 1–3 minutos en compilar la primera vez.

**Nota:** Si Windows SmartScreen avisa, es normal en .exe nuevos sin firma digital → “Más información” → “Ejecutar de todas formas”.

## Configuración por defecto (resumen)

- Máximo 3 gatos
- Sonidos: desactivados por defecto
- Interacciones de usuario: activadas
- Ubicación clima por defecto: Santiago, Chile
- Intervalo de actualización de clima: 30 minutos

## Cómo continuar el desarrollo

Cuando quieras que continúe, usa un prompt similar a este:

```
Continúa el proyecto Desktop Cat.
Lee el README.md actualizado y el último estado.
Siguiente funcionalidad a implementar: [indica la que sigue o la que quieras]
Mantén el código modular y actualiza el README.md al terminar.
```

O más específico:
```
Continúa Desktop Cat. Implementa core/window.py (ventana transparente always-on-top para Windows) y actualiza el README.
```

## Notas importantes para no olvidar

- Todo debe ser opcional desde la configuración.
- El icono de la bandeja del sistema debe ser una **cama de gato**.
- Solo animaciones con iconos del escritorio (no modificar posiciones reales).
- Máximo 3 gatos.
- Clima de Chile configurable (ciudad o lat/lon).
- Comportamiento del gato cambia según el clima (lluvia → más dormilón, sol → más juguetón, frío → busca “calor”, etc.).
- Priorizar compatibilidad Windows 10/11.
- Mantener archivos separados y pequeños para poder ir pasándolos de a uno.
- Usar type hints y docstrings claros.
- Guardar configuración del usuario en `data/user_config.json`.

## Historial de cambios

### 2026-12-17 – Inicio del proyecto
- Creada estructura modular completa
- README.md inicial con arquitectura y plan
- requirements.txt
- config/default_config.json
- config/settings.py
- weather/weather_service.py (Open-Meteo)

### 2026-12-17 – core/window.py
- Ventana transparente (color clave #FF00FF)
- Frameless + always-on-top + toolwindow (no aparece en barra de tareas)
- Soporte de arrastre con el mouse
- Callbacks para click y drag
- Método `set_image()` para mostrar sprites (PhotoImage)
- Método de prueba al final del archivo (`python -m core.window`)

### 2026-12-17 – core/animation.py
- Clase `Animation` (frames, fps, loop, volteo horizontal)
- `AnimationManager` con control de tiempo y frame actual
- Placeholders generados con Pillow (idle, walk, sleep, play, sit)
- Soporte para cargar sprites reales desde carpetas más adelante
- Test integrado que cicla animaciones junto con PetWindow

### 2026-12-17 – core/state_machine.py
- Enum `PetState` (IDLE, WALK, SLEEP, PLAY, CHASE, SIT)
- Transiciones con pesos y duración mínima/máxima por estado
- Soporte de **mood** del clima (playful, sleepy, rainy, cozy, normal)
- `force_state()` para forzar estados temporalmente (útil para chase)
- Callback `on_state_change`

### 2026-12-17 – core/pet.py
- Clase `Pet` que integra Window + AnimationManager + StateMachine
- Movimiento autónomo según estado (camina, se detiene, rebota en bordes)
- Reacción al clima (actualiza mood periódicamente)
- Click = acariciar / despertar (fuerza estado PLAY o IDLE)
- Arrastrar con el mouse
- Método `run_forever()` para pruebas rápidas

### 2026-12-17 – main.py
- Punto de entrada principal
- Lee la configuración y lanza hasta 3 gatos
- Loop a ~45 FPS
- Cierre limpio con Ctrl+C

### 2026-12-17 – ui/config_window.py
- Icono de **cama de gato** generado con Pillow en la bandeja del sistema (pystray)
- Ventana de configuración con:
  - Máximo de gatos (1-3)
  - Toggles de todas las funciones principales
  - Selección de ciudad de Chile (Santiago, Valparaíso, Concepción, etc.)
  - Intervalo de actualización del clima
  - Guardar / Cancelar / Restablecer defaults
- Añadido `pystray` a requirements.txt

### 2026-12-17 – Integración en main.py
- Clase `DesktopCatApp` que gestiona todo el ciclo de vida
- Icono de cama de gato aparece en la bandeja al iniciar
- Desde el icono se puede abrir la configuración o salir
- Al guardar configuración se reinician los gatitos con los nuevos valores
- Cierre limpio (Ctrl+C o desde la bandeja)

### 2026-12-21 – behaviors/mouse.py + integración en Pet
- `MouseChaseBehavior`: detecta cursor, decide cuándo perseguir
- Distancia de interés, distancia de "atrape", sensibilidad y cooldown
- El gatito corre hacia el cursor cuando se mueve cerca
- Al "atraparlo" hace una animación de play breve
- Se puede desactivar desde la configuración (`mouse_chase_enabled`)
- Pet ahora usa `_move_towards()` para persecución más natural

### 2026-12-21 – Clima visible en UI
- Panel "Clima actual" en la ventana de configuración (temp, descripción, humedad, viento, humor del gatito)
- Botón "Actualizar ahora"
- Tooltip del icono de bandeja muestra ciudad, temperatura y humor
- Opción de menú "Actualizar clima" en el icono de la cama

### 2026-12-21 – Estilos de gatos
- 6 estilos: orange_tabby, black, white, calico, gray_tabby, siamese
- Placeholders de colores distintos (siamés con ojos azules y puntos)
- Selector de estilo por gato (1, 2 y 3) en la configuración
- Cantidad de gatos 1–3; al guardar se habilitan los primeros N
- default_config actualizado con 3 gatos (solo el primero activo por defecto)

### 2026-12-21 – Empaquetado PyInstaller
- `build.spec` (un solo .exe, sin consola)
- `build.bat` para generar en un clic en Windows
- `settings.py` compatible con modo frozen (rutas del .exe y _MEIPASS)
- `default_config.json` incluido como data del bundle
- Instrucciones en el README

### 2026-12-21 – Fixes: config + dibujo del gato
- Config no abría: un solo Tk root; la bandeja solo marca una bandera; el loop principal abre la ventana
- Config se fuerza al frente unos segundos
- PetWindow usa Toplevel del root compartido (evita varios Tk)
- Gato redibujado de perfil chibi: orejas, cola, patas, ojo, bigotes, nariz

---

**Última actualización:** 2026-12-21  
**Próximo paso:** Probar `python main.py` — config y aspecto del gato
