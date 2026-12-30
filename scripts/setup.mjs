#!/usr/bin/env node
// Instalación única del motor: entorno de Python, dependencias, FFmpeg, modelo de caras y comprobación final.
//   node scripts/setup.mjs
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const win = process.platform === 'win32';
const run = (cmd, args, opts = {}) => spawnSync(cmd, args, { stdio: 'inherit', cwd: root, ...opts });
const ok = (cmd, args) => { try { return spawnSync(cmd, args, { encoding: 'utf8' }).status === 0; } catch { return false; } };
const step = (m) => console.log(`\n▶ ${m}`);

// 1) Node
const major = Number(process.versions.node.split('.')[0]);
if (major < 20) { console.error(`✗ Node ${process.versions.node}: se necesita 20 o superior (yt-dlp lo usa como runtime JS de YouTube).`); process.exit(1); }
console.log(`✓ Node ${process.versions.node}`);

// 2) Python ≥ 3.10
step('Buscando Python 3.10+');
const brewBins = ['/opt/homebrew/bin', '/usr/local/bin'];
const candidates = win
  ? [['py', ['-3.12']], ['py', ['-3.11']], ['py', ['-3.10']], ['py', ['-3']], ['python', []]]
  : [...['python3.12', 'python3.11', 'python3.13', 'python3.10', 'python3', 'python'].flatMap((n) => [[n, []], ...brewBins.map((b) => [path.join(b, n), []])])];
let pyCmd = null;
for (const [c, pre] of candidates) {
  const r = spawnSync(c, [...pre, '-c', 'import sys;print(sys.version_info>=(3,10))'], { encoding: 'utf8' });
  if (r.status === 0 && r.stdout.trim() === 'True') { pyCmd = [c, pre]; break; }
}
if (!pyCmd) {
  console.error('✗ No encuentro Python 3.10 o superior.' + (process.platform === 'darwin'
    ? '\n  macOS: el Python del sistema es 3.9 y no sirve. Instala uno nuevo:  brew install python@3.12   (o https://www.python.org/downloads/)'
    : win ? '\n  Windows:  winget install -e --id Python.Python.3.12' : '\n  Linux:  sudo apt install python3 python3-venv'));
  process.exit(1);
}
console.log(`✓ Python: ${[pyCmd[0], ...pyCmd[1]].join(' ')}`);

// 3) venv + dependencias
const venvPy = win ? path.join(root, '.venv', 'Scripts', 'python.exe') : path.join(root, '.venv', 'bin', 'python');
if (!fs.existsSync(venvPy)) {
  step('Creando .venv');
  if (run(pyCmd[0], [...pyCmd[1], '-m', 'venv', '.venv']).status !== 0) {
    console.error('✗ No se pudo crear el entorno virtual.' + (!win && process.platform !== 'darwin' ? '  En Debian/Ubuntu:  sudo apt install python3-venv' : ''));
    process.exit(1);
  }
}
step('Instalando dependencias de Python (engine/requirements.txt)');
run(venvPy, ['-m', 'pip', 'install', '--upgrade', 'pip', '--quiet']);
if (run(venvPy, ['-m', 'pip', 'install', '-r', 'engine/requirements.txt']).status !== 0) {
  console.error('✗ Falló la instalación de dependencias. Si ves errores de compilación, usa Python 3.11 o 3.12 (hay ruedas precompiladas para macOS Intel y Apple Silicon).');
  process.exit(1);
}

// 4) FFmpeg (con libass: es lo que dibuja los subtítulos)
step('Comprobando FFmpeg');
const probeFfmpeg = () => {
  const r = spawnSync(venvPy, ['-c', 'import sys;sys.path.insert(0,"engine");from clipper.util import ffmpeg_bin;print(ffmpeg_bin())'], { encoding: 'utf8', cwd: root });
  return r.status === 0 ? r.stdout.trim() : null;
};
const hasAss = (f) => /\bass\b/.test(spawnSync(f, ['-hide_banner', '-filters'], { encoding: 'utf8' }).stdout || '');
let ff = probeFfmpeg();
if (!ff || !hasAss(ff)) {
  if (win && ok('winget', ['--version'])) { console.log('Instalando FFmpeg (con libass) con winget…'); run('winget', ['install', '-e', '--id', 'Gyan.FFmpeg', '--accept-source-agreements', '--accept-package-agreements']); }
  else if (process.platform === 'darwin') {
    const brew = ['brew', ...brewBins.map((b) => path.join(b, 'brew'))].find((b) => ok(b, ['--version']));
    // La fórmula `ffmpeg` de Homebrew no trae libass; `ffmpeg-full` sí (es keg-only: el proyecto la localiza solo).
    if (brew) { console.log('Instalando ffmpeg-full (con libass) con Homebrew…'); run(brew, ['install', 'ffmpeg-full']); }
    else console.log('✗ Falta FFmpeg con libass y no hay Homebrew. Instala Homebrew (https://brew.sh, te pedirá tu contraseña) y luego:  brew install ffmpeg-full');
  } else if (ok('apt-get', ['--version'])) console.log('Falta FFmpeg con libass. Instálalo con:  sudo apt install ffmpeg');
  else console.log('Falta FFmpeg con libass: instálalo con el gestor de paquetes de tu distribución.');
  ff = probeFfmpeg();
}
if (ff) {
  console.log(`✓ ffmpeg: ${ff}`);
  if (!hasAss(ff)) console.log('⚠ Este FFmpeg no incluye libass (filtro «ass»): los subtítulos no funcionarán. En macOS:  brew install ffmpeg-full');
} else console.log('⚠ FFmpeg sigue sin encontrarse: el diagnóstico final lo marcará.');

