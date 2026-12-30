#!/usr/bin/env bash
# Instalador para macOS y Linux: prerrequisitos (Node 20+, Python 3.10+, FFmpeg) + entorno del proyecto.
#   bash install.sh
set -euo pipefail
cd "$(dirname "$0")"

say()  { printf '\n\033[1m▶ %s\033[0m\n' "$*"; }
ok()   { printf '✓ %s\n' "$*"; }
fail() { printf '\033[31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

have() { command -v "$1" >/dev/null 2>&1; }
node_ok() { have node && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ]; }
py_ok() {
  for p in python3.12 python3.11 python3.13 python3.10 python3 python /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12; do
    if have "$p" && "$p" -c 'import sys; import venv, ensurepip; sys.exit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null; then return 0; fi
  done
  return 1
}

# Homebrew puede estar instalado pero fuera del PATH de esta terminal
for b in /opt/homebrew/bin /usr/local/bin; do [ -x "$b/brew" ] && eval "$("$b/brew" shellenv)" && break || true; done

OS="$(uname -s)"
say "Sistema: $OS $(uname -m)"
missing=()
node_ok  || missing+=(node)
py_ok    || missing+=(python)
# FFmpeg debe traer libass (subtítulos). En macOS la fórmula `ffmpeg` de Homebrew NO la trae: hace falta `ffmpeg-full`.
ass_ok() {
  for f in ffmpeg "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg" "/usr/local/opt/ffmpeg-full/bin/ffmpeg"; do
    if { have "$f" || [ -x "$f" ]; } && "$f" -hide_banner -filters 2>/dev/null | grep -qE ' ass '; then return 0; fi
  done
  return 1
}
ass_ok || missing+=(ffmpeg)

if [ "${#missing[@]}" -gt 0 ]; then
  say "Faltan: ${missing[*]}"
  if [ "$OS" = "Darwin" ]; then
    have brew || fail "Falta Homebrew, necesario para instalar ${missing[*]}. Instálalo UNA vez desde Terminal (te pedirá tu contraseña): 
  /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"
Después vuelve a ejecutar:  bash install.sh"
    pkgs=()
    for m in "${missing[@]}"; do case "$m" in node) pkgs+=(node);; python) pkgs+=(python@3.12);; ffmpeg) pkgs+=(ffmpeg-full);; esac; done
    brew install "${pkgs[@]}"
    hash -r
  elif have apt-get; then
    cmds="sudo apt-get update && sudo apt-get install -y nodejs npm python3 python3-venv ffmpeg"
    SUDO="sudo"; [ "$(id -u)" = "0" ] && SUDO=""
    if [ -z "$SUDO" ] || sudo -n true 2>/dev/null; then
      $SUDO apt-get update && $SUDO apt-get install -y nodejs npm python3 python3-venv ffmpeg
      node_ok || fail "El Node de apt es anterior a 20. Instala Node 20+ (https://nodejs.org o nvm) y repite."
    else
      fail "Hace falta instalar paquetes con permisos de administrador. Ejecuta en tu terminal:
  $cmds
(si tu Node es anterior a 20, instala Node 20+ desde https://nodejs.org) y repite:  bash install.sh"
    fi
  else
    fail "Instala manualmente Node 20+, Python 3.10+ y FFmpeg (con libass) y repite:  bash install.sh"
  fi
fi

node_ok || fail "Node 20+ no disponible tras la instalación."
py_ok   || fail "Python 3.10+ no disponible tras la instalación (en macOS: brew install python@3.12)."
ass_ok || fail "FFmpeg con libass no disponible tras la instalación (macOS: brew install ffmpeg-full)."
ok "Node $(node -v) · FFmpeg con libass"

say "Instalando el proyecto (entorno de Python, dependencias, modelos)"
node scripts/setup.mjs
