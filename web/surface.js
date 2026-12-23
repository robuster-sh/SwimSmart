// The noise setting affects fitted curves, but never the true cost surface.
// Cache six color maps and move just the cursor as the cadence slider moves.
window.drawSwimSurface = (() => {
  const first = 20, last = 70; // Identical cadence axis for all profiles.
  const colors = ['#b2efdc','#6bd5d8','#37abc9','#217cb4','#20558b','#11334f'];
  const cuts = [1,5,15,30,60];
  const cache = new Map();
  const pc = f => (100*f).toFixed(6) + '%';
  const x = r => pc((r-first)/(last-first));
  const parent = $('surfaceviz');
  let lines, setting, active, selected, readout, track;

  // At fixed speed the excess rises monotonically on either side of the
  // constrained minimum, including when the minimum is at a physical limit.
  function edge(d, end, limit) {
    if (excess(d,end) <= limit) return end;
    let inside = d.best, outside = end;
    for (let i=0; i<36; i++) {
      const mid = (inside+outside)/2;
      if (excess(d,mid) <= limit) inside = mid;
      else outside = mid;
    }
    return inside;
  }

  function strip(d) {
    const lo = d.rates[0], hi = d.rates.at(-1);
    const local = rate => pc((rate-lo)/(hi-lo));
    const stops = [];
    for (let i=cuts.length-1; i>=0; i--) {
      const pos = local(edge(d,lo,cuts[i]));
      stops.push(colors[i+1]+' '+pos,colors[i]+' '+pos);
    }
    for (let i=0; i<cuts.length; i++) {
      const pos = local(edge(d,hi,cuts[i]));
      stops.push(colors[i]+' '+pos,colors[i+1]+' '+pos);
    }
    return {d,lo,hi,paint:'linear-gradient(to right,'+stops.join(',')+')'};
  }

  function palette(d) {
    const key = d.profile + '/' + d.world;
    if (!cache.has(key)) {
      const rows = D.demos.filter(q => q.profile===d.profile && q.world===d.world && q.noise===0);
      cache.set(key,rows.sort((a,b)=>b.speed-a.speed).map(strip));
    }
    return cache.get(key);
  }

  function choose(line, rate) {
    if (line!==active) {
      $('speed').value = String(line.data.d.speed);
      stroke(); // Synchronize comparison table, physical bounds and model curve.
    }
    selectRate(rate);
  }

  function keyChoice(e, line) {
    const i = lines.indexOf(line), {lo,hi,d} = line.data;
    let rate = line===active ? selected : d.best;
    const step = e.shiftKey ? 1 : .1;
    switch (e.key) {
      case 'ArrowRight': rate += step; break;
      case 'ArrowLeft': rate -= step; break;
      case 'ArrowUp': line = lines[Math.max(0,i-1)]; break;
      case 'ArrowDown': line = lines[Math.min(lines.length-1,i+1)]; break;
      case 'Home': rate=lo; break;
      case 'End': rate=hi; break;
      case 'Enter': rate=d.best; break;
      default: return;
    }
    e.preventDefault();
    hide();
    choose(line,rate); // selectRate clips to the newly selected row's limits.
    line.bar.focus({preventScroll:true});
  }

  function rateAt(e,line) {
    const {lo,hi,d} = line.data;
    if (e.target===line.best && !line.drag) return d.best;
    const rect = line.bar.getBoundingClientRect();
    const t = Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width));
    return lo+(hi-lo)*t;
  }

  function bind(line) {
    const {bar,button} = line;
    button.onclick = () => { hide(); choose(line,line.data.d.best); };
    bar.onkeydown = e => keyChoice(e,line);
    bar.onpointerdown = e => {
      if (e.button!==0) return;
      // Capture the original target before pointer capture retargets a click
      // from the minimum diamond to its parent and rounds its coordinates.
      line.clickRate = rateAt(e,line);
      if (e.pointerType!=='mouse') return;
      bar.setPointerCapture(e.pointerId);
      line.drag = {x:e.clientX, moved:false};
    };
    bar.onpointermove = e => {
      const d = line.data.d;
      const r = rateAt(e,line);
      if (line.drag && Math.abs(e.clientX-line.drag.x)>2) line.drag.moved=true;
      if (line.drag?.moved) choose(line,r);
      bar.dataset.tip = fix(d.speed,1)+' m/s · '+fix(r)+' cycles/min · '+
        fix(cost(d,r))+' J/m · '+pct(excess(d,r),3)+' excess';
    };
    bar.onpointerup = e => {
      if (line.drag?.moved) choose(line,rateAt(e,line));
      line.skipClick = !!line.drag?.moved;
      line.drag=null;
    };
    bar.onpointercancel = () => { line.drag=null; line.skipClick=false; line.clickRate=null; };
    bar.onclick = e => {
      hide();
      if (!line.skipClick) choose(line,line.clickRate ?? rateAt(e,line));
      line.skipClick=false;
      line.clickRate=null;
    };
  }

  function initSurface() {
    const ranges = ['0–1%','1–5%','5–15%','15–30%','30–60%','>60%'];
    const key = ranges.map((label,i)=>{
      const exact = i===0 ? 'Up to 1%' : i===5 ? 'More than 60%' :
        'More than '+cuts[i-1]+'% through '+cuts[i]+'%';
      return '<span title="'+exact+'"><i style="background:'+colors[i]+'"></i>'+label+'</span>';
    }).join('');
    const axis = Array.from({length:11},(_,i)=>'<span style="left:'+10*i+'%">'+(20+5*i)+'</span>').join('');
    const rowHTML = '<div class="ssv-row"><span class="ssv-speed"></span>'+
      '<div class="ssv-space"><div class="ssv-band" role="slider" tabindex="-1" '+
      'aria-describedby="ssv-guide"><i class="ssv-best" aria-hidden="true"></i></div></div>'+
      '<button type="button" class="ssv-choose"></button></div>';
    parent.innerHTML =
      '<div class="ssv-title"><div><h3>Excess energy by speed and cadence</h3>'+
      '<p class="hint">Each row compares rates at one speed. The lowest simulated cost in that row sets the 0% reference.</p></div>'+
      '<div class="ssv-reading"><span></span><b></b></div></div>'+
      '<div class="ssv-legend"><div>'+key+'</div><div>'+
      '<span><i class="ssv-gem"></i>Minimum</span><span><i class="ssv-ring"></i>Your rate</span>'+
      '<span><i class="ssv-empty"></i>Infeasible</span></div></div>'+
      '<div class="ssv-row ssv-header"><span>m/s</span><span>Cadence (cycles/min)</span><span>Best rate</span></div>'+
      '<div class="ssv-rows">'+rowHTML.repeat(speeds.length)+'</div>'+
      '<div class="ssv-row"><div class="ssv-axis" aria-hidden="true">'+axis+'</div></div>'+
      '<p class="hint" id="ssv-guide">Select a color to update the curve above, or choose a best rate on the right. '+
      'On a focused band, use ← → for cadence, ↑ ↓ for speed and Enter for the minimum.</p>';
    readout = parent.querySelector('.ssv-reading');
    track = document.createElement('i');
    track.className='ssv-ring ssv-cursor';
    track.setAttribute('aria-hidden','true');
    lines = Array.from(parent.querySelectorAll('.ssv-rows .ssv-row'), node => {
      const line = {node,bar:node.querySelector('.ssv-band'),best:node.querySelector('.ssv-best'),
                    button:node.querySelector('button'),label:node.querySelector('.ssv-speed')};
      bind(line);
      return line;
    });
  }

  function value(line,r) {
    line.bar.setAttribute('aria-valuenow',r);
    line.bar.setAttribute('aria-valuetext',fix(r)+' cycles per minute, '+
      pct(excess(line.data.d,r),3)+' above minimum cost');
  }

  function loadRows(rows) {
    rows.forEach((data,i)=>{
      const line = lines[i], {bar,best,button,label} = line;
      const {lo,hi,d,paint} = data;
      line.data=data;
      label.textContent=fix(d.speed,1);
      button.textContent=fix(d.best);
      button.setAttribute('aria-label','Choose '+fix(d.best)+' cycles per minute, minimum at '+fix(d.speed,1)+' m/s');
      bar.style.left=x(lo);
      bar.style.width=pc((hi-lo)/(last-first));
      bar.style.backgroundImage=paint;
      best.style.left=pc((d.best-lo)/(hi-lo));
      bar.setAttribute('aria-label','Cadence at '+fix(d.speed,1)+' metres per second');
      bar.setAttribute('aria-valuemin',lo);
      bar.setAttribute('aria-valuemax',hi);
      bar.removeAttribute('data-tip');
      value(line,d.best);
    });
  }

  return (d,rate) => {
    if (!parent) return;
    if (!lines) initSurface();
    const rows = palette(d);
    if (setting!==rows) {
      setting=rows;
      loadRows(rows);
    }
    const line = lines.find(l=>l.data.d.speed===d.speed);
    if (line!==active) {
      if (active) {
        active.node.classList.remove('ssv-active');
        active.bar.tabIndex=-1;
        value(active,active.data.d.best);
      }
      active=line;
      line.node.classList.add('ssv-active');
      line.bar.tabIndex=0;
      line.bar.appendChild(track);
    }
    selected=rate;
    track.style.left=pc((rate-line.data.lo)/(line.data.hi-line.data.lo));
    value(line,rate);
    readout.firstElementChild.textContent=fix(d.speed,1)+' m/s · '+fix(rate)+' cycles/min';
    readout.lastElementChild.textContent=pct(excess(d,rate),3)+' excess';
  };
})();
