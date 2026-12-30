#!/usr/bin/env node
// Genera el zip de instalación limpio a partir del último commit: sin .venv, medios, perfiles ni notas personales.
//   node scripts/make-zip.mjs [salida.zip]      (por defecto dist/ViralClippingTool.zip)
// Los archivos se exportan con git (sin tar) y se comprimen con zipfile de Python, que marca los nombres como UTF-8:
// así las tildes de las notas sobreviven en Windows, macOS y Linux.
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const out = path.resolve(process.argv[2] || path.join(root, 'dist', 'ViralClippingTool.zip'));
const git = (args, opts = {}) => {
  const r = spawnSync('git', ['-c', 'core.quotepath=off', ...args], { cwd: root, maxBuffer: 1 << 28, ...opts });
  if (r.status !== 0) throw new Error(`git ${args.join(' ')} falló:\n${r.stderr}`);
  return r.stdout;
};

if (spawnSync('git', ['rev-parse', 'HEAD'], { cwd: root }).status !== 0) { console.error('✗ Hace falta un repositorio git con al menos un commit (el zip sale del último commit).'); process.exit(1); }
if (git(['status', '--porcelain']).toString().trim()) console.log('⚠ Hay cambios sin commit: el zip solo incluye lo ya commiteado.');

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'vct-'));
const dir = path.join(tmp, 'ViralClippingTool');
for (const f of git(['ls-tree', '-r', '-z', '--name-only', 'HEAD']).toString('utf8').split('\0').filter(Boolean)) {
  if (f.startsWith('docs/') || f.startsWith('.github/')) continue; // portada del repositorio: no hace falta para usarlo
  const dest = path.join(dir, f);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.writeFileSync(dest, git(['cat-file', 'blob', `HEAD:${f}`]));
}

// Limpieza para distribución: el estado y la bitácora de cada persona no viajan.
fs.copyFileSync(path.join(dir, 'scripts', 'template', 'Estado actual.md'), path.join(dir, 'Cerebro', 'Estado actual.md'));
fs.rmSync(path.join(dir, 'Cerebro', 'Sesiones'), { recursive: true, force: true });
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);

// El cerebro del zip no debe traer enlaces rotos.
const lint = spawnSync('node', ['.claude/hooks/brain.mjs', 'lint'], { cwd: dir, encoding: 'utf8', env: { ...process.env, CLAUDE_PROJECT_DIR: dir } });
if (/## Enlaces rotos \(\d+\)/.test(lint.stdout || '')) { console.error('✗ Enlaces rotos en el cerebro del zip:\n' + lint.stdout); process.exit(1); }

// Novedades (últimos commits) y registro de versión: update.mjs compara con MANIFEST.json para saber qué cambió el
// producto y qué cambió la persona. Debe ser lo último que se escribe en la carpeta: lleva el hash de todo lo demás.
const log = git(['log', '--no-merges', '-n', '25', '--date=short', '--format=%ad\t%s']).toString('utf8').trim().split('\n').filter(Boolean);
fs.writeFileSync(path.join(dir, 'NOVEDADES.md'), '# Novedades\n\nÚltimos cambios del producto, del más reciente al más antiguo.\n\n' + log.map((l) => { const [d, ...t] = l.split('\t'); return `- ${d} · ${t.join(' ')}`; }).join('\n') + '\n');
const archivos = {};
for (const f of walk(dir).map((f) => path.relative(dir, f).split(path.sep).join('/')).sort()) {
  archivos[f] = crypto.createHash('sha256').update(fs.readFileSync(path.join(dir, ...f.split('/')))).digest('hex');
}
const version = { commit: git(['rev-parse', '--short', 'HEAD']).toString().trim(), fecha: git(['log', '-1', '--date=short', '--format=%ad']).toString().trim() };
fs.writeFileSync(path.join(dir, 'MANIFEST.json'), JSON.stringify({ version, archivos }, null, 1) + '\n');

fs.mkdirSync(path.dirname(out), { recursive: true });
fs.rmSync(out, { force: true });
const py = `
import os, sys, zipfile
src, out = sys.argv[1], sys.argv[2]
base = os.path.dirname(src)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for r, _, fs_ in os.walk(src):
        for f in sorted(fs_):
            p = os.path.join(r, f)
            info = zipfile.ZipInfo.from_file(p, os.path.relpath(p, base).replace(os.sep, "/"))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = ((0o755 if f.endswith((".sh", ".mjs")) else 0o644) << 16)
            with open(p, "rb") as fh:
                z.writestr(info, fh.read())
`;
let done = false;
for (const [cmd, pre] of [['python3', []], ['python', []], ['py', ['-3']]]) {
  const r = spawnSync(cmd, [...pre, '-c', py, dir, out], { encoding: 'utf8' });
  if (r.status === 0 && fs.existsSync(out)) { done = true; break; }
}
if (!done) { console.error('✗ No pude crear el zip: hace falta Python 3 (python3, python o py).'); process.exit(1); }
fs.copyFileSync(path.join(dir, 'scripts', 'template', 'INSTRUCCIONES.txt'), path.join(path.dirname(out), 'INSTRUCCIONES.txt'));
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`✓ ${out} (${(fs.statSync(out).size / 1e6).toFixed(1)} MB) · versión ${version.commit} (${version.fecha})`);
