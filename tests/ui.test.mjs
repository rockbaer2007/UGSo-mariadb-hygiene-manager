import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { parse } from 'acorn';
import { Window } from 'happy-dom';

const base = 'ugso_mariadb_hygiene/app/static/';
const html = fs.readFileSync(base + 'index.html','utf8');
const shell = fs.readFileSync(base + 'ugso.js','utf8');
const bundles = Object.fromEntries(['de','en','fr'].map(l => [l,JSON.parse(fs.readFileSync(base+`i18n/${l}.json`,'utf8'))]));

test('all inherited views and chart renderers remain available', () => {
  for (const key of ['dash','ana','ent','events','lts','opt','regeln','loeschen','protokoll','probe','hilfe']) assert.ok(html.includes(`data-tab="${key}"`),key);
  for (const key of ['dashDiagramm','dashPlatz','dashKarten','prognose','dashRing']) assert.ok(html.toLowerCase().includes(key.toLowerCase()),key);
  for (const match of html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)) parse(match[1],{ecmaVersion:'latest'});
  parse(shell,{ecmaVersion:'latest'});
});

test('three local catalogs have complete key parity', () => {
  assert.ok(Object.keys(bundles.de).length > 2900);
  for (const lang of ['en','fr']) {
    assert.deepEqual(Object.keys(bundles[lang]).sort(),Object.keys(bundles.de).sort());
    for (const [key,value] of Object.entries(bundles[lang])) assert.ok(typeof value === 'string' && value.length > 0,`${lang}: ${key}`);
  }
});

async function setup() {
  const window = new Window({url:'http://127.0.0.1:4189/',settings:{enableJavaScriptEvaluation:true}});
  window.fetch=async path => ({ok:true,json:async()=>bundles[String(path).includes('fr.json')?'fr':'en']});
  window.document.write(html.replace(/<script[\s\S]*?<\/script>/g,''));
  window.eval(shell);
  window.document.dispatchEvent(new window.Event('DOMContentLoaded'));
  await new Promise(r=>setTimeout(r,40));
  return window;
}

test('language buttons translate views and preserve source entity identifiers',async()=>{
  const window=await setup();
  try {
    const root=window.document;
    const entity=root.createElement('code');entity.textContent='sensor.ugso_test';root.body.append(entity);
    root.querySelector('[data-locale="en"]').click();await new Promise(r=>setTimeout(r,100));
    assert.equal(root.documentElement.lang,'en');
    assert.equal(root.querySelector('[data-tab="ent"]').textContent,'Entities');
    assert.equal(root.querySelector('[data-tab="regeln"]').textContent,'Rules');
    root.querySelector('[data-locale="fr"]').click();await new Promise(r=>setTimeout(r,100));
    assert.equal(root.documentElement.lang,'fr');
    assert.match(root.querySelector('[data-tab="regeln"]').textContent,/Règles/i);
    assert.equal(entity.textContent,'sensor.ugso_test');
    root.querySelector('[data-locale="de"]').click();await new Promise(r=>setTimeout(r,100));
    assert.equal(root.querySelector('[data-tab="ent"]').textContent,'Entitäten');
  } finally { await window.happyDOM.abort(); }
});

test('manual theme and language preferences are stored independently',async()=>{
  const window=await setup();
  try {
    window.document.querySelector('[data-theme-choice="dark"]').click();
    assert.equal(window.document.documentElement.dataset.theme,'dark');
    assert.equal(window.localStorage.getItem('ugso-db-theme'),'dark');
    window.document.querySelector('[data-theme-choice="light"]').click();
    assert.equal(window.document.documentElement.dataset.theme,'light');
    window.document.querySelector('[data-theme-choice="auto"]').click();
    assert.equal(window.document.documentElement.dataset.theme,undefined);
    window.document.querySelector('[data-locale="fr"]').click();await new Promise(r=>setTimeout(r,100));
    assert.equal(window.localStorage.getItem('ugso-db-locale'),'fr');
  } finally { await window.happyDOM.abort(); }
});

test('newly rendered text and dialogs follow the chosen language; input values stay unchanged',async()=>{
  const window=await setup();
  try {
    window.document.querySelector('[data-locale="en"]').click();await new Promise(r=>setTimeout(r,80));
    const div=window.document.createElement('div');div.innerHTML='<button title="Analyse starten">Regeln</button><input value="Regeln"> <code>sensor.rules</code>';
    window.document.body.append(div);await new Promise(r=>setTimeout(r,80));
    assert.equal(div.querySelector('button').textContent,'Rules');
    assert.equal(div.querySelector('button').title,'Start analysis');
    assert.equal(div.querySelector('input').value,'Regeln');
    assert.equal(div.querySelector('code').textContent,'sensor.rules');
  } finally {await window.happyDOM.abort();}
});
