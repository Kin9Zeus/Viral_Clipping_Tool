"""Resaltado con seguimiento: marca algo de la escena y la marca se mueve con ello.

Qué se resalta, por prioridad (nunca cosas al azar, que se verían como ruido):
1. lo que Claude indique en `selection.json` (`"highlights": [{"time": s_del_video, "box": [x,y,w,h] 0–1}]`),
2. un objeto que se **menciona** en el audio y que el detector (YOLOX-nano, 80 clases COCO) ve en pantalla,
3. si no hay nada de eso, la cara de quien habla en el primer momento fuerte (una sola vez).

Las coordenadas son las del video fuente ya cortado: la marca se dibuja **antes** del reencuadre, así que la cámara
virtual, el fondo desenfocado o el diseño apilado la transforman solos. La posición se anima con `sendcmd`.
"""
from __future__ import annotations

import subprocess
import unicodedata
from pathlib import Path

import numpy as np

from .paths import MODELS, YUNET
from .util import ffmpeg_bin, log

YOLOX = MODELS / "yolox_nano.onnx"
FPS = 6
LIFE = 2.2
MAX_MARKS = 3
CONF = 0.45   # con menos, un tejado puede pasar por persona

# clase COCO → palabras que la mencionan (sin tildes, en minúscula).
# «persona/gente» no está: se dice todo el rato y marcaría a alguien cualquiera.
MENTIONS: dict[int, tuple[str, ...]] = {
    1: ("bicicleta", "bici", "bike", "bicycle"), 2: ("carro", "coche", "auto", "car"),
    3: ("moto", "motorcycle", "motocicleta"), 4: ("avion", "airplane", "plane"), 5: ("bus", "autobus"), 6: ("tren", "train"),
    7: ("camion", "truck"), 8: ("barco", "boat"), 14: ("pajaro", "bird"), 15: ("gato", "cat"), 16: ("perro", "dog"),
    17: ("caballo", "horse"), 24: ("mochila", "backpack", "morral"), 25: ("paraguas", "umbrella"), 26: ("bolso", "handbag", "cartera"),
    28: ("maleta", "suitcase"), 32: ("balon", "pelota", "ball"), 39: ("botella", "bottle"), 40: ("vino", "wine"),
    41: ("taza", "cup", "vaso"), 45: ("tazon", "bowl"), 46: ("banana", "banano"), 47: ("manzana", "apple"),
    53: ("pizza",), 55: ("torta", "pastel", "cake"), 56: ("silla", "chair"), 57: ("sofa", "couch"), 59: ("cama", "bed"),
    60: ("mesa", "table"), 62: ("televisor", "tv", "television", "pantalla", "screen"), 63: ("laptop", "computadora", "computer", "portatil"),
    64: ("mouse",), 66: ("teclado", "keyboard"), 67: ("celular", "telefono", "phone", "movil"), 73: ("libro", "book"), 74: ("reloj", "clock"),
}


def _norm(word: str) -> str:
    base = unicodedata.normalize("NFD", word.lower())
    return "".join(c for c in base if c.isalnum())


def mentioned(words: list[dict]) -> list[tuple[float, int]]:
    """[(instante, clase COCO)] de los objetos nombrados en el clip."""
    table = {k: c for c, keys in MENTIONS.items() for k in keys}
    out = []
    for w in words:
        key = _norm(w["w"])
        cls = table.get(key, table.get(key[:-1]) if key.endswith("s") else None)
        if cls is not None:
            out.append((w["s"], cls))
    return out