// 5) Modelo de caras (YuNet, licencia MIT, ~230 KB)
const model = path.join(root, 'assets', 'models', 'face_detection_yunet_2023mar.onnx');
const SHA = '8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4';
if (!fs.existsSync(model)) {
  step('Descargando modelo de detección de caras (YuNet)');
  fs.mkdirSync(path.dirname(model), { recursive: true });
  const res = await fetch('https://github.com/opencv/opencv_zoo/raw/f12e12798e8314f7c074a6656816c048dcc95b7a/models/face_detection_yunet/face_detection_yunet_2023mar.onnx');
  const buf = Buffer.from(await res.arrayBuffer());
  const sha = crypto.createHash('sha256').update(buf).digest('hex');
  if (sha !== SHA) { console.error(`✗ El hash del modelo no coincide (${sha}). No se guarda.`); process.exit(1); }
  fs.writeFileSync(model, buf);
}
console.log('✓ modelo de caras verificado');

// 5b) Modelos de hablante activo (LR-ASD en ONNX, MIT; versión fijada por commit y verificada por hash)
const ASD_BASE = 'https://huggingface.co/huyyxy/DeepTalk-ASD/resolve/d503621d075b63d9fa8cc5d4a3ba59ce51bd7905/v0.3.0';
const ASD = {
  'audio_frontend.onnx': 'a1b55df7105fb730196b527f3e5c8d39f4ab38013a21d01c15404e870a8a5cb3',
  'visual_frontend.onnx': 'af8e213b148d573008c14068ebb6255779b2cce1fef56416e276bd5f49ca6e29',
  'av_backend.onnx': '13ec6c03885e104b7bca0f30b0574f0e3ffc896ca6a7b9d71e75ca413c75eb55',
};
for (const [name, want] of Object.entries(ASD)) {
  const dest = path.join(root, 'assets', 'models', 'asd', name);
  const okHash = (f) => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex') === want;
  if (fs.existsSync(dest) && okHash(dest)) continue;
  step(`Descargando modelo de hablante activo: ${name}`);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  const r = await fetch(`${ASD_BASE}/${name}`);
  const buf = Buffer.from(await r.arrayBuffer());
  if (crypto.createHash('sha256').update(buf).digest('hex') !== want) { console.error(`✗ Hash distinto en ${name}; no se guarda.`); process.exit(1); }
  fs.writeFileSync(dest, buf);
}
console.log('✓ modelos de hablante activo verificados');

// 5c) Detector de objetos para resaltar lo que se menciona (YOLOX-nano, Apache-2.0, versión fijada y verificada)
const yolox = path.join(root, 'assets', 'models', 'yolox_nano.onnx');
const YSHA = 'c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d';
if (!fs.existsSync(yolox) || crypto.createHash('sha256').update(fs.readFileSync(yolox)).digest('hex') !== YSHA) {
  step('Descargando detector de objetos (YOLOX-nano)');
  fs.mkdirSync(path.dirname(yolox), { recursive: true });
  const r = await fetch('https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx');
  const buf = Buffer.from(await r.arrayBuffer());
  if (crypto.createHash('sha256').update(buf).digest('hex') !== YSHA) { console.error('✗ Hash distinto en yolox_nano.onnx; no se guarda.'); process.exit(1); }
  fs.writeFileSync(yolox, buf);
}
console.log('✓ detector de objetos verificado');

for (const d of ['workspace', 'output', 'perfiles', 'Cerebro/Sesiones']) fs.mkdirSync(path.join(root, d), { recursive: true });
const estado = path.join(root, 'Cerebro', 'Estado actual.md');
if (!fs.existsSync(estado)) fs.copyFileSync(path.join(root, 'scripts', 'template', 'Estado actual.md'), estado);

step('Diagnóstico');
const r = run('node', ['scripts/clipper.mjs', 'doctor']);
console.log(r.status === 0 ? '\n✅ Todo listo. Abre Claude Code en esta carpeta: te preguntará tu estilo y luego pásale un link con /clip <url>.'
                          : '\n⚠ Revisa los ✗ de arriba y vuelve a ejecutar este script.');
