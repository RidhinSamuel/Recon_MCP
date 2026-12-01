// Installs free (MIT) beUI components from the public shadcn registry at beui.dev into src/.
// Same result as `npx shadcn add @beui/<name>`, without the interactive CLI.
// beUI Pro components need a paid BEUI_PRO_TOKEN; pass --pro and set the token to pull from pro.beui.dev instead.
//
// Usage: node scripts/add-beui.mjs card collapsible button-base
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const pro = process.argv.includes("--pro");
const names = process.argv.slice(2).filter((a) => !a.startsWith("--"));
const base = pro ? "https://pro.beui.dev/r" : "https://beui.dev/r";
const headers = pro ? { Authorization: `Bearer ${process.env.BEUI_PRO_TOKEN}` } : {};
const seen = new Set();
const deps = new Set();

async function add(name) {
  if (seen.has(name)) return;
  seen.add(name);
  const url = name.startsWith("http") ? name : `${base}/${name}.json`;
  const res = await fetch(url, { headers });
  if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
  const item = await res.json();
  for (const d of item.dependencies ?? []) deps.add(d);
  for (const file of item.files ?? []) {
    if (!file.content) continue;
    // Registry targets use shadcn alias placeholders (@components/..., @lib/...); map them onto src/.
    const rel = (file.target || file.path).replace(/^src\//, "").replace(/^@(components|lib|hooks)\//, "$1/");
    const out = path.join("src", rel);
    await mkdir(path.dirname(out), { recursive: true });
    await writeFile(out, file.content);
    console.log(`wrote ${out}`);
  }
  if (item.cssVars || item.css) console.log(`note: ${item.name} ships CSS variables; see ${url}`);
  for (const dep of item.registryDependencies ?? []) await add(dep);
}

for (const n of names) await add(n);
console.log(`npm dependencies: ${[...deps].join(" ") || "(none)"}`);
