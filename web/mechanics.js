// Embedded in the Lab closure. Comparability is specific to each measurement.
let mechPlate=null, mechRun='', mechPeriod=0;
function mechCompatible(a,b,k){
 if(!a||!b||a.plate!==b.plate||a.target!==b.target)return false;
 const near=(x,y,n)=>Number.isFinite(x)&&Number.isFinite(y)&&Math.abs(x-y)<=n;
 const equal=(x,y)=>Array.isArray(x)&&Array.isArray(y)&&x.length===y.length&&x.every((v,i)=>near(v,y[i],.01));
 if(k==='bed_heat'||k==='hot_heat')
  return (k==='bed_heat'||a.hot===b.hot)&&near(a[k]?.[0],b[k]?.[0],5);
 if(a.sensor!==b.sensor||a.level!==b.level)return false;
 if(k.startsWith('Z'))return true;
 if(k==='spread'||k==='tap')
  return a.tap_temp===b.tap_temp&&equal(a.xy,b.xy);
 return a.scan_method===b.scan_method&&equal(a.scan_bounds,b.scan_bounds)&&equal(a.shape,b.shape)
}
function mechValue(r,k){
 if(!r)return;
 if(k.startsWith('Z'))return r.drives?.[k.slice(1)];
 if(k.endsWith('_heat'))return r[k]?.[1];
 return r[k]
}
function mechShift(a,b){
 if(!mechCompatible(a,b,'span')||![a.surface,b.surface].every(v=>v?.length===25&&v.every(Number.isFinite)))return;
 let delta=a.surface.map((v,i)=>v-b.surface[i]),mid=[...delta].sort((a,b)=>a-b)[12];
 return delta.map(v=>v-mid)
}
function mechTrend(samples,ref,limit){
 if(!Number.isFinite(ref)||samples.length<3||!limit)return false;
 const delta=samples.slice(-3).map(v=>v-ref);
 return delta.every(v=>v>limit)||delta.every(v=>v< -limit)
}
function mechanics(){
 const t=tr,all=data.mechanics||[],finite=Number.isFinite;
 title(t('Паспорт механического состояния','Mechanical condition report'));
 note(t('Источник — успешные подготовки при включённом журнале. Измерения выполняются в обычном цикле KPM.','Successful preparations with history enabled. Measurements come from the normal KPM cycle.'));
 if(!live.settings.history)note(t('Запись выключена. Включите «Журнал подготовки».','Recording paused. Enable preparation history.'),true);
 if(!all.length){note(t('После первой успешной подготовки здесь появятся данные. Старые записи без условий измерения не используются.','Complete a preparation to begin. Older entries lack measurement context.'));return}
 const options=[...new Set(all.map(r=>r.plate))];
 if(!options.includes(mechPlate))mechPlate=all.at(-1).plate;
 const label=x=>x||t('Без ID пластины','No plate ID');
 const group=all.filter(r=>r.plate===mechPlate),pinned=data.mechanical_refs?.[mechPlate],base=pinned||group[0];
 const controls=row();
 function select(name,arr,selected,change){
  const l=el(controls,'label',name),s=el(l,'select');
  for(const [id,text] of arr)s.add(new Option(text,id));
  s.value=selected;s.onchange=()=>{change(s.value);draw()}
 }
 select(t('Пластина','Plate'),options.map(v=>[v,label(v)]),mechPlate,x=>{mechPlate=x;mechRun=''});
 select(t('Период','Period'),[[0,t('Все запуски','All runs')],[7,t('7 дней','7 days')],[30,t('30 дней','30 days')],[90,t('90 дней','90 days')]],mechPeriod,x=>{mechPeriod=+x;mechRun=''});
 const runs=group.filter(r=>!mechPeriod||r.time>=Date.now()/1000-mechPeriod*86400);
 if(!runs.length){note(t('За этот период данных нет.','No runs in this period.'));return}
 const current=runs.find(r=>r.id===mechRun)||runs.at(-1);
 select(t('Сравнить','Compare'),[['',t('Последний запуск','Latest run')],...[...runs].reverse().map(v=>[v.id,date(v.time)+' · '+v.target+' °C'])],mechRun&&current.id===mechRun?mechRun:'',x=>mechRun=x);
 if(!mechPlate)note(t('Пластина не указана. Убедитесь, что покрытие между замерами не менялось.','Plate unknown. Check that the surface has not changed.'),true);
 let summary=el(root,'div','','mechSummary');
 for(const [r,name] of [[base,pinned?t('Эталон','Reference'):t('Первый в истории','Earliest stored')],[current,t('Выбранный запуск','Selected run')]]){
  const block=el(summary,'div');el(block,'small',name);el(block,'b',date(r.time));
  el(block,'span',label(r.plate)+' · '+r.target+' / '+r.hot+' °C · '+(r.material||'—'));
  el(block,'span',t('Камера ','Chamber ')+(r.chamber??'—')+' °C · Eddy '+(r.eddy??'—')+' °C');
  el(block,'span',(r.level===0?'QGL':r.level===1?'Z Tilt':t('Режим ','Mode ')+r.level)+' · '+(r.scan_method||'—'));
  el(block,'span','Tap '+(r.xy?.map(v=>v.toFixed(2)).join(' × ')||'—')+' · '+(r.xy?r.tap_temp+' °C':'—'));
  el(block,'span',t('Карта ','Mesh ')+(r.shape?.join(' × ')||'—')+' · '+(r.scan_bounds?.join(', ')||'—'));
  el(block,'span',t('Старт нагрева ','Initial temperatures ')+(r.bed_heat?.[0]??'—')+' / '+(r.hot_heat?.[0]??'—')+' °C')
 }
 let bar=row();
 op(bar,t('Сделать выбранный запуск эталоном','Set selected run as reference'),()=>{
  if(confirm(t('Сохранить эталон для этой пластины?','Save reference for this plate?')+' '+label(mechPlate)+' · '+date(current.time)))
   command('MECHANICS ID='+current.id+' PREVIOUS='+(pinned?.id||'-'))
 });
 const drives=[...new Set([base,...runs].flatMap(v=>Object.keys(v.drives||{})))].sort().map(k=>'Z'+k);
 const names={spread:t('Разброс Tap','Tap spread'),tap:t('Медиана Tap','Tap median'),span:t('Перепад карты','Mesh range'),spike:t('Локальный пик','Local spike'),bed_heat:t('Нагрев стола','Bed heating'),hot_heat:t('Финальный нагрев сопла','Final nozzle heating')};
 const keys=[...drives,...Object.keys(names)];
 const rows=runs.slice(0,runs.indexOf(current)+1);
 btn(bar,t('Скачать CSV','Download CSV'),()=>{
  const header=['utc','plate','bed_C','hot_C','chamber_C','eddy_C','sensor','level','tap_C','X','Y','mesh_x0','mesh_y0','mesh_x1','mesh_y1','nx','ny','bed_start_C','hot_start_C',...keys.map(k=>k+(k.endsWith('_heat')?'_s':'_mm'))];
  const csv=[header,...runs.map(r=>[new Date(r.time*1000).toISOString(),r.plate,r.target,r.hot,r.chamber,r.eddy,r.sensor,r.level,r.tap_temp,...(r.xy||[null,null]),...(r.scan_bounds||Array(4)),...(r.shape||Array(2)),r.bed_heat?.[0],r.hot_heat?.[0],...keys.map(k=>mechValue(r,k))])].map(a=>a.join(',')).join('\r\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='KPM-mechanics.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 });
 note(t('Прочерк означает отсутствие данных или несопоставимые условия. Сверьте температуры камеры и Eddy, особенно после обслуживания.','A dash indicates missing or incompatible data. Check chamber and Eddy temperatures, especially after service.'));
 if(!drives.length)note(t('Нет сообщений о поправках двигателей QGL или Z Tilt.','No QGL or Z Tilt motor adjustments reported.'));
 let table=el(el(root,'div','','mechScroll'),'table','','mechTable');
 let head=el(table,'tr');
 for(let s of t(['Показатель','База','Выбор','Разница','Замеров'],['Metric','Base','Selected','Delta','Samples']))el(head,'th',s);
 let alerts=[];
 function subset(k){return rows.filter(r=>mechCompatible(current,r,k)&&finite(mechValue(r,k)))}
 for(let k of keys){
  const heat=k.endsWith('_heat'),a=mechValue(base,k),b=mechValue(current,k),valid=finite(a)&&finite(b)&&mechCompatible(current,base,k);
  let group=subset(k),line=el(table,'tr'),unit=heat?t('с','s'):t('мм','mm'),format=v=>finite(v)?v.toFixed(heat?1:4):'—';
  let name=names[k]||k;
  for(let s of [name+' · '+unit,format(a),format(b),valid?(b>a?'+':'')+format(b-a):'—',group.length])el(line,'td',s);
  if(pinned&&valid&&mechTrend(group.filter(r=>r.time>base.time).map(r=>mechValue(r,k)),a,k.startsWith('Z') ? 0.1 : 0))alerts.push(k)
 }
 if(alerts.length)note(t('Проверьте приводы ','Check drives ')+alerts.join(', ')+t('. Три последовательных сопоставимых замера отклоняются от эталона в одну сторону более чем на 0,10 мм. Проверьте прогрев и крепления.','. Three consecutive comparable readings shifted over 0.10 mm in one direction. Check temperatures and mounts.'),true);
 if(rows.length===1)note(t('Графики появятся со второго сопоставимого запуска.','Charts start with the second comparable run.'));
 const delta=mechShift(current,base);
 title(t('Изменение формы стола · мм','Bed shape change · mm'));
 if(delta){
  const grid=el(root,'div','','mechGrid'),scale=Math.max(.001,...delta.map(Math.abs));
  for(let y=4;y>=0;y--)for(let x=0;x<5;x++){
   let d=delta[y*5+x],cell=el(grid,'span',(d>0?'+':'')+d.toFixed(3));
   cell.style.backgroundColor='rgba('+(d>0?'238,134,48':'48,139,234')+','+(.44*Math.abs(d)/scale)+')'
  }
  note(t('Сверху +Y. Оранжевый — выше, синий — ниже. Выборка 5 × 5 после вычитания медианы разностей. Максимум по модулю ','Top is +Y. Orange is higher, blue lower. 5 × 5 samples with median difference removed. Peak absolute change ')+Math.max(...delta.map(Math.abs)).toFixed(3)+' mm')
 }else note(t('Нужны одинаковые границы, сетка, режим сканирования, датчик, выравнивание и уставка стола.','Match bounds, grid, scan mode, sensor, leveling and bed target.'));
 title(t('Динамика до выбранного запуска','Trends through selected run'));
 note(t('Слева направо — сопоставимые запуски по порядку. Для нагрева начальные температуры должны отличаться не более чем на 5 °C.','Comparable runs in order from left to right. Heating starts must be within 5 °C.'));
 for(const list of [drives,['spread'],['tap'],['span','spike'],['bed_heat'],['hot_heat']]){
  if(!list.length)continue;
  const set=rows.filter(r=>mechCompatible(current,r,list[0])&&list.some(k=>finite(mechValue(r,k))));
  if(!set.length)continue;
  let legend=row();list.forEach((k,i)=>el(legend,'b',names[k]||k).style.color=ink[(i+1)%5]);
  el(legend,'small',(list[0].endsWith('_heat')?'s':'mm')+' · '+set.length+' · '+date(set[0].time)+' → '+date(set.at(-1).time));
  if(set.length>=2)graph(list.map(k=>set.map(r=>mechValue(r,k))))()
 }
}
