function pace(resetLimit){
 const s=state(),p=profile(s.profile),meters=+$('distance').value,isBudget=$('rule').value==='budget';
 const rows=D.frontier.filter(r=>r.profile===s.profile&&r.world===s.world);
 paceRows=rows;
 const minR=rows.reduce((a,b)=>b.cost<a.cost?b:a);
 const slider=$('limit'),scale=meters/1000;
 if(resetLimit){
  slider.min=isBudget?Math.floor(minR.cost*scale*.9*10)/10:.8;
  slider.max=isBudget?Math.ceil(Math.max(...rows.map(r=>r.cost))*scale*10)/10:1.85;
  slider.step=isBudget ? 0.1 : 0.01;
  slider.value=isBudget?Math.ceil(rows.find(r=>r.speed===1.5).cost*scale*10)/10:1.5;
 }
 const limit=+slider.value;
 $('rulelabel').textContent=isBudget?'Energy budget':'Minimum speed';
 $('limitlabel').textContent=isBudget?fix(limit,1)+' kJ':fix(limit)+' m/s';
 const feasible=rows.filter(r=>isBudget?r.cost*scale<=limit:r.speed>=limit);
 const selected=isBudget?feasible.at(-1):feasible.reduce((a,b)=>!a||b.cost<=a.cost?b:a,null);
 $('picklabel').textContent=(isBudget?'Fastest feasible choice':'Lowest feasible energy')+' · '+meters+' m';
 $('frontier').innerHTML=chart(rows.map(r=>r.speed),[
  {name:'All speeds',y:rows.map(r=>r.cost),color:grey,dash:true},
  {name:'Pareto frontier',y:rows.map(r=>r.pareto?r.cost:null),color:blue}],
  {yl:'Minimum energy cost (J/m)',xl:'Speed (m/s)',unit:'m/s',ticks:6,precision:2,dot:selected?[selected.speed,selected.cost]:null});
 if(selected){
  const q=selected;
  $('pick').innerHTML=`<strong class="big">${fix(q.speed)} m/s</strong>`+pairs([
   ['Steady time',fix(meters/q.speed,1)+' s'],['Energy for '+meters+' m',fix(q.cost*scale)+' kJ'],['Cost per metre',fix(q.cost,1)+' J/m'],
   ['Cadence',fix(q.rate)+' cycles/min'],['Distance per cycle',fix(q.length)+' m']])+
   `<div class="note">The lowest cost on this grid occurs at ${fix(minR.speed)} m/s. ${isBudget?'Faster speeds beyond the selected point exceed the budget or lie outside the grid.':q.speed>limit?'Swimming a little faster than the requested minimum saves energy in this model.':'The speed constraint is active at this point.'}</div>`;
 }else $('pick').innerHTML=`<strong class="big">No feasible speed</strong><div class="note">The lowest energy on the grid is ${fix(minR.cost*scale,3)} kJ. Raise the budget to at least ${fix(Math.ceil(minR.cost*scale*10)/10,1)} kJ to include that speed.</div>`;
 const ve=Math.cbrt(p.P0*p.eta/(2*p.K));
 $('baseline').innerHTML=`<p>In the separate constant-efficiency calculation, the minimum is at ${fix(ve,3)} m/s for profile ${s.profile}. Slowing down raises the baseline energy spent per metre. Going faster raises the drag term.</p>`+
 table(['Speed ratio u','Cost ratio','Change'],[.5,.75,1,1.25,1.5].map(u=>{const ratio=(2/u+u*u)/3;return [fix(u),fix(ratio,4),pct((ratio-1)*100,1)]}))+
 '<p class="hint">Paper, Table 2 · C(v) / C(vₑ) = (2/u + u²) / 3. This benchmark ignores the cadence penalties and feasibility bounds.</p>';
}
function download(kind){
 const s=state();
 const records=kind==='pace'?paceRows:kind==='study'?D.summary.filter(r=>matches(r,s)):
 row.rates.map((R,i)=>({profile:row.profile,world:row.world,noise:row.noise,speed:row.speed,replicate:1,rate:R,length:60*row.speed/R,truth:row.truth[i],theory:row.theory[i],poly:row.poly[i],forest:row.forest[i]}));
 const head=Object.keys(records[0]);
 const csv=[head.join(','),...records.map(r=>head.map(k=>r[k]).join(','))].join('\r\n');
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
 link.download='SwimSmart-'+s.profile+'-'+s.world+'-'+kind+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),500);
}
const titles={lab:['Stroke efficiency lab','At the same speed, how much does cadence matter?'],noise:['Decisions under noise','Compare excess energy cost across 30 runs per setting.'],pace:['Speed and energy','Find a feasible pace under a time or energy constraint.']};
function refresh(){
 if(tab==='lab')stroke();else if(tab==='noise')noiseStudy();else if(tab==='pace')pace(true);
}
function openTab(id){
 if(row)resetCycles();
 tab=id;hide();
 document.querySelectorAll('main>section').forEach(el=>el.hidden=el.id!==id);
 document.querySelectorAll('[data-tab]').forEach(b=>b.setAttribute('aria-current',b.dataset.tab===id));
 $('inputs').hidden=id==='report';
 if(titles[id]){ $('headline').textContent=titles[id][0];$('subhead').textContent=titles[id][1] }
 document.querySelectorAll('.fit').forEach(l=>l.hidden=id==='pace');
 document.querySelectorAll('.race').forEach(l=>l.hidden=id!=='pace');
 refresh();window.scrollTo(0,0);
}
function init(){
 $('profile').value='B';$('world').value='shift';$('level').value='3';$('method').value='poly';$('speed').value='1.5';
 $('distance').value='100';$('rule').value='target';openTab('lab');
}
$('speed').innerHTML=speeds.map(v=>`<option value="${v}">${fix(v,1)} m/s</option>`).join('');
document.querySelectorAll('select').forEach(s=>s.onchange=refresh);
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>openTab(b.dataset.tab));
document.querySelectorAll('[data-export]').forEach(b=>b.onclick=()=>download(b.dataset.export));
$('reset').onclick=init;$('limit').oninput=()=>pace(false);
$('rate').oninput=()=>selectRate(+$('rate').value);
$('rate').onkeydown=e=>{if(['ArrowLeft','ArrowDown','ArrowRight','ArrowUp'].includes(e.key)){e.preventDefault();selectRate(focusRate+(['ArrowRight','ArrowUp'].includes(e.key) ? 0.1 : -0.1))}};
$('useBest').onclick=()=>selectRate(row.best);$('useModel').onclick=()=>selectRate(pick(row,state().method));
$('curve').onclick=e=>{if(e.target.hasAttribute('data-point')){hide();selectRate(row.rates[+e.target.dataset.point])}};
function report(){
 const r=D.demos.find(d=>d.profile==='B'&&d.world==='shift'&&d.noise===3&&d.speed===1.5);
 $('fig1').innerHTML=energyChart(r,'theory',r.base,218);
 $('fig2').innerHTML=table(['Assumption','Noise','Paper formula','Cubic regression','Random forest'],['paper','shift'].flatMap(w=>[0,3,8].map(n=>[w==='paper'?'Matched':'Shifted',n+'%',...keys.map(k=>pct(pooled(w,n,k,'loss'),3))])));
 $('fig3').innerHTML=table(['Model','MAE (J/m)','Rate error','Within 1%'],keys.map(k=>[names[k],fix(pooled('shift',3,k,'mae')),fix(pooled('shift',3,k,'rate_error')),pct(pooled('shift',3,k,'hit'),1)]));
 const f=D.frontier.filter(t=>t.world==='shift'&&t.profile==='B');
 $('fig4').innerHTML=chart(f.map(t=>t.speed),[{name:'All speeds',color:grey,y:f.map(t=>t.cost),dash:true},{name:'Pareto frontier',color:blue,y:f.map(t=>t.pareto?t.cost:null)}],{h:207,ticks:6,precision:2,yl:'Minimum cost (J/m)',xl:'Speed (m/s)',unit:'m/s',dot:[1.5,r.minimum]});
}
init();report();

