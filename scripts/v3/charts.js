const el = id => document.getElementById(id);
const safe = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const sum = (a,i) => a.reduce((n,r)=>n+r[i],0);
const pct = n => n==null?'—':(100*n).toFixed(1)+'%';
const models = r => r[2]+' · '+r[1];
const suite = r => r[3].split('-')[0];
function select(id,a,key,preferred) {
  const s=el(id), old=s.value, values=[...new Set(a.map(key))].sort();
  if(id!=='cohort') values.unshift('All');
  s.replaceChildren(...values.map(x=>new Option(x,x)));
  s.value = values.includes(old)?old:values.includes(preferred)?preferred:values[0];
  return a.filter(r=>s.value==='All'||key(r)===s.value);
}
function table(id,heads,lines) {
 el(id).innerHTML='<table><thead><tr>'+heads.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+
 lines.map(line=>'<tr>'+line.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
function groupBy(a,key) {
 const groups=new Map();
 for(const r of a){const k=key(r);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(r)}
 return Array.from(groups);
}
const lost=a=>a.filter(r=>r[4]&&!r[5]).length;
const bar=n=>'<div class=bar><i style="width:'+100*n+'%"></i></div>';
function refresh(){
 let a=select('cohort',rows,r=>r[0],'V2 direct');
 a=select('machine',a,r=>r[1],'All');
 a=select('suite',a,suite,'All');
 a=select('model',a,r=>r[2],'All');
 if(!a.length){el('totals').textContent='No matched trials yet.';return;}
 const prior=sum(a,4),ready=sum(a,5);
 el('totals').innerHTML=[['Matched answers',a.length,''],['Original passes',prior,'prior'],['V3 full passes',ready,'ready'],['Lost passes',lost(a),'lost']].map(([label,n,c])=>'<div class=box>'+label+'<b class="big '+c+'">'+n+'</b></div>').join('');
 const groups=groupBy(a,models).sort((x,y)=>x[0].localeCompare(y[0]));
 table('pairs',['Model · source','N','Pass rate','Original','V3','Lost','Gained','Mean / 100'],groups.map(([m,b])=>{
  const x=sum(b,4)/b.length,y=sum(b,5)/b.length;
  return [safe(m),b.length,bar(x)+bar(y),pct(x),pct(y),lost(b),b.filter(r=>r[5]&&!r[4]).length,(sum(b,6)/b.length).toFixed(1)];
 }));
 table('dimensions',['Model · source','Prior passes','Function','Boundary','Malformed','Integrity','Resources'],groups.map(([m,b])=>{
  const ok=b.filter(r=>r[4]);
  return [safe(m),ok.length,...[7,8,9,10,11].map(i=>{
   const q=ok.filter(r=>r[i]!=null);if(!q.length)return '—';
   const x=sum(q,i)/q.length;
   return '<span style="color:'+(x===1?'#5de0c3':'#ffbc88')+'">'+pct(x)+'</span> <small>'+sum(q,i)+'/'+q.length+'</small>';
  })];
 }));
 table('tasks',['Problem','N','Original','V3','Lost','Mean / 100'],groupBy(a,r=>r[3]).sort((x,y)=>lost(y[1])-lost(x[1])||x[0].localeCompare(y[0])).map(([k,b])=>['<a href="#'+encodeURIComponent(k)+'">'+safe(k)+'</a>',b.length,sum(b,4),sum(b,5),lost(b),(sum(b,6)/b.length).toFixed(1)]));
}
for(const id of ['cohort','machine','suite','model'])el(id).onchange=refresh;
el('find').oninput=()=>{for(const d of document.querySelectorAll('#definitions details')) d.hidden=!d.id.includes(el('find').value.toLowerCase())};
function openCase(){const d=el(location.hash.slice(1));if(d?.tagName==='DETAILS'){d.hidden=false;d.open=true}}
window.addEventListener('hashchange',openCase);
refresh();openCase();
