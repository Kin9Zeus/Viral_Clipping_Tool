#!/usr/bin/env node
// Actualiza una instalación existente con la versión de ESTE zip (ya descomprimido en una carpeta temporal).
//   node <zip descomprimido>/scripts/update.mjs --target <carpeta instalada> [--dry-run] [--no-verify]
//
// Qué hace: reemplaza el motor, los scripts, las skills y los modelos por los del zip nuevo y añade las notas nuevas
// del cerebro. Qué NO toca nunca: perfiles/ (tu estilo y tus cookies), workspace/, output/, .venv/, tus notas
// (Estado actual, Sesiones, Bandeja, Videos, Clips, Perfiles, Adjuntos) ni los ajustes de Obsidian.
// Si cambiaste a mano un archivo gestionado (una skill, una nota del producto), se conserva tu versión y la nueva
// queda en .actualizaciones/<fecha>/nuevas-versiones/ para que decidas.
// Cada zip trae MANIFEST.json (hash de cada archivo): así se distingue «lo cambió el producto» de «lo cambiaste tú».
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const source = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const flag = (n) => args.includes(n);
const opt = (n) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : undefined; };
const dry = flag('--dry-run');
const die = (m) => { console.error(`✗ ${m}`); process.exit(1); };

const targetArg = opt('--target');
if (!targetArg) die('Indica la carpeta instalada: node scripts/update.mjs --target <carpeta> [--dry-run]');
const target = path.resolve(targetArg);

// ---------- comprobaciones previas
if (!fs.existsSync(path.join(source, 'MANIFEST.json'))) die('Este zip no trae MANIFEST.json: genera uno nuevo con scripts/make-zip.mjs.');
if (!fs.existsSync(path.join(target, 'scripts', 'clipper.mjs')) || !fs.existsSync(path.join(target, 'engine', 'clipper'))) {
  die(`${target} no parece una instalación (falta scripts/clipper.mjs o engine/clipper). Para una instalación nueva usa INSTALL.md.`);
}
// realpath: en macOS /var es un enlace a /private/var y la misma carpeta puede escribirse de dos maneras
if (fs.realpathSync(target) === fs.realpathSync(source)) die('Ejecuta el update.mjs del zip NUEVO (descomprimido aparte), no el de la carpeta instalada.');
if (fs.existsSync(path.join(target, '.git')) && !flag('--force')) {
  die('La carpeta destino es un repositorio git (copia de desarrollo): actualízala con git. Usa --force solo si de verdad quieres sobrescribirla.');
}

const sha = (f) => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const readJson = (f) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return null; } };
const abs = (root, rel) => path.join(root, ...rel.split('/'));
const posix = (p) => p.split(path.sep).join('/');

const next = readJson(path.join(source, 'MANIFEST.json'));
const prev = readJson(path.join(target, 'MANIFEST.json'));
const newFiles = next.archivos;
const oldFiles = prev?.archivos ?? null;

// ---------- el zip debe estar bien descomprimido ANTES de tocar nada (un fallo a medias dejaría la instalación mezclada)
// Caso real: el `unzip` de Git Bash en Windows daña los acentos de los nombres y los archivos «no existen».
const missing = Object.keys(newFiles).filter((rel) => !fs.existsSync(abs(source, rel)));
const corrupt = Object.entries(newFiles).filter(([rel, h]) => !missing.includes(rel) && sha(abs(source, rel)) !== h).map(([rel]) => rel);
if (missing.length || corrupt.length) {
  const ejemplo = [...missing, ...corrupt][0];
  die(`El zip no está bien descomprimido: ${missing.length} archivos faltan y ${corrupt.length} no coinciden con MANIFEST.json (p. ej. «${ejemplo}»). ` +
      'Suele pasar con el «unzip» de Git Bash en Windows, que daña los acentos de los nombres. ' +
      'Descomprímelo de nuevo en una carpeta vacía con `python -m zipfile -e "<zip>" "<carpeta>"` (sirven también `Expand-Archive` o `tar -xf`) y repite. No se ha modificado nada.');
}

