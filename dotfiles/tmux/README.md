# tmux: guía rápida

tmux deja varias terminales dentro de una sola ventana y, lo más útil, **sesiones que siguen vivas** aunque cierres kitty: te desconectas, vuelves después y todo sigue donde lo dejaste (servidores corriendo, builds, ssh...).

Tres conceptos:

- **Sesión**: un espacio de trabajo completo (p. ej. una por proyecto). Sobrevive al cerrar la terminal.
- **Ventana**: como una pestaña dentro de la sesión. Se ven abajo, en la barra de estado.
- **Panel** (pane): una división de la ventana (lado a lado o arriba/abajo).

## El prefijo: `Ctrl+b`

Casi todo atajo es **`Ctrl+b` y luego otra tecla**: pulsas `Ctrl+b`, sueltas, y pulsas la tecla. En esta guía `prefijo x` = `Ctrl+b`, soltar, `x`.

Con el ratón activado (está en `tmux.conf`) también puedes hacer click en paneles y ventanas, arrastrar bordes para redimensionar y usar la rueda para subir por el historial.

## Desde la terminal (fuera de tmux)

| comando | qué hace |
|---|---|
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
| `prefijo c` | nueva ventana |
| `prefijo 1…9` | ir a la ventana 1…9 |
| `prefijo n` / `p` | ventana siguiente / anterior |
| `prefijo l` | última ventana usada |
| `prefijo w` | lista de ventanas de todas las sesiones |
| `prefijo ,` | renombrar la ventana |
| `prefijo &` | cerrar la ventana (pide confirmación) |

## Paneles (divisiones)

| atajo | qué hace |
|---|---|
| `prefijo %` | dividir lado a lado (izquierda \| derecha) |
| `prefijo "` | dividir arriba / abajo |
| `prefijo ← ↑ → ↓` | moverse entre paneles |
| `prefijo o` | siguiente panel |
| `prefijo z` | **zoom**: el panel ocupa toda la ventana (otra vez para volver) |
| `prefijo x` | cerrar el panel (o escribe `exit`) |
| `prefijo q` | mostrar números de panel (pulsa el número para ir) |
| `prefijo Ctrl+← ↑ → ↓` | redimensionar (mantén `Ctrl` y repite la flecha) |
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

Con el ratón: arrastrar selecciona y copia. Para usar la selección normal de kitty (copiar al portapapeles del sistema) mantén **`Shift`** mientras arrastras.

## Otros

| atajo | qué hace |
|---|---|
| `prefijo ?` | **ver todos los atajos** (salir con `q`) |
| `prefijo :` | línea de comandos de tmux (p. ej. `:source-file ~/.config/tmux/tmux.conf`) |
| `prefijo t` | reloj grande |

## Flujo típico

```bash
tmux new -A -s proyecto   # entrar (o crear) la sesión del proyecto
# prefijo %  -> editor a la izquierda, terminal a la derecha
# prefijo c  -> otra ventana para el servidor / logs
# prefijo d  -> irse; todo sigue corriendo
tmux a -t proyecto        # volver más tarde, aunque hayas cerrado kitty
```

## Configuración

`dotfiles/tmux/tmux.conf` (enlazado a `~/.config/tmux`). Por ahora solo trae lo básico: colores reales, ratón, numeración desde 1 y más historial. Cosas típicas para después: cambiar el prefijo a `Ctrl+a` o `Ctrl+Space`, dividir con `|` y `-`, moverse con `Alt+flechas` sin prefijo, y una barra de estado con los colores del tema.
