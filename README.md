<div align="center">

# ❄️ nixos-config

**niri · waybar · cyan on black**

*mi rice de NixOS en una ThinkPad L15 — principiante en esto*

![NixOS](https://img.shields.io/badge/NixOS-unstable-5277C3?style=for-the-badge&logo=nixos&logoColor=white)
![niri](https://img.shields.io/badge/WM-niri-1cffff?style=for-the-badge&labelColor=0f1419)
![flakes](https://img.shields.io/badge/flakes-enabled-1cffff?style=for-the-badge&labelColor=0f1419)

<!-- toma una captura con Ctrl+Print y guárdala como assets/screenshot.png -->
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/ff76b142-cb9f-4dd0-bec2-31addd706f26" />

</div>

---

## El setup

| | |
|---|---|
| 🪟 **wm** | [niri](https://github.com/YaLTeR/niri) — scrollable tiling en Wayland |
| 📊 **barra** | waybar, transparente con módulos flotantes |
| 🚀 **launcher** | fuzzel |
| 🐱 **terminal** | kitty |
| 🔔 **notificaciones** | swaync: panel con historial, no molestar, música, volumen y brillo |
| 🔒 **lock / logout** | swaylock-effects · wlogout |
| 💤 **idle** | swayidle con botón de cafeína en la barra |
| 🌐 **browser** | zen |
| 📁 **archivos** | dolphin |
| 🎵 **música** | psysonic |
| 🔑 **login** | sddm-astronaut |
| 🖱️ **cursor** | Bibata Modern Classic · 20px |
| 🔤 **fuente** | JetBrainsMono Nerd Font |
| 🎨 **acento** | `#1cffff` sobre `#0f1419` |

## Detallitos

- 󱄅 botón de **NixOS** en la barra que abre fuzzel
- 󰖔 **modo oscuro global** con un click: GTK, libadwaita, Qt/KDE, navegadores y Electron
- 󰅶 **modo cafeína**: apaga swayidle para que la pantalla no se bloquee
- 󰾅 **perfil de energía** en la barra: ahorro · balanceado · rendimiento
- 󰂚 **centro de notificaciones** + avisos de wifi, bluetooth, batería y tailscale
- 📶 popups de **wifi** (iwgtk) y **bluetooth** (overskride) que salen debajo de la barra
- 📸 capturas que se copian solas y se abren en **satty** para anotar
- 📋 historial del **portapapeles** con cliphist + fuzzel
- 🌗 tema de cursor, Qt y SDDM definidos en un solo lugar
- ⬆️ `nixup`: actualiza todo, muestra qué cambió y pregunta antes de aplicar

## Atajos

> `Super` = tecla de Windows · `Super + Shift + /` muestra todos los atajos

| atajo | qué hace |
|---|---|
| `Super + Space` | terminal |
| `Super + D` | launcher |
| `Super + Q` | cerrar ventana |
| `Super + O` | overview |
| `Super + ← →` / `H L` | moverse entre columnas |
| `Super + J K` | moverse entre ventanas / workspaces |
| `Super + Shift + ← →` | mover columna |
| `Super + 1…9` | ir al workspace |
| `Super + Shift + 1…9` | mandar columna al workspace |
| `Super + - =` | achicar / agrandar columna |
| `Super + F` · `Super + Shift + F` | maximizar · pantalla completa |
| `Super + V` | ventana flotante |
| `Super + Shift + S` | captura de área → satty |
| `Print` · `Ctrl + Print` · `Alt + Print` | captura: selección · pantalla · ventana |
| `Super + Ctrl + V` | historial del portapapeles |
| `Super + Alt + L` | bloquear |
| `Super + Shift + E` | menú de apagado |

## Estructura

```
.
├── flake.nix                 # inputs: nixpkgs, home-manager, zen, psysonic...
├── modules/                  # se cargan solos con import-tree
│   ├── hosts/thinkpad/       # lo propio de esta máquina
│   │   ├── configuration.nix #   boot, locale, usuario + qué features usa
│   │   ├── hardware.nix      #   discos, swap, hibernación
│   │   └── packages.nix      #   apps
│   └── features/             # un archivo por cosa
│       ├── niri.nix  waybar.nix  sddm.nix  theme.nix  idle.nix
│       ├── audio.nix  bluetooth.nix  network.nix  laptop.nix
│       ├── dev.nix  clipboard.nix  polkit.nix  notifications.nix
│       ├── dotfiles.nix      #   enlaza dotfiles/ a ~/.config (home-manager)
│       └── updates.nix       #   nh + nixup
└── dotfiles/                 # configs editables en vivo, sin rebuild
    ├── niri/  waybar/  kitty/  fuzzel/  swaync/
    ├── swaylock/  wlogout/  cava/  btop/
    ├── kde/                  # colores de Qt para el modo oscuro
    └── wallpapers/
```

Los dotfiles se enlazan con `mkOutOfStoreSymlink`, así que editar `dotfiles/niri/config.kdl` se aplica al instante: no hace falta rebuild.

## Instalar

```bash
git clone https://github.com/reddeimer/nixos-config ~/myNixOS
cd ~/myNixOS

# usa tu propio hardware.nix
sudo nixos-generate-config --show-hardware-config > /tmp/hw.nix
# ...y pasa sus fileSystems/swap a modules/hosts/thinkpad/hardware.nix

sudo nixos-rebuild switch --flake .#myThinkpad
```

> ⚠️ hecho para mi máquina: el usuario `diego`, las rutas a `~/myNixOS` y los discos de `hardware.nix` están fijos.

## Día a día

```bash
nh os switch   # aplicar cambios de la config
nixup          # actualizar todo (muestra la diferencia y pregunta antes)
```

---

<div align="center">

*hecho con pereza, medio obligado, con AI un poco pero con ganas y muchos rebuilds*

</div>
