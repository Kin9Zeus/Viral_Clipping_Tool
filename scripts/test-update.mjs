#!/usr/bin/env node
// Prueba de scripts/update.mjs con carpetas sintéticas (no instala nada ni usa la red):
//   node scripts/test-update.mjs
// Comprueba qué se actualiza, qué se conserva y qué no se toca nunca.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const realUpdate = path.join(path.dirname(fileURLToPath(import.meta.url)), 'update.mjs');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'vct-upd-'));
const at = (root, rel) => path.join(root, ...rel.split('/'));
const put = (root, rel, text) => { fs.mkdirSync(path.dirname(at(root, rel)), { recursive: true }); fs.writeFileSync(at(root, rel), text); };
const get = (root, rel) => fs.readFileSync(at(root, rel), 'utf8');
const has = (root, rel) => fs.existsSync(at(root, rel));
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);

// Un «zip descomprimido»: archivos + update.mjs + MANIFEST.json (como lo deja make-zip).
const release = (name, commit, files) => {
  const root = path.join(tmp, name);
  for (const [rel, text] of Object.entries(files)) put(root, rel, text);
  fs.mkdirSync(path.join(root, 'scripts'), { recursive: true });
  fs.copyFileSync(realUpdate, path.join(root, 'scripts', 'update.mjs'));
  const archivos = {};
  for (const f of walk(root).map((f) => path.relative(root, f).split(path.sep).join('/')).sort()) {
    archivos[f] = crypto.createHash('sha256').update(fs.readFileSync(at(root, f))).digest('hex');
  }
  fs.writeFileSync(path.join(root, 'MANIFEST.json'), JSON.stringify({ version: { commit, fecha: '2026-01-01' }, archivos }));
  return root;
};
const install = (name, from, withManifest = true) => {
  const root = path.join(tmp, name);
  fs.cpSync(from, root, { recursive: true });
  if (!withManifest) fs.rmSync(path.join(root, 'MANIFEST.json'));
  // lo personal de cada instalación
  put(root, 'perfiles/yo.yaml', 'mio'); put(root, 'workspace/j/x.txt', 'trabajo'); put(root, 'output/v/o.mp4', 'clip');
  put(root, '.venv/marca', 'venv'); put(root, 'Cerebro/Bandeja/n.md', 'bandeja'); put(root, 'Cerebro/Sesiones/s.md', 'sesion');
  put(root, 'Cerebro/Videos/v.md', 'video'); put(root, 'Cerebro/Clips/c.md', 'clip'); put(root, 'perfiles/cookies.txt', 'secreto');
  return root;
};
const update = (src, target, ...extra) => spawnSync(process.execPath, [path.join(src, 'scripts', 'update.mjs'), '--target', target, '--no-verify', ...extra], { encoding: 'utf8' });
const personal = (t) => {
  assert.equal(get(t, 'perfiles/yo.yaml'), 'mio'); assert.equal(get(t, 'perfiles/cookies.txt'), 'secreto');
  assert.equal(get(t, 'workspace/j/x.txt'), 'trabajo'); assert.equal(get(t, 'output/v/o.mp4'), 'clip');
  assert.equal(get(t, '.venv/marca'), 'venv'); assert.equal(get(t, 'Cerebro/Bandeja/n.md'), 'bandeja');
  assert.equal(get(t, 'Cerebro/Sesiones/s.md'), 'sesion'); assert.equal(get(t, 'Cerebro/Videos/v.md'), 'video');
  assert.equal(get(t, 'Cerebro/Clips/c.md'), 'clip');
};

const base = {
  'scripts/clipper.mjs': 'a', 'engine/clipper/mod.py': 'v1', 'engine/clipper/gone.py': 'g',
  '.claude/skills/s1/SKILL.md': 's1v1', '.claude/skills/s2/SKILL.md': 's2v1',
  'Cerebro/Funcionalidades/F.md': 'f1', 'Cerebro/Estado actual.md': 'plantilla1', 'perfiles/ejemplo.example.yaml': 'e1',
  '.obsidian/app.json': 'o1', 'README.md': 'r1',
};
const r1 = release('r1', 'aaa1111', base);
const r2 = release('r2', 'bbb2222', {
  ...Object.fromEntries(Object.entries(base).filter(([k]) => k !== 'engine/clipper/gone.py')),
  'engine/clipper/mod.py': 'v2', '.claude/skills/s1/SKILL.md': 's1v2', '.claude/skills/s2/SKILL.md': 's2v2',
  'Cerebro/Funcionalidades/F.md': 'f2', 'Cerebro/Conocimiento/N.md': 'nueva', 'Cerebro/Estado actual.md': 'plantilla2',
  '.obsidian/app.json': 'o2', 'README.md': 'r2', 'perfiles/ejemplo.example.yaml': 'e2',
});

