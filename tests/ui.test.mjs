import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { parse } from 'acorn';
import { Window } from 'happy-dom';

const base = 'ugso_mariadb_hygiene/app/static/';
const html = fs.readFileSync(base + 'index.html','utf8');
const shell = fs.readFileSync(base + 'ugso.js','utf8');
const bundles = Object.fromEntries(['de','en','fr'].map(l => [l,JSON.parse(fs.readFileSync(base+`i18n/${l}.json`,'utf8'))]));

test('MariaDB attribute sample is labelled as a sample in all locales',async()=>{
  const window=await setup();
  try {
    const inline=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)]
      .map(m=>m[1]).find(s=>s.includes('function dashKarten('));
    const node=parse(inline,{ecmaVersion:'latest'}).body.find(n=>n.type==='FunctionDeclaration' && n.id.name==='dashKarten');
    window.eval('const D_ZWEIG={}; const esc=String,zahl=String,mb=String,dMio=String,dDatum=String,dProz=String; '+inline.slice(node.start,node.end));
    const container=window.document.createElement('div');window.document.body.append(container);
    for (const [locale,expected] of [['de',/Stichprobe/],['en',/Sample/],['fr',/Échantillon/]]) {
      window.document.querySelector(`[data-locale="${locale}"]`).click();await new Promise(r=>setTimeout(r,80));
      container.innerHTML=window.eval('dashKarten({details:{attr_laenge:[33,100],attr_laenge_geschaetzt:true}})');
      await new Promise(r=>setTimeout(r,90));
      const card=container.querySelectorAll('.d-karte')[2].textContent;
      assert.match(card,expected);assert.match(card,/500/);assert.match(card,/33/);assert.match(card,/100/);
      assert.doesNotMatch(card,/Zeichen/);
    }
  }finally{await window.happyDOM.abort();}
});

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

test('database notices and actual start dialogs follow backend and locale without starting jobs',async()=>{
  const window=await setup();
  try {
    const inline=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)]
      .map(m=>m[1]).find(s=>s.includes('async function pruefe()'));
    const nodes=parse(inline,{ecmaVersion:'latest'}).body;
    const handlers=['#btnAnalyse','#btnAttribut'].map(id=>{
      const node=nodes.find(n=>n.type==='ExpressionStatement' && n.expression.type==='AssignmentExpression' &&
        n.expression.left.property?.name==='onclick' && n.expression.left.object.arguments?.[0]?.value===id);
      assert.ok(node,id);return inline.slice(node.start,node.end);
    });
    window.messages=[];
    window.eval('const $=s=>document.querySelector(s); const S={status:{}}; const standDaten=()=>null; '+
      'async function frage(title,message){window.messages.push(message);return false;} '+
      'function starteJob(){throw Error("No analysis may start in this UI test");} '+handlers.join('\n'));
    const root=window.document;
    const languages={de:[/Datei/,/fünf Sekunden/,/gelten hier nicht/],en:[/file/,/five seconds/,/do not apply/],fr:[/fichier/,/cinq secondes/,/ne s’appliquent pas/]};
    for (const [locale,[file,limit,notApplicable]] of Object.entries(languages)) {
      root.querySelector(`[data-locale="${locale}"]`).click();await new Promise(r=>setTimeout(r,90));
      window.UGSo.setDatabaseType('sqlite');
      assert.match(root.querySelector('#databaseNotice').textContent,/^SQLite\s*:/u);
      assert.match(root.querySelector('#databaseNotice').textContent,file);
      await root.querySelector('#btnAnalyse').onclick();await new Promise(r=>setTimeout(r,60));
      // The helper supplies source strings to the existing translated dialog renderer.
      assert.match(window.UGSo.t(window.messages.at(-1)),notApplicable);
      assert.doesNotMatch(window.UGSo.t(window.messages.at(-1)),limit);
      await root.querySelector('#btnAttribut').onclick();
      assert.match(window.UGSo.t(window.messages.at(-1)),notApplicable);
      assert.doesNotMatch(window.messages.at(-1),/500/);
      window.UGSo.setDatabaseType('mariadb');
      assert.match(root.querySelector('#databaseNotice').textContent,/^MariaDB\s*:/u);
      await root.querySelector('#btnAnalyse').onclick();
      assert.match(window.UGSo.t(window.messages.at(-1)),limit);
      await root.querySelector('#btnAttribut').onclick();assert.match(window.messages.at(-1),/500/);
      window.UGSo.setDatabaseType(undefined);
      assert.doesNotMatch(root.querySelector('#databaseNotice').textContent,/MariaDB|SQLite/);
      await root.querySelector('#btnAnalyse').onclick();assert.doesNotMatch(window.messages.at(-1),/MariaDB|SQLite|fünf Sekunden/);
    }
    window.UGSo.setDatabaseType('sqlite');
    root.querySelector('[data-locale="de"]').click();await new Promise(r=>setTimeout(r,90));
    assert.match(root.querySelector('#databaseNotice').textContent,/SQLite: Die Recorder-Datei/);
  }finally{await window.happyDOM.abort();}
});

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

test('composed English dialogs never retranslate inserted Attributes fragments',async()=>{
  const window=await setup();
  try {
    window.document.querySelector('[data-locale="en"]').click();await new Promise(r=>setTimeout(r,90));
    for (const backend of ['sqlite','mariadb']) {
      window.UGSo.setDatabaseType(backend);
      const source='Liest Kennzahlen ein. '+window.UGSo.analysisStartText()+' Bisheriger Stand: sensor.ugso_test · 33.25 W';
      const div=window.document.createElement('div');div.textContent=source;window.document.body.append(div);
      await new Promise(r=>setTimeout(r,90));
      assert.match(div.textContent,/Attributes require separate permission\./);
      assert.doesNotMatch(div.textContent,/Attributess/);
      assert.match(div.textContent,/sensor\.ugso_test · 33\.25 W/);
      window.document.querySelector('[data-locale="de"]').click();await new Promise(r=>setTimeout(r,70));
      assert.equal(div.textContent,source);
      window.document.querySelector('[data-locale="en"]').click();await new Promise(r=>setTimeout(r,90));
      assert.match(div.textContent,/Attributes require separate permission\./);
      assert.doesNotMatch(div.textContent,/Attributess/);
      div.remove();
    }
  }finally{await window.happyDOM.abort();}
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
