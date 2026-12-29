function wearPath(points,d){
 if(!$('alternate').checked)return points;
 const index=live?.stats?.brush||0;
 const pts=points.map(([x,y])=>[x,d*(2-index%3)/4+y/2]);
 return index%2?pts.reverse():pts
}
$('routeStep').oninput=()=>preview();
$('nextMove').onclick=()=>{$('routeStep').value=(Number($('routeStep').value)+1)%7;preview()};
const fields={time:'Запуск',material:'Профиль',hot:'Сопло',bed:'Стол',chamber:'Камера',eddy:'Eddy',tap_temp:'Цель Tap',nozzle:'Перед замером',tap:'Tap',spread:'Разброс',offset:'Z',span:'Перепад',spike:'Выброс',qgl:'QGL',seconds:'Секунды',tap_xy:'Tap XY',scan_seconds:'Сканирование, с',scans:'Сканы'};
const fmt=(v,k)=>v==null?'—':k==='time'?new Date(v*1000).toLocaleString(language==='en'?'en-GB':'ru-RU'):typeof v==='number'?String(+v.toFixed(5)):v;
function historyRows(){return live?.stats?.runs||[]}
let logKey='',selectedRun=null;
function showLog(){
 const stats=live?.stats||{},runs=historyRows(),c=live?.cycle||{};
 const key=JSON.stringify([stats,c,live?.air_active,$('metric').value,$('abscissa').value,$('brush_limit').value,$('filter_limit').value,selectedRun]);
 if(logKey===key)return;logKey=key;
 $('cycleNow').textContent=[c.material,c.hot&&c.hot+' °C',c.remaining!=null&&!c.ok?'Осталось до лимита '+c.remaining+' с':'',c.warn,c.error,live?.air_active?'Фильтрация активна':''].filter(Boolean).join(' · ')||'Нет данных с принтера';
 const h=stats.hours||0,b=stats.brush||0;
 $('wear').textContent='Щётка · '+b+' проходов, '+((stats.mm||0)/1000).toFixed(2)+' м. В корзину · '+(stats.purged||0)+' мм филамента. Фильтры · '+h.toFixed(2)+' ч.'+(h>=Number($('filter_limit').value)?' Замените уголь.':'')+(b>=Number($('brush_limit').value)?' Проверьте щётку.':'');
 $('csv').disabled=!runs.length;
 const metric=$('metric').value||'tap',axis=$('abscissa').value||'seq';
 const data=runs.map((r,i)=>[axis==='seq'?i+1:r[axis],r[metric]]).filter(a=>a.every(Number.isFinite));
 if(!data.length)$('chart').textContent='Нет измерений для выбранных осей.';
 else{
  const x=data.map(a=>a[0]),y=data.map(a=>a[1]),a=Math.min(...x),b=Math.max(...x),c=Math.min(...y),d=Math.max(...y);
  const pts=data.map(([m,n])=>[a===b?355:75+570*(m-a)/(b-a),c===d?86:152-125*(n-c)/(d-c)]);
  $('chart').innerHTML='<svg viewBox="0 0 720 190" width="100%"><path d="M75 16V153H655" fill="none" stroke="var(--dim)"/><g fill="var(--dim)" font-size="13"><text x="4" y="30">'+fmt(d)+'</text><text x="4" y="152">'+fmt(c)+'</text><text x="75" y="177">'+a+'</text><text x="622" y="177">'+b+'</text></g>'+(axis==='seq'?'<polyline points="'+pts.join(' ')+'" stroke="var(--accent)" stroke-width="2" fill="none"/>':'')+pts.map(([x,y],i)=>'<circle cx="'+x+'" cy="'+y+'" r="4" fill="var(--accent)"><title>'+data[i].join(' · ')+'</title></circle>').join('')+'</svg>'
 }
 const table=$('runs');
 table.innerHTML='';
 if(!runs.length){$('runDetail').textContent='После запуска с включённым журналом здесь появится история.';return}
 const head=table.insertRow();
 for(const title of Object.values(fields))head.insertCell().textContent=title;
 for(const r of [...runs].reverse()){
  const row=table.insertRow();
  for(const k in fields){
   const cell=row.insertCell();
   if(k==='time'){
    const btn=document.createElement('button');btn.type='button';btn.textContent=(r.ok?'✓ ':'! ')+fmt(r[k],k);btn.onclick=()=>{selectedRun=r.time;showLog()};cell.append(btn)
   }else cell.textContent=fmt(r[k],k)
  }
 }
 const r=runs.find(s=>s.time===selectedRun)||runs.at(-1);
 $('runDetail').innerHTML='<div class="surface">'+(r.surface||[]).map(z=>'<span style="background:hsla('+(z<0?208:24)+',80%,55%,'+Math.min(.8,.1+Math.abs(z)*4)+')">'+Number(z).toFixed(3)+'</span>').join('')+'</div>';
 const note=document.createElement('p');note.textContent=[fmt(r.time,'time'),r.error||r.warn||(r.ok?'Подготовка завершена':'Ошибка'),r.shape&&'Сетка '+r.shape.join(' × ')+' · выборка 5 × 5 в мм, Y растёт сверху вниз',r.area&&'Область '+r.area.slice(0,4).join(' / ')].filter(Boolean).join(' · ');$('runDetail').append(note)
}
$('metric').onchange=$('abscissa').onchange=showLog;
$('csv').onclick=()=>{
 const rows=[Object.values(fields),...historyRows().map(r=>Object.keys(fields).map(k=>fmt(r[k],k)))];
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\uFEFF'+rows.map(row=>row.join(';')).join('\r\n')],{type:'text/csv'}));a.download='KPM-history.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
};
