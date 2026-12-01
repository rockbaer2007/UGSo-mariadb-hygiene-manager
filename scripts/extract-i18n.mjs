// Authoring utility: extract text fragments without changing inherited logic.
import { parse } from 'acorn';
import fs from 'node:fs';
const html = fs.readFileSync('ugso_mariadb_hygiene/app/static/index.html', 'utf8');
const values = new Set();
const add = value => {
  for (const part of value.split(/<[^>]*>|\n/)) {
    const text = part.replace(/\s+/g, ' ').trim();
    if (text.length > 1 && text.length < 4000 && /[a-zA-ZäöüÄÖÜß]/.test(text)
        && !/^[a-z0-9_.:/?*#=\-]+$/.test(text) && !/[{};]|=>/.test(text)) values.add(text);
  }
  for (const m of value.matchAll(/(?:title|aria-label|placeholder)=["']([^"']+)["']/g)) add(m[1]);
};
const walk = node => {
  if (!node || typeof node !== 'object') return;
  if (node.type === 'Literal' && typeof node.value === 'string') add(node.value);
  if (node.type === 'TemplateElement') add(node.value.cooked || '');
  for (const value of Object.values(node)) {
    if (Array.isArray(value)) value.forEach(walk);
    else if (value && typeof value === 'object') walk(value);
  }
};
// Backend progress labels are reviewed alongside the frontend overrides.
for (const entries of Object.values(JSON.parse(fs.readFileSync('scripts/locale-overrides.json','utf8')))) {
  Object.keys(entries).forEach(add);
}
for (const m of html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)) walk(parse(m[1], { ecmaVersion: 'latest' }));
walk(parse(fs.readFileSync('ugso_mariadb_hygiene/app/static/ugso.js','utf8'), {ecmaVersion:'latest'}));
walk(parse(fs.readFileSync('ugso_mariadb_hygiene/app/static/count-preview.js','utf8'), {ecmaVersion:'latest'}));
for (const locale of ['de','en']) {
  const strings = JSON.parse(fs.readFileSync(`custom_components/ugso_mariadb_hygiene/translations/${locale}.json`,'utf8'));
  const visit = obj => { for (const v of Object.values(obj)) { if (typeof v === 'string') values.add(v.replace(/\s+/g,' ').trim()); else if (v && typeof v === 'object') visit(v); } };
  visit(strings);
}
for (const line of fs.readFileSync('ugso_mariadb_hygiene/translations/de.yaml','utf8').split(String.fromCharCode(10))) {
  const text = line.trim();
  if (text.startsWith('name:') || text.startsWith('description:')) values.add(text.slice(text.indexOf(':') + 1).trim());
}
add(html.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/g, ''));
fs.writeFileSync('ugso_mariadb_hygiene/app/static/i18n-source.json', JSON.stringify([...values].sort(), null, 2) + '\n');
console.log(`${values.size} UI fragments extracted; technical identifiers are not modified.`);
