"""Rutas del proyecto. Todo cuelga de la raíz del repositorio (que también es el vault de Obsidian)."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("CLIPPER_ROOT") or Path(__file__).resolve().parents[2]).resolve()
WORK = ROOT / "workspace"      # descargas, transcripciones, intermedios (se puede borrar)
OUT = ROOT / "output"          # clips finales listos para subir
PROFILES = ROOT / "perfiles"   # un YAML por persona/canal + .activo
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
MODELS = ASSETS / "models"
BRAIN = ROOT / "Cerebro"
CACHE = ROOT / ".cache"        # modelos de Whisper (HF_HOME)

YUNET = MODELS / "face_detection_yunet_2023mar.onnx"
