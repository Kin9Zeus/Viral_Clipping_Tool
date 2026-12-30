#!/usr/bin/env node
// Lanzador del motor de clipping, igual en Windows, macOS y Linux.
//   node scripts/clipper.mjs <comando> [opciones]      (comandos: doctor, fetch, render, profile, preview-styles, status…)
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const py = process.platform === 'win32'
  ? path.join(root, '.venv', 'Scripts', 'python.exe')
  : path.join(root, '.venv', 'bin', 'python');

if (!fs.existsSync(py)) {
  console.error('✗ Falta el entorno de Python (.venv). Ejecuta una vez:  node scripts/setup.mjs');
  process.exit(3);
}

// Apps lanzadas desde Finder/Dock en macOS no heredan el PATH de la terminal: se añaden los sitios habituales.
const extraPath = process.platform === 'win32' ? [] : ['/opt/homebrew/bin', '/usr/local/bin', '/opt/local/bin'];
const env = {
  ...process.env,
  PATH: [...(process.env.PATH ? process.env.PATH.split(path.delimiter) : []), ...extraPath].join(path.delimiter),
  PYTHONUTF8: '1',
  PYTHONIOENCODING: 'utf-8',
  PYTHONPATH: path.join(root, 'engine') + (process.env.PYTHONPATH ? path.delimiter + process.env.PYTHONPATH : ''),
  CLIPPER_ROOT: root,
  HF_HOME: process.env.HF_HOME || path.join(root, '.cache', 'huggingface'),
};
const res = spawnSync(py, ['-m', 'clipper', ...process.argv.slice(2)], { cwd: root, env, stdio: 'inherit' });
process.exit(res.status ?? 1);
