// Optional end-to-end DOM test against scripts/preview.py on loopback only.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {Window} from 'happy-dom';

test('complete inherited UI loads synthetic analysis, charts, tables and all three languages', {skip:!process.env.UGSO_PREVIEW_TEST}, async()=>{
  const origin='http://127.0.0.1:4189/';
  const html=await (await fetch(origin)).text();
  const window=new Window({url:origin,settings:{enableJavaScriptEvaluation:true}});
  const errors=[];
  window.alert=()=>{};window.confirm=()=>false;window.prompt=()=>null;
  window.addEventListener('error',e=>errors.push(String(e.error || e.message)));
  window.document.elementFromPoint=()=>null; // Layout hit testing is not implemented by Happy DOM.
  if (!('rows' in window.HTMLTableSectionElement.prototype)) Object.defineProperty(window.HTMLTableSectionElement.prototype,'rows',{get(){return this.querySelectorAll('tr');}});
  if (!('cells' in window.HTMLTableRowElement.prototype)) Object.defineProperty(window.HTMLTableRowElement.prototype,'cells',{get(){return this.querySelectorAll('td,th');}});
  window.fetch=(path,options)=>{
    const url=new URL(path,origin);
    assert.equal(url.origin,new URL(origin).origin,'preview must never contact HA or other hosts');
    return fetch(url,options);
  };
  try {
    window.document.write(html.replace(/<script[\s\S]*?<\/script>/g,''));
    window.eval(fs.readFileSync('ugso_mariadb_hygiene/app/static/ugso.js','utf8'));
    for (const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) window.eval(m[1]);
    window.document.dispatchEvent(new window.Event('DOMContentLoaded'));
    await new Promise(r=>setTimeout(r,1200));
    assert.ok(window.document.querySelector('#dashKopf').textContent.includes('Entitäten'));
    assert.ok(window.document.querySelector('#dpTab').textContent.includes('states'));
    assert.match(window.document.querySelector('#databaseNotice').textContent,/^SQLite:/);
    window.document.querySelector('#btnAnalyse').click();await new Promise(r=>setTimeout(r,100));
    const dialog=window.document.querySelector('dialog#frage');
    assert.ok(dialog?.open,'analysis confirmation visible');
    assert.match(dialog.textContent,/MariaDB-Abfragezeitlimits und -Pausen gelten hier nicht/);
    assert.doesNotMatch(dialog.textContent,/fünf Sekunden je SQL-Abfrage/);
    const cancel=[...dialog.querySelectorAll('button')].find(b=>b.textContent==='Abbrechen');
    assert.ok(cancel);cancel.click();
    for (const tab of ['ana','ent','events','opt','regeln','probe','hilfe','dash']) {
      window.document.querySelector(`[data-tab="${tab}"]`).click();
      await new Promise(r=>setTimeout(r,150));
      assert.equal(window.document.querySelector(`#tab-${tab}`).hidden,false,tab);
    }
    window.document.querySelector('[data-locale="en"]').click();await new Promise(r=>setTimeout(r,250));
    assert.equal(window.document.querySelector('[data-tab="ent"]').textContent,'Entities');
    window.document.querySelector('#btnAnalyse').click();await new Promise(r=>setTimeout(r,120));
    assert.match(window.document.querySelector('#frageText').textContent,/Attributes require separate permission\./);
    assert.doesNotMatch(window.document.querySelector('#frageText').textContent,/Attributess/);
    window.document.querySelector('#frageNein').click();
    window.document.querySelector('[data-locale="fr"]').click();await new Promise(r=>setTimeout(r,250));
    assert.equal(window.document.querySelector('[data-tab="ent"]').textContent,'Entités');
    assert.deepEqual(errors,[]);
  } finally {await window.happyDOM.abort();}
});