// ---------- política por ruta
const starts = (rel, ...ps) => ps.some((p) => rel === p || rel.startsWith(p));
const policy = (rel) => {
  if (rel === 'MANIFEST.json') return 'registro';
  // lo de cada persona: solo se añade si falta (la plantilla de Estado actual, los ajustes de Obsidian)
  if (rel === 'Cerebro/Estado actual.md' || rel.startsWith('.obsidian/')) return 'agregar';
  if (starts(rel, 'Cerebro/Bandeja/', 'Cerebro/Sesiones/', 'Cerebro/Videos/', 'Cerebro/Clips/', 'Cerebro/Perfiles/', 'Cerebro/Adjuntos/', 'perfiles/') && rel !== 'perfiles/ejemplo.example.yaml') return 'protegido';
  if (starts(rel, '.claude/', 'Cerebro/')) return 'gestionado';
  return 'codigo'; // engine/, scripts/, assets/, instaladores, documentos
};

const now = new Date(), two = (n) => String(n).padStart(2, '0');
const stamp = `${now.getFullYear()}${two(now.getMonth() + 1)}${two(now.getDate())}-${two(now.getHours())}${two(now.getMinutes())}${two(now.getSeconds())}`;
const backupDir = path.join(target, '.actualizaciones', stamp);
const plan = { nuevo: [], actualizado: [], eliminado: [], conservado: [], reemplazadoConCopia: [], igual: 0 };
const writes = []; // {rel, from} a copiar
const removes = [];
const saveCopy = (kind, rel, from) => writes.push({ kind, rel, from });

for (const [rel, newSha] of Object.entries(newFiles)) {
  const pol = policy(rel);
  if (pol === 'protegido') continue;
  const local = abs(target, rel);
  const exists = fs.existsSync(local);
  if (!exists) { plan.nuevo.push(rel); writes.push({ kind: 'copiar', rel }); continue; }
  if (pol === 'agregar') continue;
  const localSha = sha(local);
  if (localSha === newSha) { plan.igual++; continue; }
  if (pol === 'codigo') { plan.actualizado.push(rel); writes.push({ kind: 'copiar', rel }); continue; }
  // gestionado: ¿lo cambió la persona?
  const oldSha = oldFiles?.[rel];
  if (oldSha && oldSha === newSha) { plan.igual++; continue; } // el producto no lo cambió: lo tuyo se queda
  if (oldSha) {
    if (localSha === oldSha) { plan.actualizado.push(rel); writes.push({ kind: 'copiar', rel }); }
    else { plan.conservado.push(rel); saveCopy('nueva', rel); }
  } else if (rel.startsWith('.claude/')) {
    // instalación anterior al registro: no se puede saber; se reemplaza guardando la copia anterior
    plan.reemplazadoConCopia.push(rel); writes.push({ kind: 'copiar', rel, respaldo: true });
  } else {
    plan.conservado.push(rel); saveCopy('nueva', rel);
  }
}

// ---------- archivos que el producto ya no trae
const removable = (rel) => !rel.includes('__pycache__') && !rel.endsWith('.pyc') && !rel.startsWith('assets/models/'); // los descarga setup.mjs
if (oldFiles) {
  for (const [rel, oldSha] of Object.entries(oldFiles)) {
    if (newFiles[rel] || policy(rel) === 'protegido' || policy(rel) === 'agregar' || !removable(rel)) continue;
    const local = abs(target, rel);
    if (fs.existsSync(local) && sha(local) === oldSha) { plan.eliminado.push(rel); removes.push(rel); }
  }
}
// engine/ y scripts/ son solo código del producto: se espejan (lo que sobra se quita)
const walk = (d) => fs.existsSync(d) ? fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]) : [];
for (const top of ['engine', 'scripts']) {
  for (const f of walk(path.join(target, top))) {
    const rel = posix(path.relative(target, f));
    if (!newFiles[rel] && removable(rel) && !removes.includes(rel)) { plan.eliminado.push(rel); removes.push(rel); }
  }
}

// ---------- informe del plan
const v = (m) => m ? `${m.version?.commit ?? '?'} (${m.version?.fecha ?? '?'})` : 'anterior al registro de versiones';
console.log(`Versión instalada: ${v(prev)}\nVersión nueva:     ${v(next)}\nCarpeta:           ${target}${dry ? '\n(simulación: no se escribe nada)' : ''}\n`);
const show = (titulo, lista, max = 12) => {
  if (!lista.length) return;
  console.log(`${titulo} (${lista.length})`);
  for (const r of lista.slice(0, max)) console.log(`  · ${r}`);
  if (lista.length > max) console.log(`  · … y ${lista.length - max} más`);
};
show('Nuevos', plan.nuevo);
show('Actualizados', plan.actualizado);
show('Reemplazados (con copia de la versión anterior)', plan.reemplazadoConCopia);
show('Eliminados (ya no forman parte del producto)', plan.eliminado);
show(oldFiles ? 'Conservados porque los modificaste (la versión nueva queda aparte)' : 'Conservados: difieren de la versión nueva y no hay registro de la anterior (la nueva queda aparte)', plan.conservado, 30);
const changes = plan.nuevo.length + plan.actualizado.length + plan.reemplazadoConCopia.length + plan.eliminado.length + plan.conservado.length;
console.log(`Sin cambios: ${plan.igual} archivos.`);