// 1) Instalación con registro: se actualiza lo del producto y se conserva lo de la persona
{
  const t = install('t1', r1);
  put(t, '.claude/skills/s1/SKILL.md', 's1 mio'); put(t, 'Cerebro/Estado actual.md', 'mis notas'); put(t, 'Cerebro/Funcionalidades/F.md', 'f1 mio');
  put(t, 'engine/clipper/viejo.py', 'sobra');
  const sim = update(r2, t, '--dry-run');
  assert.equal(sim.status, 0, sim.stderr); assert.equal(get(t, 'engine/clipper/mod.py'), 'v1', 'la simulación no debe escribir');
  const r = update(r2, t);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(get(t, 'engine/clipper/mod.py'), 'v2'); assert.ok(!has(t, 'engine/clipper/gone.py'), 'lo que el producto quitó se quita');
  assert.ok(!has(t, 'engine/clipper/viejo.py'), 'engine/ se espeja');
  assert.equal(get(t, '.claude/skills/s2/SKILL.md'), 's2v2', 'lo no modificado se actualiza');
  assert.equal(get(t, '.claude/skills/s1/SKILL.md'), 's1 mio', 'lo modificado se conserva');
  assert.equal(get(t, 'Cerebro/Funcionalidades/F.md'), 'f1 mio');
  const aparte = fs.readdirSync(path.join(t, '.actualizaciones'))[0];
  assert.equal(get(t, `.actualizaciones/${aparte}/nuevas-versiones/.claude/skills/s1/SKILL.md`), 's1v2');
  assert.equal(get(t, `.actualizaciones/${aparte}/nuevas-versiones/Cerebro/Funcionalidades/F.md`), 'f2');
  assert.equal(get(t, 'Cerebro/Conocimiento/N.md'), 'nueva', 'las notas nuevas se añaden');
  assert.equal(get(t, 'Cerebro/Estado actual.md'), 'mis notas', 'Estado actual es de la persona');
  assert.equal(get(t, '.obsidian/app.json'), 'o1', 'los ajustes de Obsidian no se pisan');
  assert.equal(get(t, 'README.md'), 'r2'); assert.equal(get(t, 'perfiles/ejemplo.example.yaml'), 'e2');
  personal(t);
  assert.equal(JSON.parse(get(t, 'MANIFEST.json')).version.commit, 'bbb2222');
  // 2) segunda vez: nada que hacer (lo conservado no vuelve a avisar porque el producto no lo cambió)
  const again = update(r2, t);
  assert.equal(again.status, 0); assert.match(again.stdout, /Ya tienes la última versión/);
  // un archivo borrado por error se restaura
  fs.rmSync(at(t, 'engine/clipper/mod.py'));
  assert.equal(update(r2, t).status, 0); assert.equal(get(t, 'engine/clipper/mod.py'), 'v2');
}

// 2b) Aunque la persona no haya tocado Estado actual, la plantilla nueva no lo pisa (ahí viven sus notas de trabajo)
{
  const t = install('t1b', r1);
  assert.equal(update(r2, t).status, 0);
  assert.equal(get(t, 'Cerebro/Estado actual.md'), 'plantilla1'); assert.equal(get(t, '.obsidian/app.json'), 'o1');
}

// 3) Instalación anterior al registro (sin MANIFEST.json): las skills se reemplazan con copia; las notas distintas se conservan
{
  const t = install('t2', r1, false);
  put(t, '.claude/skills/s1/SKILL.md', 's1 mio'); put(t, 'Cerebro/Funcionalidades/F.md', 'f1 mio');
  const r = update(r2, t);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(get(t, '.claude/skills/s1/SKILL.md'), 's1v2');
  const aparte = fs.readdirSync(path.join(t, '.actualizaciones'))[0];
  assert.equal(get(t, `.actualizaciones/${aparte}/anteriores/.claude/skills/s1/SKILL.md`), 's1 mio');
  assert.equal(get(t, 'Cerebro/Funcionalidades/F.md'), 'f1 mio');
  assert.equal(get(t, 'engine/clipper/mod.py'), 'v2'); personal(t);
}

// 4) Protecciones
{
  const t = install('t3', r1);
  fs.mkdirSync(path.join(t, '.git'));
  const git = update(r2, t); assert.notEqual(git.status, 0); assert.match(git.stderr, /repositorio git/);
  const vacio = path.join(tmp, 'vacio'); fs.mkdirSync(vacio);
  const no = update(r2, vacio); assert.notEqual(no.status, 0); assert.match(no.stderr, /no parece una instalación/);
  const mismo = update(r2, r2); assert.notEqual(mismo.status, 0);
}

// 5) Un zip mal descomprimido (nombres dañados o contenido distinto) se rechaza ANTES de tocar la instalación
{
  const t = install('t4', r1);
  const dañado = path.join(tmp, 'r2-nombres'); fs.cpSync(r2, dañado, { recursive: true });
  fs.renameSync(at(dañado, 'Cerebro/Conocimiento/N.md'), at(dañado, 'Cerebro/Conocimiento/N+¦.md'));
  const a = update(dañado, t); assert.notEqual(a.status, 0); assert.match(a.stderr, /no está bien descomprimido/);
  const roto = path.join(tmp, 'r2-contenido'); fs.cpSync(r2, roto, { recursive: true });
  put(roto, 'README.md', 'otro texto');
  const b = update(roto, t); assert.notEqual(b.status, 0); assert.match(b.stderr, /no está bien descomprimido/);
  assert.equal(get(t, 'engine/clipper/mod.py'), 'v1', 'no debe quedar nada a medias'); assert.ok(!has(t, '.actualizaciones'));
  assert.equal(JSON.parse(get(t, 'MANIFEST.json')).version.commit, 'aaa1111'); personal(t);
}

fs.rmSync(tmp, { recursive: true, force: true });
console.log('✓ update.mjs: todas las comprobaciones pasaron');