def _frames(video: Path, start: float, length: float, W: int, H: int, fps: int = FPS):
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-ss", f"{start:.3f}", "-t", f"{length:.3f}", "-i", str(video),
           "-an", "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=False).stdout
    size = W * H * 3
    return [np.frombuffer(raw, np.uint8, size, i * size).reshape(H, W, 3) for i in range(len(raw) // size)]


# ---------------------------------------------------------------- detectores
class Yolox:
    SIZE = 416

    def __init__(self):
        import onnxruntime as ort
        self.sess = ort.InferenceSession(str(YOLOX), providers=["CPUExecutionProvider"])
        grids, strides = [], []
        for s in (8, 16, 32):
            n = self.SIZE // s
            gx, gy = np.meshgrid(np.arange(n), np.arange(n))
            grids.append(np.stack([gx, gy], 2).reshape(-1, 2))
            strides.append(np.full((n * n, 1), s))
        self.grid, self.stride = np.concatenate(grids), np.concatenate(strides)

    def detect(self, img: np.ndarray, cls: int) -> list[tuple[float, float, float, float]]:
        """Cajas (x, y, w, h) de la clase pedida, en píxeles de `img`, de más a menos segura."""
        import cv2
        h, w = img.shape[:2]
        r = min(self.SIZE / h, self.SIZE / w)
        pad = np.full((self.SIZE, self.SIZE, 3), 114, np.uint8)
        small = cv2.resize(img, (int(w * r), int(h * r)))
        pad[: small.shape[0], : small.shape[1]] = small
        x = pad.transpose(2, 0, 1)[None].astype(np.float32)
        out = self.sess.run(None, {self.sess.get_inputs()[0].name: x})[0][0]
        score = out[:, 4] * out[:, 5 + cls]
        boxes = []
        for i in np.argsort(score)[::-1][:40]:
            if score[i] < CONF:
                break
            cx, cy = (out[i, :2] + self.grid[i]) * self.stride[i, 0]
            bw, bh = np.exp(out[i, 2:4]) * self.stride[i, 0]
            boxes.append(((cx - bw / 2) / r, (cy - bh / 2) / r, bw / r, bh / r))
        return boxes


def _faces(img: np.ndarray, det) -> list[tuple[float, float, float, float]]:
    """Caras del fotograma, de mayor a menor."""
    _, faces = det.detect(img)
    if faces is None:
        return []
    return sorted((tuple(float(v) for v in f[:4]) for f in faces), key=lambda b: -b[2] * b[3])


# ---------------------------------------------------------------- seguimiento
def _smooth(track: list[tuple[float, tuple]]) -> list[tuple[float, tuple]]:
    boxes = np.array([b for _, b in track], float)
    out = boxes.copy()
    for i in range(len(boxes)):
        out[i] = boxes[max(0, i - 2): i + 3].mean(axis=0)
    return [(t, tuple(out[i])) for i, (t, _) in enumerate(track)]


def _follow(candidates: list[list[tuple]]) -> list[tuple[int, tuple]]:
    """Se queda con un mismo objeto: en cada fotograma, la caja más cercana a la anterior. Si salta lejos o
    desaparece dos fotogramas seguidos, la pista termina (mejor corta que pasando de un objeto a otro)."""
    found: list[tuple[int, tuple]] = []
    for k, boxes in enumerate(candidates):
        if not found:
            if boxes:
                found.append((k, boxes[0]))
            continue
        last_k, (x, y, w, h) = found[-1]
        if k - last_k > 2:
            break
        dist = lambda b: ((b[0] + b[2] / 2 - x - w / 2) ** 2 + (b[1] + b[3] / 2 - y - h / 2) ** 2) ** 0.5
        near = min(boxes, key=dist, default=None)
        if near is not None and dist(near) <= 0.8 * max(w, h):
            found.append((k, near))
    return found


def _track_detector(video, t0, W, H, find) -> list[tuple[float, tuple]] | None:
    frames = _frames(video, t0, LIFE, W, H)
    found = _follow([find(f) for f in frames])
    if not frames or len(found) < 0.5 * len(frames):
        return None
    ks = [k for k, _ in found]
    cols = [np.interp(range(ks[0], ks[-1] + 1), ks, [b[i] for _, b in found]) for i in range(4)]
    return _smooth([(t0 + k / FPS, tuple(c[j] for c in cols)) for j, k in enumerate(range(ks[0], ks[-1] + 1))])


def _track_template(video, t0, length, box, W, H) -> list[tuple[float, tuple]] | None:
    """Sigue la zona indicada comparando su aspecto fotograma a fotograma. El modelo se actualiza cuando el parecido
    es claro (las cosas giran y cambian de tamaño) y, si se pierde, la marca se queda un instante donde estaba."""
    import cv2
    fps = 2 * FPS
    frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in _frames(video, t0, length, W, H, fps)]
    x, y, w, h = int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)
    if not frames or w < 12 or h < 12:
        return None
    first = tpl = frames[0][y:y + h, x:x + w]
    track = [(t0, (x, y, w, h))]
    for k, gray in enumerate(frames[1:], 1):
        m = max(w, h) // 2 + 20
        x0, y0 = max(0, x - m), max(0, y - m)
        area = gray[y0: y + h + m, x0: x + w + m]
        if area.shape[0] < h or area.shape[1] < w:
            break
        score, loc = max((cv2.minMaxLoc(cv2.matchTemplate(area, ref, cv2.TM_CCOEFF_NORMED))[1::2] for ref in (tpl, first)),
                         key=lambda r: r[0])
        if score < 0.45:
            break
        x, y = x0 + loc[0], y0 + loc[1]
        if score > 0.65:
            tpl = gray[y:y + h, x:x + w]
        track.append((t0 + k / fps, (x, y, w, h)))
    track = _smooth(track)
    # Claude vio ahí algo que señalar: al menos un segundo en pantalla aunque el seguimiento se pierda
    last_t, last_box = track[-1]
    while last_t - t0 < min(1.0, length) - 1e-6:
        last_t += 1 / fps
        track.append((last_t, last_box))
    return track


