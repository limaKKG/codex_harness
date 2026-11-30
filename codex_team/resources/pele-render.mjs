import { readFile, realpath } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { dirname, isAbsolute, join, relative, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const RENDERER = {
  name: 'pele',
  version: '1.13.0',
  license: 'MIT',
  integrity: 'sha512-Ie8UKY9x00MsuR3jO6AzUwzK2Z6MIV3Tf4EDdITiuk8Uaz8K7g0R082WqsqNaSU8DdgkrRvZThzhit83mi/uiw==',
};
const MAX_INPUT_BYTES = 2_000_000;
const MAX_SOURCE_CHARS = 50_000;
const MAX_SVG_CHARS = 1_000_000;
const MAX_TOTAL_SVG_CHARS = 8_000_000;
const THEMES = {
  light: {
    bg: '#ffffff', fg: '#182635', muted: '#536375', line: '#334e68', surface: '#edf4fb',
    'surface-alt': '#f5f8fc', border: '#9bafc3', accent: '#2363a5', critical: '#b63838',
  },
  dark: {
    bg: '#111820', fg: '#e6edf5', muted: '#a8b8c9', line: '#a9c3df', surface: '#1d2d3e',
    'surface-alt': '#182534', border: '#68839e', accent: '#82b9f0', critical: '#ff9b9b',
  },
};

function object(value, fields, label) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error(`${label} must be an object`);
  }
  const unknown = Object.keys(value).filter(key => !fields.includes(key));
  if (unknown.length) throw new Error(`${label} has unsupported fields: ${unknown.join(', ')}`);
}

async function input() {
  const chunks = [];
  let length = 0;
  for await (const chunk of process.stdin) {
    length += chunk.length;
    if (length > MAX_INPUT_BYTES) throw new Error(`Renderer input exceeds ${MAX_INPUT_BYTES} bytes`);
    chunks.push(chunk);
  }
  const request = JSON.parse(Buffer.concat(chunks).toString('utf8'));
  object(request, ['diagrams', 'theme'], 'Renderer input');
  if (!Array.isArray(request.diagrams) || request.diagrams.length < 1 || request.diagrams.length > 32) {
    throw new Error('Renderer input needs between 1 and 32 diagrams');
  }
  const theme = request.theme ?? 'light';
  if (typeof theme !== 'string' || !Object.hasOwn(THEMES, theme)) {
    throw new Error('Renderer theme must be light or dark');
  }
  const ids = new Set();
  for (const diagram of request.diagrams) {
    object(diagram, ['id', 'source'], 'Diagram');
    if (typeof diagram.id !== 'string' || !/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(diagram.id) || ids.has(diagram.id)) {
      throw new Error('Diagram IDs must be distinct safe identifiers of at most 64 characters');
    }
    if (typeof diagram.source !== 'string' || !diagram.source.trim()) {
      throw new Error(`Diagram ${diagram.id} needs nonempty source text`);
    }
    ids.add(diagram.id);
  }
  return { diagrams: request.diagrams, theme };
}

async function loadRenderer(runtime) {
  if (Number(process.versions.node.split('.')[0]) < 20) throw new Error('Pele rendering requires Node.js 20 or newer');
  const root = await realpath(resolve(runtime));
  const require = createRequire(pathToFileURL(join(root, 'package.json')));
  const packagePath = await realpath(require.resolve('pele/package.json'));
  const expectedPath = await realpath(join(root, 'node_modules', 'pele', 'package.json'));
  if (packagePath !== expectedPath) throw new Error('Pele must resolve from the selected managed runtime');
  const metadata = JSON.parse(await readFile(packagePath, 'utf8'));
  const lock = JSON.parse(await readFile(join(root, 'package-lock.json'), 'utf8'));
  const locked = lock.packages?.['node_modules/pele'];
  if (metadata.name !== RENDERER.name || metadata.version !== RENDERER.version || metadata.license !== RENDERER.license
      || Object.keys(metadata.dependencies ?? {}).length || locked?.version !== RENDERER.version
      || locked.integrity !== RENDERER.integrity) {
    throw new Error('The managed Pele package or lockfile does not match the pinned release');
  }
  const entry = await realpath(require.resolve('pele'));
  const entryRelative = relative(dirname(packagePath), entry);
  if (entryRelative.startsWith('..') || isAbsolute(entryRelative)) {
    throw new Error('Pele entry point leaves the verified package directory');
  }
  const module = await import(pathToFileURL(entry).href);
  if (typeof module.render !== 'function') throw new Error('The pinned Pele runtime does not expose render()');
  return module;
}

