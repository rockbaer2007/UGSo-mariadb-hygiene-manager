import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {parse} from 'acorn';
import {Window} from 'happy-dom';

const html=fs.readFileSync('ugso_mariadb_hygiene/app/static/index.html','utf8');
const code=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(m=>m[1]).find(s=>s.includes('async function pruefe()'));
const ast=parse(code,{ecmaVersion:'latest'});
function declaration(name){
  const node=ast.body.find(n=>n.type==='FunctionDeclaration' && n.id.name===name ||
    n.type==='VariableDeclaration' && n.declarations.some(d=>d.id.name===name));
  assert.ok(node,name);
  return code.slice(node.start,node.end);
}
function view(extra=''){
  const window=new Window({settings:{enableJavaScriptEvaluation:true}});
  window.document.write(html.replace(/<script[\s\S]*?<\/script>/g,''));
  window.fixtureState={...active};
  window.requests=[];
  window.eval('const $=s=>document.querySelector(s); let standTip="", abbruchStart=null;'+
    ['JOBNAME','dauerText','esc','zahl','zeigeLauf'].map(declaration).join('\n')+'; window.render=zeigeLauf;'+extra);
  return window;
}
const active={job:{art:'attribute',start:99999999999,dauer_s:12.5},analyse:{analyse_zeit:1},optionen:{attribut_analyse_freigegeben:true}};

test('elapsed time uses server duration despite a different browser clock',async()=>{
  const w=view();
  try{
    w.Date.now=()=>1;
    w.render(active);
    assert.match(w.document.querySelector('#lauf').textContent,/seit 13 s/);
    w.Date.now=()=>999999999999999;
    w.render(active);
    assert.match(w.document.querySelector('#lauf').textContent,/seit 13 s/);
    w.render({...active,job:{...active.job,dauer_s:-10}});
    assert.match(w.document.querySelector('#lauf').textContent,/seit 0 s/);
  }finally{await w.happyDOM.abort();}
});

test('a cancelled scan is neutral and can be resumed without reload',async()=>{
  const w=view();
  try{
    w.render(active);
    assert.equal(w.document.querySelector('#btnAttribut').disabled,true);
    w.render({...active,job:null,letzter_job:{abgebrochen:true},fehler:'Analyse abgebrochen'});
    assert.match(w.document.querySelector('#lauf').textContent,/Analyse angehalten/);
    assert.equal(w.document.querySelector('#lauf').classList.contains('fehlerbox'),false);
    assert.equal(w.document.querySelector('#btnAttribut').disabled,false);
    assert.equal(w.document.querySelector('#btnAnalyseStop').hidden,true);
  }finally{await w.happyDOM.abort();}
});

test('cancel requests refresh status without a blocking alert',async()=>{
  const handler=ast.body.find(n=>n.type==='ExpressionStatement' &&
    n.expression.type==='AssignmentExpression' && n.expression.left.property?.name==='onclick' &&
    n.expression.left.object.arguments?.[0]?.value==='#btnAnalyseStop');
  const w=view('const S={status:window.fixtureState}; async function api(p,o){window.requests.push([p,o.method]);} '+
    'function meldung(t,m){throw Error(m);} async function pruefe(){zeigeLauf({...S.status,job:null,letzter_job:{abgebrochen:true}});} '+
    code.slice(handler.start,handler.end));
  try{
    w.alert=()=>{throw Error('Blocking alert must not be used');};
    await w.document.querySelector('#btnAnalyseStop').onclick();
    assert.deepEqual(JSON.parse(JSON.stringify(w.requests)),[['analyse/abbrechen','POST']]);
    assert.equal(w.document.querySelector('#btnAnalyseStop').hidden,true);
    assert.match(w.document.querySelector('#lauf').textContent,/Analyse angehalten/);
  }finally{await w.happyDOM.abort();}
});

test('automatic rest keeps the same job active and cancellation available',async()=>{
  const w=view();
  try{
    w.render({...active,job:{art:'analyse',start:1,dauer_s:182,pause_s:30}});
    assert.match(w.document.querySelector('#lauf').textContent,/Entlastungspause.*automatisch fortgesetzt/);
    assert.equal(w.document.querySelector('#btnAnalyse').disabled,true);
    assert.equal(w.document.querySelector('#btnAnalyseStop').hidden,false);
    w.render({...active,job:{art:'analyse',start:1,dauer_s:215}});
    assert.doesNotMatch(w.document.querySelector('#lauf').textContent,/Entlastungspause/);
    w.render({...active,job:null,letzter_job:{ok:true},fehler:null});
    assert.equal(w.document.querySelector('#lauf').hidden,true);
  }finally{await w.happyDOM.abort();}
});

test('attribute cancellation distinguishes the successfully completed main analysis',async()=>{
  const w=view();
  try{
    w.render({...active,job:null,letzter_job:{abgebrochen:true,analyse_fertig:true},fehler:'attribute budget'});
    assert.match(w.document.querySelector('#lauf').textContent,/Hauptanalyse abgeschlossen; Attributanalyse angehalten/);
    assert.equal(w.document.querySelector('#lauf').classList.contains('fehlerbox'),false);
  }finally{await w.happyDOM.abort();}
});

test('polling serializes requests and rearms its timer after an error',async()=>{
  const w=new Window({settings:{enableJavaScriptEvaluation:true}});
  try{
    w.requests=0;w.timers=[];
    w.setTimeout=(fn,delay)=>{w.timers.push(delay);return w.timers.length;};
    w.clearTimeout=()=>{};
    w.statusPromise=new Promise(resolve=>{w.resolveStatus=resolve;});
    w.eval('let verbindungWeg=false; const $=()=>({}); async function ladeAlles(){} '+
      'function ladeStatus(){window.requests++;return window.statusPromise;} '+
      declaration('jobWar')+declaration('pruefe')+';window.poll=pruefe;window.lost=()=>verbindungWeg=true;');
    const a=w.poll(),b=w.poll();
    assert.equal(w.requests,1);
    w.resolveStatus({job:null,analyse:{analyse_zeit:1}});
    await Promise.all([a,b]);
    assert.deepEqual([...w.timers],[15000]);
    w.lost();w.statusPromise=Promise.reject(Error('temporary network failure'));
    await assert.rejects(w.poll(),/temporary network failure/);
    assert.deepEqual([...w.timers],[15000,5000]);
  }finally{await w.happyDOM.abort();}
});