def find_marks(video: Path, words: list[dict], W: int, H: int, duration: float, manual: list[dict],
               moments: list[float]) -> list[dict]:
    """[{t, end, track, kind}] en píxeles del video cortado. `manual`: [{t, box, duration}] en tiempo del clip."""
    marks: list[dict] = []

    def add(track, kind):
        if track and all(track[0][0] > m["end"] + 0.5 or track[-1][0] < m["t"] - 0.5 for m in marks):
            marks.append({"t": round(track[0][0], 2), "end": round(min(track[-1][0] + 1 / FPS, duration), 2), "track": track, "kind": kind})

    for m in manual[:MAX_MARKS]:
        add(_track_template(video, m["t"], float(m.get("duration", LIFE)), m["box"], W, H), "indicado")
    said = mentioned(words)
    if said and YOLOX.exists() and len(marks) < MAX_MARKS:
        yolo = Yolox()
        for t, cls in said:
            if len(marks) >= MAX_MARKS:
                break
            def find(f, cls=cls):
                # ni lo que ocupa casi todo el cuadro ni un punto diminuto se «resaltan»
                return [b for b in yolo.detect(f, cls) if b[2] * b[3] < 0.45 * W * H and b[3] >= 0.08 * H]
            add(_track_detector(video, max(0.0, t - 0.3), W, H, find), MENTIONS[cls][0])
    if not marks and moments and YUNET.exists():
        import cv2
        det = cv2.FaceDetectorYN.create(str(YUNET), "", (W, H), 0.7, 0.3, 20)
        def small_face(f):
            # en un primer plano rodear la cara entera no aporta y estorba: solo caras pequeñas en el cuadro
            faces = _faces(f, det)
            if not faces or faces[0][3] >= 0.3 * H:
                return []
            # solo quien está hacia el centro: marcar a alguien del borde sería señalar a un desconocido
            return [b for b in faces if 0.2 * W <= b[0] + b[2] / 2 <= 0.8 * W]
        add(_track_detector(video, max(0.0, moments[0] - 0.2), W, H, small_face), "cara")
    return marks


# ---------------------------------------------------------------- dibujo
def _bgr(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)


