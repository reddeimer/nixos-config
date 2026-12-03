# tmux: guía rápida

tmux deja varias terminales dentro de una sola ventana y, lo más útil, **sesiones que siguen vivas** aunque cierres kitty: te desconectas, vuelves después y todo sigue donde lo dejaste (servidores corriendo, builds, ssh...).

Tres conceptos:

- **Sesión**: un espacio de trabajo completo (p. ej. una por proyecto). Sobrevive al cerrar la terminal.
- **Ventana**: como una pestaña dentro de la sesión. Se ven abajo, en la barra de estado.
- **Panel** (pane): una división de la ventana (lado a lado o arriba/abajo).

## El prefijo: `Ctrl+Space`

Casi todo atajo es **`Ctrl+Space` y luego otra tecla**: pulsas `Ctrl+Space`, sueltas, y pulsas la tecla. En esta guía `prefijo x` = `Ctrl+Space`, soltar, `x`. Mientras el prefijo está pulsado, la barra de abajo muestra **󰌌 PREFIX** en amarillo.

(Los tutoriales usan `Ctrl+b`, el de serie: donde digan `Ctrl+b`, usa `Ctrl+Space`.)

## Atajos sin prefijo

| atajo | qué hace |
|---|---|
| `Alt + ← ↑ → ↓` · `Alt + h j k l` | moverse entre paneles (h izq, j abajo, k arriba, l der) |
| `Alt + 1…9` | ir a la ventana 1…9 |

Con el ratón activado (está en `tmux.conf`) también puedes hacer click en paneles y ventanas, arrastrar bordes para redimensionar y usar la rueda para subir por el historial.

## Desde la terminal (fuera de tmux)

| comando | qué hace |
|---|---|
| `t` | **entrar a la sesión `main`** (o crearla): alias de `tmux new -A -s main` |
| `tmux` | nueva sesión (nombre automático: 0, 1, 2...) |
| `tmux new -s uni` | nueva sesión llamada `uni` |
| `tmux ls` | listar sesiones |
| `tmux a` | volver a la última sesión |
| `tmux a -t uni` | volver a la sesión `uni` |
| `tmux new -A -s uni` | entrar a `uni`, o crearla si no existe (el más práctico) |
| `tmux kill-session -t uni` | cerrar la sesión `uni` |
| `tmux kill-server` | cerrar todas las sesiones |

## Sesiones

| atajo | qué hace |
|---|---|
| `prefijo d` | **desconectarse** (detach): sales, la sesión sigue viva |
| `prefijo s` | lista de sesiones para saltar entre ellas (con vista previa) |
| `prefijo $` | renombrar la sesión |
| `prefijo (` / `)` | sesión anterior / siguiente |

## Ventanas (pestañas)

| atajo | qué hace |
|---|---|
| `prefijo c` | nueva ventana (en la misma carpeta) |
| `Alt + 1…9` · `prefijo 1…9` | ir a la ventana 1…9 |
| `prefijo n` / `p` | ventana siguiente / anterior |
| `prefijo l` | última ventana usada |
| `prefijo w` | lista de ventanas de todas las sesiones |
| `prefijo ,` | renombrar la ventana |
| `prefijo &` | cerrar la ventana (pide confirmación) |

## Paneles (divisiones)

| atajo | qué hace |
|---|---|
| `prefijo \|` (o `%`) | dividir lado a lado (izquierda \| derecha), en la misma carpeta |
| `prefijo -` (o `"`) | dividir arriba / abajo, en la misma carpeta |
| `Alt + flechas` · `Alt + h j k l` · `prefijo ← ↑ → ↓` | moverse entre paneles |
| `prefijo o` | siguiente panel |
| `prefijo z` | **zoom**: el panel ocupa toda la ventana (otra vez para volver) |
| `prefijo x` | cerrar el panel (o escribe `exit`) |
| `prefijo q` | mostrar números de panel (pulsa el número para ir) |
| `prefijo H J K L` | redimensionar (izq, abajo, arriba, der); repite la letra sin volver a pulsar el prefijo |
| `prefijo Espacio` | cambiar entre distribuciones automáticas |
| `prefijo {` / `}` | intercambiar el panel con el anterior / siguiente |
| `prefijo !` | sacar el panel a su propia ventana |

## Copiar y subir por el historial

| atajo | qué hace |
|---|---|
| rueda del ratón | subir / bajar (entra al modo copia solo) |
| `prefijo [` | modo copia: moverse con flechas / `PgUp` `PgDn` |
| `Ctrl+s` (en modo copia) | buscar hacia abajo · `Ctrl+r` hacia arriba |
| `Ctrl+Espacio` … `Alt+w` (en modo copia) | marcar inicio … copiar |
| `prefijo ]` | pegar lo copiado |
| `q` | salir del modo copia |

Con el ratón: arrastrar selecciona y copia **al portapapeles del sistema** (pegas con `Ctrl+Shift+V` en kitty o `Ctrl+V` en otras apps). Mantén **`Shift`** mientras arrastras para usar la selección normal de kitty en vez de la de tmux.

## Otros

| atajo | qué hace |
|---|---|
| `prefijo ?` | **ver todos los atajos** (salir con `q`) |
| `prefijo r` | recargar la config (`tmux.conf`) |
| `prefijo :` | línea de comandos de tmux (p. ej. `:kill-session`) |
| `prefijo t` | reloj grande |

## Sesiones que sobreviven a reinicios

Los plugins **tmux-resurrect** y **tmux-continuum** guardan tus sesiones (ventanas, paneles, carpetas y lo que se veía en cada panel) cada 15 minutos. Al abrir tmux después de reiniciar o apagar, se restauran solas.

| atajo | qué hace |
|---|---|
| `prefijo Ctrl+s` | guardar ahora |
| `prefijo Ctrl+r` | restaurar lo último guardado |

Los programas que estaban corriendo (un servidor, un build) no vuelven a arrancar solos: se restauran la distribución y las carpetas, y relanzas el comando.

## Flujo típico

```bash
tmux new -A -s proyecto   # entrar (o crear) la sesión del proyecto
# prefijo |  -> editor a la izquierda, terminal a la derecha
# prefijo c  -> otra ventana para el servidor / logs
# prefijo d  -> irse; todo sigue corriendo
tmux a -t proyecto        # volver más tarde, aunque hayas cerrado kitty
```

## Configuración

- `dotfiles/tmux/tmux.conf` (enlazado a `~/.config/tmux`): prefijo, atajos, ratón, opciones. Se aplica con `prefijo r`.
- La barra de estado y los bordes toman los colores del tema activo (`dotfiles/themes/templates/tmux.conf`); cambiar de tema con `Super + T` también recarga tmux.
- Los plugins los instala Nix (`modules/features/shell.nix` → `/etc/tmux/plugins.conf`); sus opciones están al final de `tmux.conf`.
