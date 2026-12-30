#!/usr/bin/env node
// Cerebro del proyecto (Obsidian) — hooks y utilidades de mantenimiento (Clipping Editing Automation Tool).
// Sin dependencias. Modos: start | track | gate | precompact | lint
//
//   start       SessionStart  -> inyecta "Estado actual" + índice compacto del cerebro
//   track       PostToolUse   -> registra qué archivos del proyecto se editan en la sesión
//   gate        Stop          -> si hubo trabajo real y nada se guardó, pide registrarlo (una vez por ciclo)
//   precompact  PreCompact    -> instrucciones para que el resumen conserve lo importante
//   lint        manual        -> salud del cerebro: huérfanas, enlaces rotos, frontmatter, obsoletas

import fs from 'node:fs';
import path from 'node:path';

const BRAIN = 'Cerebro';
const EXCLUDED_FROM_INDEX = ['Plantillas', 'Bases', 'Bandeja', 'Clips', 'Videos']; // Videos/Clips se resumen aparte (pueden ser cientos)
const GATE_MIN_FILES = 3; // archivos distintos editados (fuera del cerebro) para pedir registro
const START_CHAR_CAP = 9000; // SessionStart: por encima de 10 000 el hook se guarda en archivo
const STATE_TTL_DAYS = 7;

const mode = process.argv[2] || '';
const projectDir = path.resolve(process.env.CLAUDE_PROJECT_DIR || process.cwd());
const brainDir = path.join(projectDir, BRAIN);
const stateDir = path.join(projectDir, '.claude', '.state');

// ---------- utilidades ----------
function readStdinJson() {
  try {
    const raw = fs.readFileSync(0, 'utf8');
    return raw.trim() ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function walk(dir, out = []) {
  let entries = [];
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const e of entries) {
    if (e.name.startsWith('.') || ['node_modules', 'dist', 'build', 'coverage', 'vendor', 'workspace', 'output', 'engine', 'assets'].includes(e.name)) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (e.isFile() && e.name.toLowerCase().endsWith('.md')) out.push(p);
  }
  return out;
}

function unquote(v) {
  v = v.trim();
  if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) return v.slice(1, -1);
  return v;
}

function parseNote(file) {
  const text = fs.readFileSync(file, 'utf8').replace(/^﻿/, '');
  const m = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?/);
  const fm = {};
  let body = text;
  if (m) {
    body = text.slice(m[0].length);
    let key = null;
    for (const line of m[1].split(/\r?\n/)) {
      const kv = line.match(/^([A-Za-z0-9_áéíóúñÁÉÍÓÚÑ-]+):\s*(.*)$/);
      if (kv) {
        key = kv[1];
        const val = kv[2].trim();
        if (val === '') fm[key] = [];
        else if (val.startsWith('[') && val.endsWith(']')) fm[key] = val.slice(1, -1).split(',').map(unquote).filter(Boolean);
        else fm[key] = unquote(val);
      } else if (key && /^\s*-\s+/.test(line)) {
        if (!Array.isArray(fm[key])) fm[key] = fm[key] ? [fm[key]] : [];
        fm[key].push(unquote(line.replace(/^\s*-\s+/, '')));
      }
    }
  }
  return { fm, body, text, hasFm: !!m };
}

function loadNotes() {
  return walk(brainDir).map((file) => {
    const rel = path.relative(brainDir, file).replace(/\\/g, '/');
    const top = rel.includes('/') ? rel.split('/')[0] : '';
    const n = parseNote(file);
    return { file, rel, top, name: path.basename(file, '.md'), mtime: fs.statSync(file).mtimeMs, ...n };
  });
}

function stripCode(text) {
  return text.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '');
}

