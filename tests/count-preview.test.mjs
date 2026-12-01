import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {Window} from 'happy-dom';

const base='ugso_mariadb_hygiene/app/static/';
const html=fs.readFileSync(base+'index.html','utf8').replace(/<script[\s\S]*?<\/script>/g,'');
const script=fs.readFileSync(base+'count-preview.js','utf8');
const settle=()=>new Promise(resolve=>setTimeout(resolve,30));
function fixture(reply) {
  const window=new Window({url:'http://127.0.0.1:4189/',settings:{enableJavaScriptEvaluation:true}});
  const calls=[];
  window.fetch=async(path,options)=>{
    calls.push({path,options});
    if(path==='api/entitaet_liste') return {ok:true,json:async()=>({e:[['sensor.demo'],['sensor.demo'],['sensor.other']]})};
    return reply(options);
  };
  window.document.write(html);window.eval(script);
  window.document.dispatchEvent(new window.Event('DOMContentLoaded'));
  const d=window.document;
  d.querySelector('#countStatistic').value='sensor.demo';
  d.querySelector('#countCutoff').value='2026-01-01T12:00:00';
  return {window,d,calls,submit:()=>d.querySelector('#countPreviewForm').dispatchEvent(new window.Event('submit',{cancelable:true}))};
}
const success=options=>{
  const input=JSON.parse(options.body);
  return {ok:true,json:async()=>({...input,nur_zaehlen:true,tabelle:'statistics_short_term',ergebnis:{vorher:1234,rest:1234,geloescht:0}})};
};

test('count preview sends only a literal ID and cutoff; clears stale results and formats locales',async()=>{
  const f=fixture(success);
  try{
    f.submit();await settle();
    assert.equal(f.calls.length,1);
    assert.equal(f.calls[0].path,'api/loeschen/zaehlvorschau');
    assert.deepEqual(Object.keys(JSON.parse(f.calls[0].options.body)).sort(),['name','vor_ts']);
    assert.equal(f.d.querySelector('#countPreviewResult').hidden,false);
    assert.equal(f.d.querySelector('#countResultDeleted').textContent,'0');
    f.d.documentElement.lang='en';await settle();
    assert.equal(f.d.querySelector('#countResultRows').textContent,'1,234');
    f.d.querySelector('#countStatistic').dispatchEvent(new f.window.Event('input'));
    assert.equal(f.d.querySelector('#countPreviewResult').hidden,true);
  }finally{await f.window.happyDOM.abort();}
});

test('invalid input never calls Recorder and disabled integration is not retried',async()=>{
  const f=fixture(()=>({ok:false,json:async()=>({fehler:'Integration deaktiviert'})}));
  try{
    f.d.querySelector('#countStatistic').value='sensor.*';f.submit();await settle();assert.equal(f.calls.length,0);
    f.d.querySelector('#countStatistic').value='sensor.demo';f.submit();await settle();
    assert.equal(f.calls.length,1);
    assert.equal(f.d.querySelector('#countPreviewStatus').textContent,'Integration deaktiviert');
    assert.equal(f.d.querySelector('#countPreviewResult').hidden,true);
    assert.equal(f.d.querySelector('#countPreviewSubmit').disabled,false);
  }finally{await f.window.happyDOM.abort();}
});

test('duplicate submissions are blocked and untrusted count replies are rejected',async()=>{
  let release;
  const f=fixture(()=>new Promise(resolve=>{release=resolve;}));
  try{
    f.submit();f.submit();assert.equal(f.calls.length,1);
    assert.equal(f.d.querySelector('#countStatistic').disabled,true);
    release({ok:true,json:async()=>({nur_zaehlen:false,ergebnis:{geloescht:1}})});await settle();
    assert.equal(f.d.querySelector('#countPreviewResult').hidden,true);
    assert.match(f.d.querySelector('#countPreviewStatus').textContent,/Keine automatische Wiederholung/);
    assert.equal(f.d.querySelector('#countStatistic').disabled,false);
  }finally{await f.window.happyDOM.abort();}
});

test('opening count preview loads deduplicated suggestions once',async()=>{
  const f=fixture(success);
  try{
    const panel=f.d.querySelector('#countPreview');panel.open=true;
    panel.dispatchEvent(new f.window.Event('toggle'));await settle();
    assert.equal(f.d.querySelectorAll('#countStatistics option').length,2);
    panel.dispatchEvent(new f.window.Event('toggle'));await settle();
    assert.equal(f.calls.length,1);
  }finally{await f.window.happyDOM.abort();}
});
