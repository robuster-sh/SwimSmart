'use strict';
const $=id=>document.getElementById(id);
const D=JSON.parse($('snapshot').textContent);
const names={theory:'Paper formula',poly:'Cubic regression',forest:'Random forest'};
const keys=Object.keys(names), blue='#1263ba',coral='#c25023',teal='#008678',grey='#829aaf';
const colors={theory:teal,poly:blue,forest:coral},fix=(v,n=2)=>Number(v).toFixed(n);
const speeds=Array.from({length:9},(_,i)=>(i+10)/10);
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
const profile=id=>D.profiles[id],pct=(n,d=2)=>fix(n,d)+'%';
let row,tab='lab',paceRows,focusRate;
function state(){return {profile:$('profile').value,world:$('world').value,noise:+$('level').value,speed:+$('speed').value,method:$('method').value}}
function matches(r,s){return r.profile===s.profile&&r.world===s.world&&r.noise===s.noise}
function pick(r,k){return k==='theory'?r.base:r[k+'_rate']}
function table(headers,rows,i=-1){return '<table><thead><tr>'+headers.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map((r,j)=>`<tr class="${i===j?'marked':''}">`+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
function pairs(a){return a.map(([k,v])=>`<div class="detail"><span>${k}</span><b>${v}</b></div>`).join('')}
function legend(a){return '<div class="legend">'+a.map(([k,c])=>`<span class="leg"><i style="background:${c}"></i>${k}</span>`).join('')+'</div>'}
function bars(rows){
 const max=Math.max(...rows.map(x=>x[1]),1e-9);
 return rows.map(([k,v])=>`<div class="barrow"><span>${k}</span><span class="bar"><i style="width:${v/max*100}%;background:${blue}"></i></span><span class="num">${pct(v,4)}</span></div>`).join('');
}
// This mirrors physics.cost so a slider can evaluate rates between grid points.
function cost(d,r){
 const p=profile(d.profile),v=d.speed;
 const x=Math.log(r/p.R0),y=Math.log(60*v/(r*p.L0));
 const offset=d.world==='paper'?0:.13*Math.tanh((v-1.24)/.21);
 return p.P0/v+p.K*v*v/p.eta*Math.exp(p.a*(x-offset)**2+p.b*y*y);
}
function excess(d,r){return Math.max(0,100*(cost(d,r)/d.minimum-1))}
function hide(){$('tip').hidden=true}
document.addEventListener('pointermove',e=>{
 const t=e.target.closest('[data-tip]');if(!t){hide();return}
 const b=$('tip');b.textContent=t.dataset.tip;b.hidden=false;
 b.style.left=Math.max(5,Math.min(innerWidth-b.offsetWidth-10,e.clientX+10))+'px';b.style.top=Math.max(5,Math.min(innerHeight-b.offsetHeight-12,e.clientY+15))+'px';
});
document.addEventListener('pointerout',e=>{if(e.target.closest('[data-tip]'))hide()});
window.addEventListener('scroll',hide);
// Common SVG axes. Values in all charts use the units specified by the axis titles.
function chart(xs,series,opt){
 const W=640,H=opt.h||300,L=66,B=H-50,T=30,R=W-33;
 const values=series.flatMap(s=>s.y.filter(Number.isFinite));
 const low=opt.zero?0:Math.min(...values,opt.dot?.[1]??Infinity);
 const high=Math.max(...values,opt.dot?.[1]??-Infinity);
 const span=Math.max(high-low,.01),min=opt.zero?0:low-.08*span,max=high+.1*span;
 const X=v=>L+(R-L)*(v-xs[0])/(xs.at(-1)-xs[0]),Y=v=>B-(v-min)/(max-min)*(B-T);
 let html=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${opt.yl} by ${opt.xl}"><text x="${L}" y="18">${opt.yl}</text>`;
 if(opt.band)html+=`<rect x="${X(opt.band[0])}" y="${T}" width="${X(opt.band[1])-X(opt.band[0])}" height="${B-T}" fill="#c8f2ea"/>`;
 for(let i=0;i<5;i++){
  const v=min+(max-min)*i/4;
  html+=`<path d="M${L} ${Y(v)} H${R}" stroke="#d7e3ed"/><text x="${L-8}" y="${Y(v)+5}" text-anchor="end">${fix(v,span<.05?3:span<5?2:span<10?1:0)}</text>`;
 }
 const ticks=opt.ticks||6;
 for(let i=0;i<ticks;i++){
  const v=xs[0]+(xs.at(-1)-xs[0])*i/(ticks-1);
  html+=`<text x="${X(v)}" y="${B+21}" text-anchor="middle">${fix(v,opt.precision??1)}</text>`;
 }
 html+=`<text x="${(R+L)/2}" y="${H-4}" text-anchor="middle">${opt.xl}</text>`;
 for(const s of series){
  const path=s.y.map((y,i)=>y==null?'':(s.y[i-1]==null?'M':'L')+X(xs[i])+' '+Y(y)).join(' ');
  html+=`<path d="${path}" fill="none" stroke="${s.color}" stroke-width="3.2" stroke-linejoin="round" ${s.dash?'stroke-dasharray="7 5"':''}/>`;
  if(xs.length<=10)html+=s.y.map((y,i)=>`<circle cx="${X(xs[i])}" cy="${Y(y)}" r="4" fill="${s.color}" stroke="white"/>`).join('');
 }
 if(opt.best!=null)html+=`<path d="M${X(opt.best)} ${T}V${B}" stroke="#008678" stroke-width="1.8" stroke-dasharray="3 4"/>`;
 if(opt.dot){
  const [x,y]=opt.dot;
  html+=`<path d="M${X(x)} ${T} V${B}" stroke="#143850" stroke-width="1.4"/><circle cx="${X(x)}" cy="${Y(y)}" r="7" fill="#143850" stroke="white" stroke-width="2.4"/>`;
 }
 const dx=X(xs[1])-L;
 xs.forEach((x,i)=>{
  const msg=[fix(x,2)+' '+opt.unit,...series.filter(s=>s.y[i]!=null).map(s=>s.name+' '+fix(s.y[i],opt.zero?3:1))].join(' · ');
  html+=`<rect x="${X(x)-dx/2}" width="${dx+.05}" y="${T}" height="${B-T}" fill="transparent" data-point="${i}" data-tip="${msg}"/>`
 });
 return legend([...series.map(s=>[s.name,s.color]),...(opt.band?[['Within 1%','#a0e6d8']]:[])])+html+'</svg>';
}
function energyChart(r,k,rate,h=300){
 return chart(r.rates,[{name:'True cost',y:r.truth,color:blue},{name:names[k],y:r[k],color:coral,dash:true}],
  {h,yl:'Energy cost (J/m)',xl:'Cycles per minute',unit:'cycles/min',band:[r.low,r.high],best:r.best,dot:[rate,cost(r,rate)]});
}
function lane(length){
 // Five cycles are shown against a fixed 14 m scale.
 const left=12,span=396;
 let s='<svg viewBox="0 0 420 96" role="img" aria-label="Distance covered by five cycles"><rect x="12" y="26" width="396" height="40" rx="4" fill="#1e5378"/>';
 for(let i=0;i<2;i++)s+=`<path d="M12 ${26+40*i}h396" stroke="#8bc8e5" stroke-width="4" stroke-dasharray="6 3"/>`;
 for(let i=0;i<5;i++){
  const step=span*length/14;
  s+=`<rect x="${left+i*step}" y="32" width="${step-2}" height="28" rx="3" fill="${i%2?'#66cce5':'#9ce6ec'}"/><text x="${left+(i+.5)*step}" y="51" text-anchor="middle" style="font-size:13px;fill:#133b5b">${i+1}</text>`;
 }
 return s+`<g id="positionMarker" visibility="hidden"><path d="M0 24V68" stroke="#072441" stroke-width="5"/><path d="M0 24V68" stroke="white" stroke-width="2"/><circle cx="0" cy="26" r="4" fill="#fbc56b" stroke="#092841"/></g><text x="12" y="15" style="fill:white;font-size:13px">Five cycles cover ${fix(5*length)} m</text><text x="12" y="88" style="fill:#bbd7ea;font-size:13px">0 m</text><text x="408" y="88" text-anchor="end" style="fill:#bbd7ea;font-size:13px">14 m</text></svg>`;
}
function selectRate(rate){
 const d=row,k=state().method;
 const r=Math.min(d.rates.at(-1),Math.max(d.rates[0],rate));
 focusRate=r;$('rate').value=r;
 const length=60*d.speed/r,loss=excess(d,r);
 $('curve').innerHTML=energyChart(d,k,r);
 $('rateLabel').textContent=fix(r)+' cycles/min';$('liveRate').textContent=fix(length)+' m/cycle';
 $('bandFlag').textContent=loss<=1.0000001?'Within 1%':'Outside 1%';
 $('bandFlag').style.background=loss<=1.0000001?'#a4ecde':'#ffd8ad';
 $('lane').innerHTML=lane(length);
 $('values').innerHTML=pairs([['True cost here',fix(cost(d,r))+' J/m'],['Excess over minimum',pct(loss,3)],['True minimum rate',fix(d.best)+' cycles/min'],['Within 1% of minimum',fix(d.low)+' – '+fix(d.high)]]);
 $('action').innerHTML=`<div class="note">${names[k]} selects <b>${fix(pick(d,k))} cycles/min</b>. Its true cost is ${pct(excess(d,pick(d,k)),3)} above the minimum.</div>`;
 resetCycles();
 drawSwimSurface(row,focusRate);
}
function stroke(){
 const s=state(),p=profile(s.profile),k=s.method;
 row=D.demos.find(d=>matches(d,s)&&d.speed===s.speed);
 const d=row;
 $('rate').min=d.rates[0];$('rate').max=d.rates.at(-1);
 selectRate(pick(d,k));
 $('curvenote').textContent='The green line marks the true optimum. The dark point shows the cost of your chosen rate. Select the curve or move the slider to test another rate. '+(s.world==='paper'&&k==='theory'?'The two curves coincide here.':'');
 $('compare').innerHTML=table(['Model','Cycles/min','True J/m','Excess'],keys.map(key=>{
  const r=pick(d,key);return [names[key],fix(r),fix(cost(d,r)),pct(excess(d,r),3)]}),keys.indexOf(k));
 $('explain').textContent=(d.world==='paper'?'The simulator follows the paper’s assumed efficiency curve. The formula knows its parameters.':'The simulator moves the preferred log cadence with speed. The paper formula still uses the original reference. ')+
 ' Cost noise affects only the learned models. All three use the same physical bounds.';
 $('params').innerHTML=pairs([['Reference cadence and length',p.R0+' cycles/min · '+p.L0+' m'],['Baseline power and drag',p.P0+' W · '+p.K+' kg/m'],['Peak efficiency parameter',pct(100*p.eta,0)],['Rate and length penalties',p.a+' and '+p.b]]);
}
function pooled(world,noise,k,metric){
 return mean(D.summary.filter(r=>r.world===world&&r.noise===noise&&r.model===k).map(r=>r[metric]));
}
function noiseStudy(){
 const s=state(),rows=D.summary.filter(d=>matches(d,s));
 const lines=keys.map(k=>({name:names[k],color:colors[k],y:speeds.map(v=>rows.find(t=>t.speed===v&&t.model===k).loss)}));
 $('losschart').innerHTML=chart(speeds,lines,{zero:true,ticks:5,unit:'m/s',yl:'Mean excess cost (%)',xl:'Speed (m/s)',h:274});
 $('benchlabel').textContent='Profile '+s.profile+' · '+fix(s.speed,1)+' m/s · '+s.noise+'% noise';
 const at=k=>rows.find(r=>r.model===k&&r.speed===s.speed),r=at(s.method);
 $('score').innerHTML=table(['Model','MAE','Excess','Hit rate'],keys.map(k=>[names[k],fix(at(k).mae),pct(at(k).loss,3),pct(at(k).hit,1)]),keys.indexOf(s.method))+
 `<div class="note"><b>${names[s.method]}</b><br>Mean absolute rate error is ${fix(r.rate_error)} cycles/min. The 90th percentile of excess cost is ${pct(r.p90,3)}.</div>`;
 $('pooled').innerHTML=table(['Noise','Formula','Cubic','Forest'],[0,3,8].map(n=>[n+'%',...keys.map(k=>pct(pooled(s.world,n,k,'loss'),3))]),[0,3,8].indexOf(s.noise))+
 '<p class="hint">Mean excess cost in this world. Each profile and speed count equally.</p>';
 $('resolution').innerHTML=bars(D.resolution.filter(d=>d.profile===s.profile&&d.world===s.world&&d.speed===s.speed).map(d=>[d.n+' rates',d.loss]));
 drawRuns(s);
}