function wikilinks(text) {
  const out = [];
  const re = /\[\[([^\]|#^]+?)(?:[#^][^\]|]*)?(?:\|[^\]]*)?\]\]/g;
  let m;
  const clean = stripCode(text);
  while ((m = re.exec(clean))) out.push(m[1].trim());
  return out;
}

function trunc(s, n) {
  s = String(s || '').replace(/\s+/g, ' ').trim();
  return s.length > n ? s.slice(0, n - 1) + '…' : s;
}

function isInside(child, parent) {
  const rel = path.relative(parent, child);
  return rel !== '' && !rel.startsWith('..') && !path.isAbsolute(rel);
}

// ---------- estado de sesión ----------
function statePath(sessionId) {
  return path.join(stateDir, `${String(sessionId || 'sin-sesion').replace(/[^\w-]/g, '_')}.json`);
}
function loadState(sessionId) {
  try {
    return JSON.parse(fs.readFileSync(statePath(sessionId), 'utf8'));
  } catch {
    return { edits: [], brainWrites: 0, nudges: 0 };
  }
}
function saveState(sessionId, st) {
  fs.mkdirSync(stateDir, { recursive: true });
  fs.writeFileSync(statePath(sessionId), JSON.stringify(st));
  // limpieza de estados viejos
  const limit = Date.now() - STATE_TTL_DAYS * 86400000;
  for (const f of fs.readdirSync(stateDir)) {
    const p = path.join(stateDir, f);
    try {
      if (fs.statSync(p).mtimeMs < limit) fs.unlinkSync(p);
    } catch {}
  }
}

// ---------- modos ----------
function modeStart() {
  const input = readStdinJson();
  const notes = loadNotes();
  const out = [];
  out.push('# 🧠 Cerebro del proyecto (Obsidian · carpeta `Cerebro/`)');
  out.push(
    'Memoria persistente de este proyecto. Protocolo completo en `.claude/CLAUDE.md` y skill `cerebro`. ' +
      'Antes de investigar/decidir algo, busca aquí (Grep en `Cerebro/` o lee la nota). ' +
      'Al terminar trabajo relevante, regístralo (skill `cerebro-cierre`).'
  );

  // --- motor y perfil de estilo (onboarding por persona)
  const profDir = path.join(projectDir, 'perfiles');
  let profiles = [];
  try { profiles = fs.readdirSync(profDir).filter((f) => f.endsWith('.yaml') && !f.endsWith('.example.yaml')); } catch {}
  let active = '';
  try { active = fs.readFileSync(path.join(profDir, '.activo'), 'utf8').trim(); } catch {}
  if (active && !profiles.includes(`${active}.yaml`)) active = '';
  if (!active && profiles.length === 1) active = profiles[0].replace(/\.yaml$/, '');
  if (!fs.existsSync(path.join(projectDir, '.venv')))
    out.push('\n⚠️ **SETUP PENDIENTE:** falta el motor (`.venv`). Ejecuta `node scripts/setup.mjs` antes de procesar videos.');
  if (!active && profiles.length > 1) {
    out.push(`\n🎬 Hay ${profiles.length} perfiles (${profiles.map((f) => f.replace(/\.yaml$/, '')).join(', ')}) y ninguno activo. Pregunta al usuario cuál es y ejecuta \`node scripts/clipper.mjs profile use <nombre>\` (o crea uno nuevo con la skill \`estilo\`).`);
  } else if (!active) {
    out.push(
      '\n🎬 **ONBOARDING PENDIENTE (primera sesión de esta persona):** no hay perfil de estilo activo. ' +
        'ANTES de cualquier otra cosa invoca la skill `estilo` y hazle al usuario las preguntas de estilo ' +
        '(subtítulos, encuadre, animaciones, criterios de selección). Sin perfil no se procesan videos.'
    );
  } else {
    const pn = notes.find((n) => n.rel === `Perfiles/Perfil ${active}.md`);
    out.push(`\n🎬 Perfil activo: **${active}**${pn ? ' — ' + trunc(pn.fm.resumen, 220) : ''}. Para procesar un video: skill \`clip\` (o \`/clip <url>\`). Ayuda: \`node scripts/clipper.mjs status\`.`);
  }
  try {
    const wdir = path.join(projectDir, 'workspace');
    const jobs = fs.readdirSync(wdir, { withFileTypes: true }).filter((d) => d.isDirectory() && !d.name.startsWith('_'))
      .map((d) => ({ id: d.name, m: fs.statSync(path.join(wdir, d.name)).mtimeMs })).sort((a, b) => b.m - a.m).slice(0, 3);
    if (jobs.length) {
      out.push('\n### Trabajos recientes (workspace/<id>/)');
      for (const j of jobs) {
        let title = j.id;
        try { title = JSON.parse(fs.readFileSync(path.join(wdir, j.id, 'info.json'), 'utf8')).title || j.id; } catch {}
        const has = (f) => fs.existsSync(path.join(wdir, j.id, f));
        const stage = has('clips') ? 'renderizado' : has('selection.json') ? 'seleccionado (falta render)' : has('candidates.md') ? 'analizado (falta selección)' : has('transcript.json') ? 'transcrito' : 'descargado';
        out.push(`- \`${j.id}\` «${trunc(title, 60)}» — ${stage}`);
      }
    }
  } catch {}

  const estado = notes.find((n) => n.rel === 'Estado actual.md');
  if (estado) {
    out.push('\n## Estado actual\n' + estado.body.replace(/^# .*\r?\n/, '').replace(/\r\n/g, '\n').trim().slice(0, 3000));
    if (estado.body.length > 3000) out.push('…(recortado; lee `Cerebro/Estado actual.md`)');
  } else {
    out.push('\n⚠️ Falta `Cerebro/Estado actual.md`. Créalo desde `Cerebro/Plantillas/`.');
  }

  const idx = notes.filter(
    (n) => !EXCLUDED_FROM_INDEX.includes(n.top) && n.rel !== 'Estado actual.md' && n.rel !== 'Inicio.md'
  );
  const byTipo = (t) => idx.filter((n) => n.fm.tipo === t);
  const dead = (n) => ['reemplazada', 'descartada', 'obsoleto', 'obsoleta'].includes(String(n.fm.estado || ''));
  const line = (n) =>
    `- [[${n.name}]]${n.fm.estado ? ' · ' + n.fm.estado : ''} — ${trunc(n.fm.resumen || '(sin resumen)', 130)}`;

  const sections = [
    ['Proyecto y guías', idx.filter((n) => ['proyecto', 'guia'].includes(n.fm.tipo)), 99],
    ['Perfiles de estilo', byTipo('perfil'), 99],
    ['Decisiones', byTipo('decision').filter((n) => !dead(n)), 99],
    ['Funcionalidades', byTipo('funcionalidad'), 99],
    ['Conocimiento', byTipo('conocimiento').filter((n) => !dead(n)), 99],
    ['Referencias', byTipo('referencia').filter((n) => !dead(n)), 99],
    [
      'Sesiones recientes',
      byTipo('sesion')
        .sort((a, b) => String(b.fm.fecha || b.name).localeCompare(String(a.fm.fecha || a.name)))
        .slice(0, 5),
      5,
    ],
  ];
  const known = new Set(['proyecto', 'guia', 'decision', 'funcionalidad', 'conocimiento', 'referencia', 'sesion', 'perfil', 'video', 'clip']);
  const sinTipo = idx.filter((n) => !known.has(n.fm.tipo));
  if (sinTipo.length) sections.push(['Sin clasificar (falta `tipo`)', sinTipo, 99]);

  out.push('\n## Índice (nota · estado — resumen)');
  let used = out.join('\n').length;
  let omitted = 0;
  for (const [title, list] of sections) {
    if (!list.length) continue;
    const head = `\n### ${title} (${list.length})`;
    const lines = [];
    for (const n of list) {
      const l = line(n);
      if (used + head.length + lines.join('\n').length + l.length + 40 > START_CHAR_CAP) {
        omitted++;
        continue;
      }
      lines.push(l);
    }
    out.push(head, ...lines);
    used = out.join('\n').length;
  }
  if (omitted) out.push(`\n…(+${omitted} notas fuera de este resumen: busca en \`Cerebro/\` con Grep u \`obsidian search\`).`);

  const vids = notes.filter((n) => n.top === 'Videos').sort((a, b) => b.mtime - a.mtime);
  const clips = notes.filter((n) => n.top === 'Clips');
  if (vids.length || clips.length) {
    out.push(`\n### Producción (${vids.length} videos · ${clips.length} clips) — detalle en \`Cerebro/Videos/\`, \`Cerebro/Clips/\` y \`Cerebro/Bases/Clips.base\``);
    for (const v of vids.slice(0, 4)) out.push(`- [[${v.name}]] — ${trunc(v.fm.resumen, 110)}`);
    const measured = clips.filter((n) => n.fm.vistas && String(n.fm.vistas).trim()).length;
    out.push(`- Clips con métricas registradas: ${measured}/${clips.length}. Lo aprendido: [[Qué funciona en mis clips]].`);
  }

  const bandeja = notes.filter((n) => n.top === 'Bandeja').length;
  if (bandeja) out.push(`\n📥 Bandeja: ${bandeja} nota(s) del usuario sin triar en \`Cerebro/Bandeja/\`. Léelas si son relevantes; NO las modifiques.`);
  if (!idx.length) out.push('\n(El cerebro aún no tiene notas de contenido: empieza a registrar a medida que trabajas.)');

  let text = out.join('\n');
  if (text.length > 9800) text = text.slice(0, 9800) + '\n…(recortado)';
  process.stdout.write(
    JSON.stringify({ hookSpecificOutput: { hookEventName: 'SessionStart', additionalContext: text } })
  );
}

function modeTrack() {
  const input = readStdinJson();
  const fp = input.tool_input && (input.tool_input.file_path || input.tool_input.notebook_path);
  if (!fp) return;
  const abs = path.resolve(input.cwd || projectDir, fp);
  const st = loadState(input.session_id);
  if (isInside(abs, brainDir)) {
    st.edits = []; // se registró conocimiento: se reinicia el ciclo
    st.brainWrites = (st.brainWrites || 0) + 1;
  } else if (isInside(abs, projectDir)) {
    const rel = path.relative(projectDir, abs).replace(/\\/g, '/');
    if (/^(\.claude|\.obsidian|\.git|\.venv|\.cache|node_modules|workspace|output|perfiles)\//.test(rel)) return; // maquinaria, no trabajo del proyecto
    if (!st.edits.includes(rel)) st.edits.push(rel);
  } else return;
  saveState(input.session_id, st);
}

function modeGate() {
  const input = readStdinJson();
  if (input.stop_hook_active) return; // ya estamos continuando por un Stop hook: no insistir
  const st = loadState(input.session_id);
  if ((st.edits || []).length < GATE_MIN_FILES) return;
  const files = st.edits.slice(0, 8).join(', ') + (st.edits.length > 8 ? ` … (+${st.edits.length - 8})` : '');
  const reason =
    `Cerebro: en esta sesión editaste ${st.edits.length} archivos (${files}) y no se ha guardado nada en \`Cerebro/\`. ` +
    'Antes de cerrar, aplica la skill `cerebro-cierre`: nota de sesión, decisiones/conocimiento nuevos (si los hay) y actualiza `Estado actual`. ' +
    'Si no hay nada que valga la pena conservar, di en una línea que no hay nada que registrar y termina.';
  st.edits = [];
  st.nudges = (st.nudges || 0) + 1;
  saveState(input.session_id, st);
  process.stdout.write(JSON.stringify({ decision: 'block', reason }));
}

function modePrecompact() {
  readStdinJson();
  process.stdout.write(
    'Al resumir, conserva con prioridad: (1) decisiones tomadas y su porqué, (2) tareas abiertas y siguiente paso, ' +
      '(3) rutas/archivos clave tocados, (4) errores resueltos y su causa, (5) qué se guardó ya en `Cerebro/` y qué falta guardar, ' +
      '(6) el trabajo de clipping en curso: id del job (`workspace/<id>/`), en qué etapa está (fetch / selección / render), perfil activo y clips pendientes. ' +
      'Los detalles que ya viven en `Cerebro/` se pueden resumir con un enlace [[Nota]] en lugar de repetirlos.'
  );
}

function modeLint() {
  const notes = loadNotes().filter((n) => !['Plantillas', 'Bases'].includes(n.top));
  const byName = new Map();
  for (const n of notes) byName.set(n.name.toLowerCase(), n);
  const allNames = new Map();
  for (const f of walk(projectDir)) {
    const rel = path.relative(projectDir, f).replace(/\\/g, '/');
    if (/(^|\/)node_modules\//.test(rel)) continue;
    allNames.set(path.basename(f, '.md').toLowerCase(), true);
  }
  const inbound = new Map(notes.map((n) => [n.name.toLowerCase(), 0]));
  const broken = [];
  const missing = [];
  const stale = [];
  const dup = [];
  const seen = new Map();
  const required = ['tipo', 'resumen', 'creado'];
  const now = Date.now();

  for (const n of notes) {
    const key = n.name.toLowerCase();
    if (seen.has(key)) dup.push(`${n.rel} ↔ ${seen.get(key)}`);
    seen.set(key, n.rel);
    if (n.top === 'Bandeja') continue; // notas del usuario: no se auditan
    const miss = required.filter((k) => !n.fm[k] || (Array.isArray(n.fm[k]) && !n.fm[k].length));
    if (!n.hasFm) missing.push(`${n.rel}: sin frontmatter`);
    else if (miss.length) missing.push(`${n.rel}: falta ${miss.join(', ')}`);
    for (const target of new Set(wikilinks(n.text))) {
      const t = target.toLowerCase();
      if (inbound.has(t) && t !== key) inbound.set(t, inbound.get(t) + 1);
      if (!allNames.has(t) && !/\.(base|canvas|png|jpe?g|pdf|svg|webp)$/i.test(target)) broken.push(`${n.rel} → [[${target}]]`);
    }
    const upd = Date.parse(n.fm.actualizado || '') || n.mtime;
    if (['vigente', 'activo', 'aceptada', 'en-curso'].includes(String(n.fm.estado)) && now - upd > 90 * 86400000)
      stale.push(`${n.rel}: sin actualizar desde ${new Date(upd).toISOString().slice(0, 10)}`);
  }
  const orphans = notes
    .filter((n) => n.top !== 'Bandeja' && n.rel !== 'Inicio.md' && inbound.get(n.name.toLowerCase()) === 0)
    .map((n) => n.rel);

  const sec = (t, a) => (a.length ? `\n## ${t} (${a.length})\n` + a.map((x) => '- ' + x).join('\n') : `\n## ${t}: ✅ ninguno`);
  process.stdout.write(
    `# Salud del cerebro — ${notes.length} notas\n` +
      sec('Enlaces rotos', broken) +
      sec('Notas huérfanas (nadie las enlaza)', orphans) +
      sec('Frontmatter incompleto', missing) +
      sec('Posiblemente obsoletas (>90 días)', stale) +
      sec('Nombres duplicados', dup) +
      '\n'
  );
}

try {
  if (mode === 'start') modeStart();
  else if (mode === 'track') modeTrack();
  else if (mode === 'gate') modeGate();
  else if (mode === 'precompact') modePrecompact();
  else if (mode === 'lint') modeLint();
  else process.stderr.write('Uso: brain.mjs start|track|gate|precompact|lint\n');
} catch (err) {
  // Un hook del cerebro nunca debe romper la sesión.
  process.stderr.write(`[cerebro:${mode}] ${err && err.message}\n`);
}
process.exit(0);