function themed(svg, theme) {
  const colors = THEMES[theme];
  const variables = Object.entries(colors).map(([name, value]) => `--pele-${name}:${value}`).join(';');
  const declarations = `${variables};background:${colors.bg};`;
  const end = svg.indexOf('>');
  const root = svg.slice(0, end + 1);
  if (!/^<svg\b/.test(root) || !/\bstyle="/.test(root)) throw new Error('Pele returned an unexpected SVG root');
  return root.replace(/\bstyle="/, `style="${declarations}`) + svg.slice(end + 1);
}

function safeSvg(svg) {
  if (typeof svg !== 'string' || !svg.startsWith('<svg ') || !svg.endsWith('</svg>')) {
    throw new Error('Pele returned invalid SVG output');
  }
  const tags = svg.match(/<(?:[^"'>]|"[^"]*"|'[^']*')*>/g) ?? [];
  for (const tag of tags) {
    if (/<\s*(?:script|foreignObject|image|a|iframe|object|embed|animate|animateTransform|set)\b/i.test(tag)
        || /\son[a-z0-9_-]+\s*=/i.test(tag)) {
      throw new Error('Pele output contains active markup outside the static-diagram policy');
    }
    for (const match of tag.matchAll(/\s(?:href|xlink:href)\s*=\s*(?:"([^"]*)"|'([^']*)')/gi)) {
      if (!/^#[A-Za-z0-9_-]+$/.test(match[1] ?? match[2])) {
        throw new Error('Pele output contains an external resource reference');
      }
    }
    for (const match of tag.matchAll(/url\(\s*(['"]?)(.*?)\1\s*\)/gi)) {
      if (!/^#[A-Za-z0-9_-]+$/.test(match[2])) {
        throw new Error('Pele output contains an external CSS resource');
      }
    }
  }
}

function diagnostic(error, fallback) {
  const result = {
    code: typeof error.code === 'string' ? error.code : fallback,
    message: String(error.message ?? error).slice(0, 2000),
  };
  for (const field of ['line', 'column']) {
    if (Number.isInteger(error[field]) && error[field] >= 0) result[field] = error[field];
  }
  if (typeof error.snippet === 'string' && error.snippet) result.snippet = error.snippet.slice(0, 1000);
  return result;
}

async function main() {
  const args = process.argv.slice(2);
  if (args.length !== 2 || args[0] !== '--runtime' || !args[1]) {
    throw new Error('Usage: node pele-render.mjs --runtime MANAGED_RUNTIME_DIRECTORY');
  }
  const request = await input();
  const pele = await loadRenderer(args[1]);
  const diagrams = [];
  let total = 0;
  for (const diagram of request.diagrams) {
    try {
      if (diagram.source.length > MAX_SOURCE_CHARS) {
        throw Object.assign(new Error(`Diagram source exceeds ${MAX_SOURCE_CHARS} characters`), { code: 'limit' });
      }
      const result = pele.render(diagram.source, {
        idPrefix: `team_${diagram.id}`, links: false, images: false, linkSchemes: [], imageSchemes: [],
        limit: MAX_SOURCE_CHARS, outputLimit: MAX_SVG_CHARS, maxEdges: 1000,
        fontFamily: 'sans-serif', fontFamilyMono: 'monospace', fontSize: 16, padding: 24, autoDirection: false,
      });
      if (!Number.isFinite(result.width) || !Number.isFinite(result.height) || result.width <= 0 || result.height <= 0) {
        throw new Error('Pele returned invalid diagram dimensions');
      }
      const svg = themed(result.svg, request.theme);
      if (svg.length > MAX_SVG_CHARS || total + svg.length > MAX_TOTAL_SVG_CHARS) {
        throw Object.assign(new Error('SVG output exceeds the renderer output limit'), { code: 'limit' });
      }
      safeSvg(svg);
      total += svg.length;
      diagrams.push({ id: diagram.id, status: 'rendered', svg, width: result.width, height: result.height,
        type: result.type, mermaidType: result.mermaidType, diagnostics: [] });
    } catch (error) {
      diagrams.push({ id: diagram.id, status: 'error', diagnostics: [diagnostic(error, 'render-error')] });
    }
  }
  const ok = diagrams.every(diagram => diagram.status === 'rendered');
  process.stdout.write(JSON.stringify({ renderer: { ...RENDERER, verified: true }, ok, diagrams }) + '\n');
  process.exitCode = ok ? 0 : 1;
}

try {
  await main();
} catch (error) {
  process.stdout.write(JSON.stringify({ renderer: { ...RENDERER, verified: false }, ok: false, diagrams: [],
    diagnostics: [diagnostic(error, 'renderer-error')] }) + '\n');
  process.exitCode = 1;
}
