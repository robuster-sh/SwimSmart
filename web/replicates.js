// Animate the existing fixed-scale diagram only after an explicit click.
let cycleFrame;
function resetCycles(){
 cancelAnimationFrame(cycleFrame);
 $('playCycles').textContent='▶ Play 5 cycles';
 $('playCycles').setAttribute('aria-pressed','false');
 $('cycleTime').textContent=fix(300/focusRate)+' s at '+fix(row.speed,1)+' m/s';
 const marker=$('positionMarker');
 if(marker)marker.setAttribute('visibility','hidden');
}
$('playCycles').onclick=()=>{
 if($('playCycles').getAttribute('aria-pressed')==='true'){resetCycles();return}
 const duration=300/focusRate, speed=row.speed, marker=$('positionMarker');
 $('playCycles').textContent='■ Stop';
 $('playCycles').setAttribute('aria-pressed','true');
 const start=performance.now(), reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 const frame=now=>{
  const elapsed=Math.min(duration,Math.max(0,(now-start)/1000));
  const t=reduced && elapsed<duration?Math.floor(5*elapsed/duration)*duration/5:elapsed;
  marker.setAttribute('visibility','visible');
  marker.setAttribute('transform','translate('+(12+396*t*speed/14)+' 0)');
  $('cycleTime').textContent=fix(t,2)+' s  ·  '+fix(t*speed)+' m';
  if(elapsed<duration)cycleFrame=requestAnimationFrame(frame);
  else{
   $('playCycles').textContent='↻ Replay';
   $('playCycles').setAttribute('aria-pressed','false');
  }
 };
 cycleFrame=requestAnimationFrame(frame);
};

// All three charts use the same y scale. Each column is one replicate.
function drawRuns(s){
 const sets=D.runs[[s.profile,s.world,s.noise,fix(s.speed,1)].join('|')];
 const peak=Math.max(...keys.flatMap(k=>sets[k])),scale=Math.max(1.25,Math.ceil(peak*2.1)/2);
 const title='True excess cost · '+s.profile+' · '+fix(s.speed,1)+' m/s · '+s.noise+'% noise';
 $('runsviz').innerHTML=`<div class="row"><h3>All 30 runs</h3><span class="hint">${title}</span></div>
 <p class="hint">Each bar shows the extra energy per metre for one choice. The shaded zone is within 1% of the minimum. All three scales run from 0 to ${pct(scale,2)}.</p>
 <div class="strips">${keys.map(k=>`<div class="strip" style="--ink:${colors[k]};--band:${100/scale}%">
  <div class="row"><b>${names[k]}</b><span>${pct(mean(sets[k]),3)} mean</span></div>
  <div class="runbars" role="img" aria-label="${names[k]}: ${sets[k].filter(v=>v<=1).length} of 30 choices within one percent">${sets[k].map((v,i)=>`<i data-run="${i}" style="--height:${100*v/scale}%" data-tip="${names[k]} · run ${i+1} · ${pct(v,4)}"><u></u></i>`).join('')}</div>
  <div class="row runaxis"><span>Run 1</span><span>15</span><span>30</span></div>
 </div>`).join('')}</div>
 <div class="probe"><label for="runNumber">Inspect run <b id="runLabel"></b></label><input id="runNumber" type="range" min="1" max="30" value="1"><span id="runNumbers" aria-live="polite"></span></div>`;
 const show=i=>{
  $('runNumber').value=i+1;
  $('runLabel').textContent=i+1;
  $('runsviz').querySelectorAll('[data-run]').forEach(el=>el.classList.toggle('current',+el.dataset.run===i));
  $('runNumbers').innerHTML=keys.map(k=>`<span>${names[k]} <b style="color:${colors[k]}">${pct(sets[k][i],3)}</b></span>`).join('');
 };
 $('runNumber').oninput=e=>show(+e.target.value-1);
 $('runsviz').onclick=e=>{const bar=e.target.closest('[data-run]');if(bar)show(+bar.dataset.run)};
 show(0);
}