def _marker(kind: str, bw: float, bh: float, color: str, W: int, H: int) -> tuple[np.ndarray, float, float]:
    """PNG BGRA de la marca y el punto (dx, dy) de la imagen que debe coincidir con el centro de la caja."""
    import cv2
    col = (*_bgr(color), 255)
    black = (0, 0, 0, 170)
    th = max(4, round(H / 140))
    if kind == "foco":
        img = np.zeros((H * 2, W * 2, 4), np.uint8)
        img[..., 3] = 155
        axes = (int(bw * 0.8) + 10, int(bh * 0.8) + 10)
        cv2.ellipse(img, (W, H), axes, 0, 0, 360, (0, 0, 0, 0), -1, cv2.LINE_AA)
        cv2.ellipse(img, (W, H), axes, 0, 0, 360, col, th, cv2.LINE_AA)
        return img, W, H
    pad = th * 3
    if kind == "flecha":
        s = max(60, int(H * 0.13))
        img = np.zeros((s + pad, s, 4), np.uint8)
        pts = np.array([[s * .32, 4], [s * .68, 4], [s * .68, s * .5], [s - 4, s * .5], [s * .5, s - 4],
                        [4, s * .5], [s * .32, s * .5]], np.int32)
        cv2.fillPoly(img, [pts], col, cv2.LINE_AA)
        cv2.polylines(img, [pts], True, black, max(3, th // 2), cv2.LINE_AA)
        return img, s / 2, s + pad + bh / 2
    w, h = int(bw * 1.15) + pad * 2, int(bh * 1.15) + pad * 2
    img = np.zeros((h, w, 4), np.uint8)
    if kind == "circulo":
        for c, t in ((black, th + 4), (col, th)):
            cv2.ellipse(img, (w // 2, h // 2), (w // 2 - th - 2, h // 2 - th - 2), -6, -20, 335, c, t, cv2.LINE_AA)
    else:  # esquinas
        lx, ly = w // 4, h // 4
        for c, t in ((black, th + 6), (col, th + 1)):
            for cx, sx in ((th, 1), (w - th, -1)):
                for cy, sy in ((th, 1), (h - th, -1)):
                    cv2.line(img, (cx, cy), (cx + sx * lx, cy), c, t, cv2.LINE_AA)
                    cv2.line(img, (cx, cy), (cx, cy + sy * ly), c, t, cv2.LINE_AA)
    return img, w / 2, h / 2


def manual_boxes(items, start: float, end: float, remap, size: tuple[int, int], crop) -> list[dict]:
    """Entradas de `selection.json` → [{t, box, duration}] en tiempo del clip y fracciones del video ya recortado.

    `time` es el segundo del video fuente y `box` son fracciones del cuadro original; `crop` = (w, h, x, y) si se
    quitaron barras negras. Una entrada mal escrita se salta con un aviso."""
    W, H = size
    cw, ch, cx, cy = crop or (W, H, 0, 0)
    out = []
    for item in items if isinstance(items, list) else []:
        try:
            t = float(item["time"])
            x, y, w, h = (float(v) for v in item["box"])
            if not start <= t <= end:
                continue
            x0, y0 = max(0.0, (x * W - cx) / cw), max(0.0, (y * H - cy) / ch)
            x1, y1 = min(1.0, ((x + w) * W - cx) / cw), min(1.0, ((y + h) * H - cy) / ch)
            if x1 - x0 <= 0 or y1 - y0 <= 0:
                raise ValueError("la zona queda fuera del cuadro")
            out.append({"t": remap(t), "box": [x0, y0, x1 - x0, y1 - y0], "duration": float(item.get("duration", LIFE))})
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            log(f"   ⚠ resaltado ignorado en selection.json ({exc!r})")
    return out


def visible(marks: list[dict], window) -> list[dict]:
    """Solo las marcas que se van a ver: `window(t)` devuelve los rectángulos (x, y, w, h) del video que salen en
    pantalla en ese instante; el centro de la marca debe caer dentro casi todo el tiempo."""
    out = []
    for m in marks:
        inside = [any(x <= b[0] + b[2] / 2 <= x + w and y <= b[1] + b[3] / 2 <= y + h for x, y, w, h in window(t))
                  for t, b in m["track"]]
        if sum(inside) >= 0.8 * len(inside):
            out.append(m)
    return out


def build_filter(marks: list[dict], style: str, color: str, W: int, H: int, work: Path, rel: str) -> str:
    """Grafo que toma [0:v] y entrega [src] con las marcas animadas. `rel` es la carpeta del clip respecto al job."""
    import cv2
    if not marks:
        return ""
    cmds: list[str] = []
    graph: list[str] = []
    cur = "[0:v]"
    for i, m in enumerate(marks):
        sizes = np.array([b[2:4] for _, b in m["track"]])
        bw, bh = np.median(sizes, axis=0)
        img, dx, dy = _marker(style, float(bw), float(bh), color, W, H)
        cv2.imwrite(str(work / f"marca{i}.png"), img)
        ts = [t for t, _ in m["track"]]
        cx = [b[0] + b[2] / 2 for _, b in m["track"]]
        cy = [b[1] + b[3] / 2 for _, b in m["track"]]
        first = None
        for t in np.arange(ts[0], ts[-1] + 0.001, 1 / 15):
            x, y = int(np.interp(t, ts, cx) - dx), int(np.interp(t, ts, cy) - dy)
            if style == "flecha":
                y += int(14 * abs(np.sin(t * 9)))
            first = first or (x, y)
            cmds.append(f"{t:.3f} overlay@hl{i} x {x}, overlay@hl{i} y {y};")
        nxt = "[src]" if i == len(marks) - 1 else f"[hl{i}o]"
        graph.append(f"movie={rel}/marca{i}.png,format=rgba[mk{i}]")
        graph.append(f"{cur}[mk{i}]overlay@hl{i}=x={first[0]}:y={first[1]}:eval=frame:"
                     f"enable='between(t,{m['t']},{m['end']})'{nxt}")
        cur = nxt
    (work / "marcas.txt").write_text("\n".join(cmds) + "\n", encoding="utf-8")
    # el primer overlay recibe los comandos: sendcmd va delante, en la cadena del video
    graph[1] = graph[1].replace("[0:v]", "[hlin]", 1)
    return ";".join([f"[0:v]sendcmd=f={rel}/marcas.txt[hlin]", *graph])


def describe(marks: list[dict]) -> str:
    return ", ".join(f"{m['kind']} ({m['t']:.0f}s)" for m in marks)


def safe_find(*args) -> list[dict]:
    try:
        return find_marks(*args)
    except Exception as exc:   # el resaltado es un adorno: nunca debe tumbar el clip
        log(f"   ⚠ no pude resaltar nada: {exc}")
        return []