const same = prev?.version?.commit && prev.version.commit === next.version?.commit;
if (!changes && same) { console.log('\n✓ Ya tienes la última versión.'); process.exit(0); }
if (dry) { console.log('\nSimulación terminada. Repite sin --dry-run para aplicar.'); process.exit(0); }

// ---------- aplicar
const depFiles = ['engine/requirements.txt', 'scripts/setup.mjs'];
const depsBefore = depFiles.map((f) => fs.existsSync(abs(target, f)) ? sha(abs(target, f)) : '');
const copy = (from, to) => {
  fs.mkdirSync(path.dirname(to), { recursive: true });
  fs.copyFileSync(from, to);
  if (process.platform !== 'win32' && /\.(sh|mjs)$/.test(to)) fs.chmodSync(to, 0o755);
};
for (const w of writes) {
  const dst = abs(target, w.rel);
  if (w.kind === 'nueva') { copy(abs(source, w.rel), abs(path.join(backupDir, 'nuevas-versiones'), w.rel)); continue; }
  if (w.respaldo && fs.existsSync(dst)) copy(dst, abs(path.join(backupDir, 'anteriores'), w.rel));
  copy(abs(source, w.rel), dst);
}
for (const rel of removes) fs.rmSync(abs(target, rel), { force: true });
// carpetas vacías que quedan tras eliminar
for (const top of ['engine', 'scripts']) {
  const prune = (d) => { if (!fs.existsSync(d)) return; for (const e of fs.readdirSync(d, { withFileTypes: true })) if (e.isDirectory()) prune(path.join(d, e.name)); if (!fs.readdirSync(d).length) fs.rmdirSync(d); };
  prune(path.join(target, top));
}
// el registro nuevo describe lo instalado; si conservaste archivos tuyos, esos hashes siguen distintos (y así se sabrá)
copy(path.join(source, 'MANIFEST.json'), path.join(target, 'MANIFEST.json'));
console.log('\n✓ Archivos actualizados.');
if (fs.existsSync(backupDir)) console.log(`  Copias y versiones nuevas de lo conservado: ${backupDir}`);

// ---------- verificar (y reinstalar dependencias solo si hace falta)
if (flag('--no-verify')) process.exit(0);
const node = process.execPath;
const run = (script, extra = []) => spawnSync(node, [path.join(target, 'scripts', script), ...extra], { cwd: target, stdio: 'inherit' }).status === 0;
const depsAfter = depFiles.map((f) => fs.existsSync(abs(target, f)) ? sha(abs(target, f)) : '');
const venvPy = process.platform === 'win32' ? path.join(target, '.venv', 'Scripts', 'python.exe') : path.join(target, '.venv', 'bin', 'python');
let setupDone = false;
if (depsBefore.join() !== depsAfter.join() || !fs.existsSync(venvPy)) {
  console.log('\n▶ Cambiaron las dependencias o falta el entorno: ejecutando scripts/setup.mjs…');
  if (!run('setup.mjs')) die('Falló setup.mjs. Revisa los mensajes de arriba y la tabla de problemas de INSTALL.md.');
  setupDone = true;
}
console.log('\n▶ Diagnóstico');
let healthy = run('clipper.mjs', ['doctor']);
if (!healthy && !setupDone) {
  console.log('\n▶ El diagnóstico falló: reparando con scripts/setup.mjs…');
  if (run('setup.mjs')) healthy = run('clipper.mjs', ['doctor']);
}
if (!healthy) die('La actualización terminó pero el diagnóstico sigue fallando. Revisa los ✗ de arriba.');
console.log('\n✓ Actualización completada. Cierra y vuelve a abrir Claude Code dentro de la carpeta para cargar las skills y hooks nuevos.');
