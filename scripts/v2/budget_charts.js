const el=id=>document.getElementById(id), val=id=>el(id).value;
const fmt=n=>n==null?'—':n.toLocaleString('en-US',{maximumFractionDigits:1});
const safe=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const uniq=a=>[...new Set(a)].sort();
function options(id,values,preferred){
 const s=el(id),old=s.value;s.replaceChildren(...values.map(x=>new Option(x,x)));
 s.value=values.includes(old)?old:values.includes(preferred)?preferred:values[0]||'';
}
function table(id,heads,rows){
 el(id).innerHTML='<table><thead><tr>'+heads.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
const total=(a,i)=>a.every(r=>r[i]!=null)?a.reduce((s,r)=>s+r[i],0):null;
const budget=r=>r[11]==='above 16K'||r[11]==='over 4K';
let selected=[];
function details(){
 const q=val('find').toLowerCase(),scope=val('scope');
 const a=selected.filter(r=>(r[2]+' '+r[4]).toLowerCase().includes(q)&&(scope==='all'||(scope==='loops'?r[12]:(scope==='missing'?r[6]==null:budget(r)&&(scope!=='accepted'||r[6]===1)))));
 table('records',['Model','Problem','Trial','Outcome','Tokens','Seconds','Peak request','Repetition'],a.map(r=>[safe(r[2]),safe(r[4]),r[5]+1,r[6]==null?'Incomplete':r[6]?(budget(r)?'<span class=warn>Accepted · over budget</span>':'<span class=pill>Correct</span>'):'Incorrect',fmt(r[8]),fmt(r[7]),safe(r[11]),r[12]?(r[6]===1?'<span class=pill>Accepted before loop</span>':'Loop detected'):'—']));
}
function median(a){a.sort((x,y)=>x-y);return (a[Math.floor(a.length/2)]+a[Math.floor((a.length-1)/2)])/2}
function draw(){
 let a=trials.filter(r=>r[0]===val('profile'));
 options('machine',uniq(a.map(r=>r[1])),'strix-halo');a=a.filter(r=>r[1]===val('machine'));
 options('suite',['All suites',...uniq(a.map(r=>r[3]))],'All suites');
 selected=a.filter(r=>val('suite')==='All suites'||val('suite')===r[3]);
 const models=uniq(selected.map(r=>r[2])).map((name,i)=>{
  const rows=selected.filter(r=>r[2]===name),n=rows.length,graded=rows.filter(r=>r[6]!=null),ok=rows.filter(r=>r[6]===1),known=ok.filter(r=>r[8]!=null),solved=uniq(ok.map(r=>r[3]+'/'+r[4])).length;
  const s=total(rows,7),t=total(rows,8),split=rows.filter(r=>r[9]!=null&&r[10]!=null);
  return {name:safe(name),i:i+1,n,loops:rows.filter(r=>r[12]).length,before:ok.filter(r=>r[12]).length,graded:graded.length,ok:ok.length,accuracy:graded.length?100*ok.length/graded.length:null,solved,seconds:s==null?null:s/n,tokens:t==null?null:t/n,cost:solved&&s!=null?s/solved:null,over:known.filter(budget).length,known:known.length,split:split.length,reason:total(split,9),answer:total(split,10)};
 });
 const k=val('metric'),valid=models.filter(m=>m.accuracy!=null&&m[k]!=null);
 const max=Math.max(1,...valid.map(m=>m[k]))*1.08,X=x=>72+820*x/max,Y=y=>350-3*y;
 let svg='<svg viewBox="0 0 940 424" role="img" aria-label="Accuracy against cost, lower cost to the left">';
 const label=(x,y,s)=>'<text x="'+x+'" y="'+y+'" text-anchor="middle" font-size="13">'+s+'</text>';
 for(let i=0;i<=4;i++){svg+=label(36,Y(25*i)+5,25*i+'%')+'<path stroke="#34465b" d="M72 '+Y(25*i)+'H892"/>'+label(X(max*i/4),373,fmt(max*i/4));}
 svg+=label(480,407,el('metric').selectedOptions[0].text)+'<text x="12" y="23">Accuracy</text>';
 if(valid.length>1){
  const x=X(median(valid.map(m=>m[k]))),y=Y(median(valid.map(m=>m.accuracy)));
  svg+='<rect x="72" y="50" width="'+(x-72)+'" height="'+(y-50)+'" fill="#13ba92" fill-opacity=".12"/><rect x="'+x+'" y="'+y+'" width="'+(892-x)+'" height="'+(350-y)+'" fill="#f08755" fill-opacity=".09"/>';
  svg+='<path stroke="#8aacc4" stroke-dasharray="6 6" d="M'+x+' 50V350 M72 '+y+'H892"/>';
 }
 const used=[];
 for(const m of valid){
  const x=X(m[k]),y=Y(m.accuracy);let ty=y-11;
  while(used.some(p=>Math.abs(p[0]-x)<22&&Math.abs(p[1]-ty)<14))ty+=15;
  used.push([x,ty]);
  svg+='<g><title>'+m.name+' · '+fmt(m.accuracy)+'% · '+fmt(m[k])+'</title><circle cx="'+x+'" cy="'+y+'" r="5" fill="#5de0c3"/>'+label(x,ty,m.i)+'</g>';
 }
 el('points').innerHTML=valid.length?svg+'</svg>':'No comparable measurements for this selection.';
 el('caption').textContent='Accuracy = full passes ÷ completed trials. Numbers link points to the table. '+(models.length-valid.length)+' models lack a value for this chart.';
 table('summary',['Model','Pass / graded','Accuracy','Incomplete','Solved','Tokens / trial','Seconds / trial','Seconds / solved','Accepted before loop / loops'],models.map(m=>[m.i+' · '+m.name,m.ok+' / '+m.graded,m.accuracy==null?'—':fmt(m.accuracy)+'%',m.n-m.graded,m.solved,fmt(m.tokens),fmt(m.seconds),fmt(m.cost),m.loops?m.before+' / '+m.loops:'—']));
 table('over',['Model','Over / measured passes','Share','Above 4,096'],models.map(m=>[m.name,m.over+' / '+m.known,m.known?fmt(100*m.over/m.known)+'%':'—','<div class=stack><i class=incorrect style="width:'+(m.known?100*m.over/m.known:0)+'%"></i></div>']));
 const split=models.filter(m=>m.split);
 if(split.length)table('split',['Model','Trials','Reasoning','Answer','Teal = reasoning'],split.map(m=>[m.name,m.split,fmt(m.reason),fmt(m.answer),'<div class=stack><i class=recovered style="width:'+100*m.reason/Math.max(1,m.reason+m.answer)+'%"></i></div>']));
 else el('split').textContent='These runs have no separate reasoning-token measurements.';
 details();
}
const profiles=uniq(trials.map(r=>r[0]));
options('profile',profiles,profiles.includes('V2.2')?'V2.2':'V1 coding');
for(const id of ['profile','machine','suite','metric'])el(id).onchange=draw;
el('find').oninput=details;el('scope').onchange=details;draw();
