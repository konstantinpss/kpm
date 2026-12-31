// Streaming preflight is advisory. Never grant a motion permit here.
function studioAudit(cfg,hw,translate){
 const t=translate, issues=new Map(),add=(k,v)=>{if(issues.size<20&&!issues.has(v))issues.set(v,k+' · '+line)};
 let line=0,start=0,end=0,x,y,z,e=0,f=0,rel=false,xyz=false,flow=0,mult=1,feed=1,profile='',diam=0,temp=0;
 const err=v=>add('⛔',v),warn=v=>add('⚠',v),partial=v=>add('?',v);
 function read(s){
  line++;
  let h=s.match(/^;\s*(printer_settings_id|nozzle_diameter)\s*=\s*(.*)/i);
  if(h){let v=h[2].replace(/"/g,'').trim();if(h[1].toLowerCase()==='nozzle_diameter')diam=parseFloat(v);else profile=v}
  const [op,...a]=s.split(';')[0].trim().toUpperCase().split(/\s+/);
  if(!op)return;
  if(['G28','QUAD_GANTRY_LEVEL','BED_MESH_CALIBRATE','Z_TILT_ADJUST','PROBE','SAVE_CONFIG','BED_MESH_CLEAR','BED_MESH_PROFILE','SET_KINEMATIC_POSITION'].includes(op))warn(t('Повторная калибровка или изменение базы','Recalibration or coordinate change')+' '+op);
  const d={};for(const token of a){let m=token.match(/^([A-Z_]+)=?([-+\d.]+)$/);if(m)d[m[1]]=+m[2]}
  if(['PRINT_START','KPM_START'].includes(op)){start++;temp=d.EXTRUDER;if(end||start>1)err(t('Повторный старт','Repeated start'));if(d.BED>=hw.setup?.bed_max)err('BED ≥ max_temp');return}
  if(['PRINT_END','KPM_END'].includes(op)){if(!start||++end>1)err(t('Порядок завершения','End sequence'));return}
  if(op==='SET_GCODE_OFFSET'||op==='SET_KINEMATIC_POSITION'||op==='G92'&&'Z'in d)warn(t('Изменение координат Z','Z coordinates changed'));
  if(['M104','M109','M140','M190','SET_HEATER_TEMPERATURE'].includes(op)){
   if(['M104','M109'].includes(op)&&d.S>0&&(d.S<cfg.low||d.S>cfg.high))warn(op+' · °C');
   if((d.S||d.TARGET)&&(!start||end||op==='M109'||op==='M190'))warn(t('Дополнительный нагрев','Additional heating'));
   if((d.S||d.TARGET)>=(['M140','M190'].includes(op)||s.includes('heater_bed')?hw.setup?.bed_max:hw.setup?.max_temp))err(op+' ≥ max_temp')
  }
  if(op==='M82'||op==='M83')rel=op==='M83';
  if(op==='G90'||op==='G91')xyz=op==='G91';
  if(op==='G92'&&'E'in d)e=d.E;
  if(op==='M220')feed=d.S/100;
  if(op==='M221')mult=d.S/100;
  if(!/^G[01]$/.test(op)){
   if(!/^(M(73|8[234]|10[4679]|1[1789]\d|20[45]|22[01]|400|486|900)|G(4|17|21|9[012])|T0|SET_PRINT_STATS_INFO|EXCLUDE_OBJECT_(DEFINE|START|END)|SET_PRESSURE_ADVANCE|SET_VELOCITY_LIMIT|SET_FAN_SPEED|RESPOND)$/.test(op))partial(t('Неполная проверка команд','Incomplete command coverage')+' · '+op.slice(0,30));
   return
  }
  let [u,v,w]=[x,y,z].map((n,i)=>{let key='XYZ'[i];return key in d?d[key]+(xyz?n:0):n});
  if([u,v,w].some((n,i)=>n<hw.lo?.[i]||n>hw.hi?.[i]))err(t('За пределами осей','Axis limit'));
  if(xyz||a.some(token=>!/^[XYZEF][-+\d.]+$/.test(token)))partial(t('Координаты требуют проверки','Check coordinates'));
  if(d.F)f=d.F;
  if('E'in d){
   let delta=rel?d.E:d.E-e;e+=delta;
   const length=Math.hypot(u-x,v-y,(w??0)-(z??0));
   if(delta>0&&length&&f)flow=Math.max(flow,delta*Math.PI*((hw.setup?.filament||1.75)/2)**2*f*feed*mult/(60*length));
   else if(delta>0&&('X'in d||'Y'in d))partial(t('Расход определён частично','Partial flow estimate'))
  }
  x=u;y=v;z=w
 }
 return {read,report(){
  if(!start||!end)err(t('Проверьте начало и конец','Check start/end'));
  const tip=(cfg.automation&&cfg.tips.find(r=>r.name===cfg.nozzle)?.diameter)||hw.setup?.nozzle;
  if(!diam||!tip)partial(t('Нет диаметра','Missing diameter'));else if(Math.abs(diam-tip)>.001)err(t('Диаметр сопла','Nozzle diameter'));
  if(cfg.machine&&profile!==cfg.machine)warn(t('Профиль принтера','Printer preset'));
  if(!temp)partial('EXTRUDER');else if(temp<cfg.low||temp>cfg.high||temp>=hw.setup?.max_temp)err('EXTRUDER '+temp+' °C');
  if(cfg.flow&&flow>cfg.flow)warn(t('Расход выше лимита','Flow above limit'));
  return [t('Оценка пика G0/G1','G0/G1 estimated peak')+' ≈ '+flow.toFixed(2)+' mm³/s · '+profile,...Array.from(issues).slice(0,20).map(([v,k])=>k+' · '+v)].join('\n')
 }}
}

let workshop=typeof document.createElementNS==='function'?makeStudio():null;
function makeStudio(){
 const base=/*BASE*/{},t=(a,b)=>language==='en'?b:a,clone=v=>JSON.parse(JSON.stringify(v)),
 body=$('stBody'),tabs=$('stTabs'),actions=$('stActions'),msg=v=>$('stMsg').textContent=v,
 date=n=>new Date(n*1000).toLocaleString(),mean=v=>v.reduce((a,b)=>a+b,0)/v.length,
 diff=v=>Math.max(...v)-Math.min(...v),fmt=n=>Number.isFinite(n)?Number(n.toFixed(4)):'—';
 let d={settings:base,rev:0,jobs:[],counts:{},totals:{},lanes:[0,0,0],backups:[],service:[]},cfg=clone(base),changed=false,tab='modules',open=false,loading=false,sending=false,show=0;
 const store='kpm.studio.demo', pages=()=>({
  modules:t('Модули','Modules'),jobs:t('Паспорта','Jobs'),heat:t('Прогрев','Warm-up'),drives:'QGL',layer:t('Первый слой','First layer'),tips:t('Сопла','Nozzles'),wipes:t('Очистка','Cleaning'),care:t('Обслуживание','Maintenance'),checks:t('Проверки','Preflight'),plan:t('Сценарий','Sequence'),camera:t('Камера','Camera'),keys:'Mini12864',copies:t('Копии','Backups')});
 const el=(p,tag,v='',cls='')=>{let e=document.createElement(tag);e.className=cls;e.textContent=v;p.append(e);return e},
 row=()=>el(body,'div','','stRow'),hint=v=>el(body,'p',v),title=v=>el(body,'h3',v);
 function button(p,v,fn){let e=el(p,'button',v);e.type='button';e.onclick=async()=>{try{await fn()}catch(x){msg(x.message)}};return e}
 function download(name,v){
  let a=document.createElement('a');a.download=name;a.href=URL.createObjectURL(new Blob([v],{type:'text/plain;charset=utf-8'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 }
 function edit(){changed=true;msg(t('Изменения Studio не сохранены','Unsaved Studio changes'))}
 function field(p,o,k,v,opt=null,fn=edit){
  let a=o[k],type=typeof a,box=type==='boolean',l=el(p,'label','',box?'checkField':'');el(l,'span',v);
  let e=el(l,opt?'select':'input');if(opt)for(let [n,label] of opt)e.add(new Option(label,n));
  else e.type=box?'checkbox':type==='number'?'number':'text';
  if(box)e.checked=a;else e.value=a;
  if(type==='number'&&!opt)e.step='any';
  e.oninput=()=>{o[k]=box?e.checked:type==='number'?e.value===''?NaN:+e.value:e.value;fn()};return e
 }
 function table(cols,rows){
  let a=el(el(body,'div','','stScroll'),'table');
  for(let [i,r] of [cols,...rows].entries()){let tr=el(a,'tr');for(let v of r)el(tr,i?'td':'th',v??'—')}
 }
 function graph(rows,names){
  if(rows.length<2)return;
  let c=el(body,'canvas');c.width=960;c.height=240;
  let g=c.getContext('2d'),colors=['#e88635','#379ad5','#15b797','#bd84dc'],all=rows.flatMap(r=>r.slice(1)).filter(Number.isFinite);
  let lo=Math.min(...all),hi=Math.max(...all);if(!all.length)return;
  let a=row();
  names.forEach((v,i)=>{
   let label=el(a,'span',v);label.style.borderBottom='3px solid '+colors[i];g.strokeStyle=colors[i];g.lineWidth=3;g.beginPath();
   for(let r of rows)if(Number.isFinite(r[i+1]))g.lineTo(72+880*(r[0]-rows[0][0])/(rows.at(-1)[0]-rows[0][0]||1),210-193*(r[i+1]-lo)/(hi-lo||1));g.stroke()
  });
  g.fillStyle=getComputedStyle(body).color;g.font='17px sans-serif';g.fillText(fmt(hi),1,19);g.fillText(fmt(lo),1,209);g.fillText(rows[0][0],72,236);g.fillText(rows.at(-1)[0],885,236)
 }
 async function reload(){
  if(loading||changed||!online)return;
  loading=true;
  try{
   let next=demo?JSON.parse(localStorage.getItem(store)||'null')||d:(await request('/printer/objects/query?kpm_studio')).status.kpm_studio;
   if(!next)throw Error('KPM 0.17+');
   if(!changed){d=next;cfg=clone(d.settings);if(open)draw();msg(d.fault||'')}
  }catch(e){msg(e.message)}finally{loading=false}
 }
 async function send(action,obj){
  if(sending||!online||busy||live?.active&&!['complete','error','cancelled'].includes(printState)||(!demo&&!live?.workshop))throw Error('KPM Studio · offline / busy');
  if(action!=='SAVE'&&changed)throw Error(t('Сначала сохраните Studio','Save Studio first'));
  sending=true;
  try{
   let data=JSON.stringify(obj);
   if(demo){
    if(action==='SAVE'){
     if(d.settings.history)d.backups=[...d.backups,{time:Date.now()/1000,settings:live.settings,studio:d.settings,catalog:live.catalog}].slice(-8);
     d.settings=clone(cfg);d.rev++
    }
    if(action==='SERVICE')d.service.push({...obj,time:Date.now()/1000,base:d.totals});
    if(action==='RATE')Object.assign(d.jobs.find(r=>r.id===obj.id),obj);
    localStorage.setItem(store,JSON.stringify(d))
   }else{
    let hex=Array.from(new TextEncoder().encode(data),x=>x.toString(16).padStart(2,'0')).join('');
    await request('/printer/gcode/script','KPM_STUDIO ACTION='+action+' REV='+d.rev+' DATA='+hex)
   }
   changed=false;await reload();await sync();msg(t('Сохранено','Saved'))
  }finally{sending=false}
 }
 function modules(){
  field(row(),cfg,'track',t('Вести паспорта и счётчики','Record jobs and counters'));
  field(row(),cfg,'automation',t('Применять сценарий Studio, сопла и рецепты очистки','Apply Studio workflow, nozzles and wipe recipes'));
  hint(t('Последние 40 циклов. Скройте ненужные разделы. Активные настройки сохраняют действие.','Last 40 cycles. Hide unused pages. Active settings remain in effect.'));
  let p=row();
  for(let [k,v] of Object.entries({...pages(),sound:t('Звук','Sound'),lighting:t('Подсветка','Lights'),eddy:'Eddy',health:'KPM Lab',analysis:t('Анализ','Analysis'),logs:t('История','History'),service:t('Сервис','Service')})){
   if(k==='modules')continue;
   let a={on:!cfg.hidden.includes(k)};
   field(p,a,'on',v,null,()=>{cfg.hidden=cfg.hidden.filter(n=>n!==k);if(!a.on)cfg.hidden.push(k);edit()})
  }
  button(row(),t('Скрыть отсутствующее оборудование','Hide missing hardware'),()=>{
   for(let [k,ok] of Object.entries({drives:live?.machine?.setup?.qgl,sound:Object.keys(live?.sound?.devices||{}).length,eddy:live?.machine?.setup?.threshold,keys:live?.machine?.setup?.display,lighting:live?.machine?.setup?.led}))
    if(!ok&&!cfg.hidden.includes(k))cfg.hidden.push(k);
   edit();draw()
  })
 }
 function collection(key,columns,defaults){
  for(let a of cfg[key]){
   let p=row();for(let [k,v,opt] of columns)field(p,a,k,v,opt);
   button(p,'×',()=>{cfg[key].splice(cfg[key].indexOf(a),1);edit();draw()})
  }
  button(row(),t('+ Добавить','+ Add'),()=>{cfg[key].push({...defaults});edit();draw()}).disabled=cfg[key].length>=20
 }
 const name=()=>t('Название','Name');
 function tips(){
  field(row(),cfg,'nozzle',t('Активное сопло','Active nozzle'),[['','—'],...cfg.tips.map(a=>[a.name,a.name])]);
  hint(t('После переименования выберите сопло снова. «Заменить Z» задаёт итоговую поправку Tap в режиме «Авто». Ручной выбор пластины имеет приоритет. Несовпадение диаметра с Klipper остановит старт.','Reselect after renaming. Override Z replaces the final Tap trim in Auto. A pinned plate takes priority. Diameter mismatch blocks start.'));
  collection('tips',[['name',name()],['metal',t('Материал','Metal')],['diameter','Ø mm'],['trim','Z ±0.15'],['apply',t('Заменить Z','Override Z')]],{name:'T'+(cfg.tips.length+1),metal:'',diameter:live?.machine?.setup?.nozzle||.4,trim:0,apply:false});
  table([name(),'h','kg',t('Очистки','Wipes')],Object.entries(d.counts).map(([k,a])=>[k||'—',fmt(a.h),fmt(a.kg),a.brush]));
  hint(t('После замены проверьте диаметр, PID, Tap и первый слой.','After changing tips, check diameter, PID, Tap and first layer.'))
 }
 function wipes(){
  field(row(),cfg,'boost',t('Дополнительная протирка при смене материала','Extra wipe on material change'));
  hint(t('Точное имя профиля KPM. Дополнительный проход работает с двойной очисткой. Повтор Tap уже включает протирку.','Exact KPM profile name. Extra pass requires double cleaning. Tap retries already include wiping.'));
  collection('wipes',[['name',name()],['pattern',t('Рисунок','Pattern'),['Zigzag','Line','Circle','Wave'].map((v,i)=>[i,v])],['speed','5–80 mm/s'],['cycles',t('Циклы 1–8','Cycles 1–8')],['retries','Tap 0–2']],{name:'',pattern:0,speed:20,cycles:3,retries:1});
  field(row(),cfg,'capacity',t('Вместимость корзины, мм филамента','Bucket capacity, mm of filament'));
  hint(t('Продувки KPM','KPM purge')+' ≈ '+fmt(100*(live?.stats?.purged||0)/cfg.capacity)+'% · '+t('Проходы по трём полосам','Passes by lane')+' '+d.lanes.join(' / '));
  button(row(),t('Чередование полос →','Alternate lanes →'),()=>go('brush'))
 }
 function care(){
  field(row(),cfg,'density',t('Плотность, г/см³','Density, g/cm³'));
  hint(t('Масса оценочная. Часы учитывают подготовку и паузы. Уникальное имя связывает задачу с журналом.','Mass is estimated. Hours include preparation and pauses. Unique names link tasks to logs.'));
  collection('tasks',[['name',name()],['limit',t('Интервал','Interval')],['unit',t('Единицы','Units'),['kg','h','brush','jobs'].map(v=>[v,v])]],{name:'',limit:200,unit:'h'});
  let note={note:''};field(row(),note,'note',t('Комментарий','Note'),null,()=>{});
  for(let a of cfg.tasks){
   let last=d.service.slice().reverse().find(x=>x.name===a.name),v=(d.totals[a.unit]||0)-(last?.base[a.unit]||0);
   let p=row();el(p,'b',(v>=a.limit?'⚠ ':'')+a.name+' · '+fmt(v)+' / '+a.limit+' '+a.unit);
   button(p,t('Выполнено','Done'),()=>send('SERVICE',{name:a.name,...note}))
  }
  table(['',name(),t('Комментарий','Note')],d.service.slice(-25).reverse().map(v=>[date(v.time),v.name,v.note]))
 }
 function checks(){
  let p=row();for(let [k,v] of [['machine',t('Профиль слайсера','Slicer preset')],['low','Min °C'],['high','Max °C'],['flow','Max mm³/s']])field(p,cfg,k,v);
  hint(t('Пустой профиль и нулевой расход отключают сравнение. Для проверки выберите файл в анализаторе. Проверка не блокирует печать.','Blank preset and zero flow disable comparison. Select a file in Analysis. Advisory only.'));
  button(row(),t('Проверить файл →','Inspect file →'),()=>go('analysis'))
 }
 const jobList=()=>d.jobs.slice().reverse();
 function pick(){
  let list=jobList();if(!list.length){hint(t('Включите паспорта в модулях и завершите печать.','Enable recording under Modules and finish a print.'));return}
  if(!list[show])show=0;
  let o={show};field(row(),o,'show',t('Цикл','Job'),list.map((v,i)=>[i,date(v.time)+' · '+v.file]),()=>{show=o.show;draw()});
  return list[show]
 }
 function plot(j){
  if(!j)return;
  title(t('Температуры · °C / с','Temperatures · °C / s'));graph(j.curve,[t('Сопло','Nozzle'),t('Стол','Bed'),t('Камера','Chamber'),'Eddy'])
 }
 function jobs(){
  let j=pick();if(!j)return;
  const cols=[t('Файл','File'),'s','kg','Tap','Δ Tap','Z','QGL',t('Оценка','Rating')];
  let cells=r=>[r.file,r.duration,r.kg,fmt(r.info.tap),fmt(r.info.spread),fmt(r.applied),r.info.drives?.length,r.rating];
  let o={i:Math.min(show+1,d.jobs.length-1)};
  const compare=()=>{let tr=body.querySelector('table').lastChild;tr.replaceChildren();for(let x of cells(jobList()[o.i]))el(tr,'td',x??'—')};
  field(row(),o,'i',t('Сравнить с','Compare with'),jobList().map((v,i)=>[i,date(v.time)+' · '+v.file]),compare);
  table(cols,[cells(j),cells(jobList()[o.i])]);
  hint([j.state,j.error,j.tip,j.material,j.plate,j.hot+' / '+j.target+' °C',t('Протирки','Wipes')+' '+(j.brush||0)].filter(Boolean).join(' · '));
  hint(t('Подготовка','Preparation')+' · '+(j.info.seconds??'—')+' s');
  plot(j);
  if(j.mesh?.length){title(t('Карта стола, мм','Mesh, mm'));table(j.mesh[0].map((_,i)=>i+1),j.mesh.map(r=>r.map(fmt)))}
  if(j.slow)hint(t('⚠ Прогрев дольше прогноза','⚠ Heating took longer than expected'));
  if(j.info.steps?.length>1){
   const times=j.info.steps;
   table([t('Этап','Stage'),'Δ s'],times.slice(0,-1).map(([time,label],i)=>[label,fmt(times[i+1][0]-time)]))
  }
  let a={id:j.id,note:j.note||'',rating:j.rating||5,delta:j.delta??+(j.liveZ!=null&&j.applied!=null?(j.liveZ-j.applied).toFixed(4):0),confirmed:!!j.confirmed};
  hint(t('Проверьте ручную добавку Z первого слоя. Предзаполнение по последнему измеренному смещению может включать другие изменения.','Verify the first-layer Z adjustment. The last observed offset can include other changes.'));
  let p=row();for(let [k,v] of [['rating','★ 1–5'],['note',t('Заметка','Note')],['delta','Δ Z mm'],['confirmed',t('Подтверждаю Δ Z','Confirm Δ Z')]])field(p,a,k,v,null,()=>{});
  button(p,t('Записать','Rate'),()=>send('RATE',a));
  button(p,'JSON ↓',()=>download('KPM-'+j.id+'.json',JSON.stringify(j,null,2)));
  images(j.id)
 }
 function drives(){
  let rows=d.jobs.filter(r=>r.level===0&&r.info.drives?.length);
  let j=rows.at(-1),q=j?.info.drives.at(-1);
  if(!j){hint(t('Нет измерений QGL','No QGL data'));return}
  title(t('Последняя итерация · вид сверху','Final iteration · top view'));
  let p=el(body,'div','','stBed');
  for(let i of [1,2,0,3])el(p,'strong','Z'+i+' · '+fmt(q[i])+' mm');
  hint(t('Типовая нумерация Voron. Сверьте с gantry_corners. Δ — размах коррекций приводов, не остаточная ошибка поверхности.','Standard Voron numbering. Verify gantry_corners. Δ is drive correction range, not residual surface error.'));
  graph(rows.map((j,i)=>[i+1,...[0,1,2,3].map(k=>j.info.drives[0][k])]),['Z0','Z1','Z2','Z3']);
  for(let k of Object.keys(j.info.drive_alert||{}))hint('⚠ Z'+k+' · '+j.info.drive_alert[k]+' mm · '+t('Проверьте ремень, привод и крепления','Inspect belt, drive and mounts'));
  table(['','°C','N','Δ 1','Δ N','Z0','Z1','Z2','Z3'],rows.reverse().map(j=>{let v=j.info.drives;return [date(j.time),j.info.qglTemp,v.length,fmt(diff(Object.values(v[0]))),fmt(diff(Object.values(v.at(-1)))),...[0,1,2,3].map(k=>fmt(v[0][k]))]}))
 }
 function layer(){
  let rows=d.jobs.filter(j=>Number.isFinite(j.info.tap));
  hint(t('Оценка ≥ 4, подтверждённая Δ Z, одинаковые сопло, пластина, датчик, материал, температура и точка Tap. Рекомендация от трёх печатей. Автоприменения нет.','Rating ≥ 4, confirmed Δ Z, matching tip, plate, probe, material, targets and Tap point. At least three prints. No automatic changes.'));
  let groups=new Map();
  for(let j of rows.filter(j=>j.confirmed&&j.rating>=4&&j.state==='complete'&&Number.isFinite(j.applied))){
   let k=[j.tip,j.plate,j.sensor,j.material,j.hot,j.target,j.info.tap_temp,j.info.tap_xy].join(' / ');
   if(!groups.has(k))groups.set(k,[]);groups.get(k).push(j.applied+j.delta)
  }
  for(let [k,v] of groups)if(v.length>=3){
   let z=mean(v);hint(k+' · N='+v.length+' · Δ='+fmt(diff(v))+' mm · '+(Math.abs(z)<=.15&&diff(v)<=.03?'Z ≈ '+fmt(z):t('Слишком большой разброс или Z','Check spread or Z')))
  }
  table(['',t('Сопло','Tip'),t('Пластина','Plate'),'s','°C','Bed','Chamber','Eddy','Tap','Z','Δ Z'],rows.reverse().map(j=>[date(j.time),j.tip,j.plate,j.ready,j.info.nozzle,j.info.bed,j.info.chamber,j.info.eddy,fmt(j.info.tap),fmt(j.applied),j.confirmed?j.delta:null]))
 }
 let alarm=0,alarmAt=0;
 function heat(){
  field(row(),cfg,'late',t('Отложить нагрев сопла до конца выдержки','Delay hotend heating until soak ends'));
  hint(t('Прогноз по похожим запускам. Вкладку оставьте открытой. В назначенное время потребуется подтверждение нагрева стола.','Estimated from similar starts. Keep tab open. Confirm bed heating when prompted.'));
  let p=row(),a={bed:d.jobs.at(-1)?.target||90,goal:0,at:''};
  field(p,a,'bed','Bed °C',null,()=>{});field(p,a,'goal','Chamber °C',null,()=>{});field(p,a,'at',t('Готовность','Ready by'),null,()=>{}).type='datetime-local';
  const median=v=>{v.sort((a,b)=>a-b);return (v[Math.floor(v.length/2)]+v[Math.ceil(v.length/2)-1])/2};
  let out=hint('');
  async function forecast(){
   let s=demo?{heater_bed:{temperature:22},'temperature_sensor Chamber':{temperature:22}}:(await request('/printer/objects/query?heater_bed&temperature_sensor%20Chamber')).status;
   let b=s.heater_bed.temperature,c=s['temperature_sensor Chamber']?.temperature;
   let rows=d.jobs.filter(j=>j.ready&&j.initial!=null&&j.target-j.initial>8&&Math.abs(j.target-a.bed)<=3&&Math.abs(b-j.initial)<=15&&j.chamberGoal===a.goal&&(!a.goal||c!=null&&j.ambient!=null&&Math.abs(j.ambient-c)<=5));
   if(!rows.length||b>=a.bed)throw Error(t('Нет сопоставимых прогревов','No comparable warm-ups'));
   let sec=Math.round(median(rows.map(j=>j.ready*(a.bed-b)/(j.target-j.initial))));
   let at=Date.parse(a.at)-sec*1000;
   out.textContent='N='+rows.length+' · '+b+' °C → '+a.bed+' °C ≈ '+sec+' s'+(at?' · '+new Date(at).toLocaleString():'');
   return at
  }
  button(p,t('Прогноз','Forecast'),forecast);
  button(p,t('Напомнить','Remind me'),async()=>{
   let when=await forecast(),bed=a.bed;
   if(demo||!(when>Date.now()&&when-Date.now()<86400000&&bed>0&&bed<live.machine.setup.bed_max))throw Error(t('Выберите время начала в ближайшие сутки и допустимую температуру','Select valid temperature and start within 24 hours'));
   clearTimeout(alarm);alarmAt=when;
   alarm=setTimeout(async()=>{
    alarmAt=0;
    if(Date.now()-when>60000||!confirm(t('Вы у принтера? Начать нагрев стола до ','At printer? Heat bed to ')+bed+' °C?'))return;
    try{if(Date.now()-when<120000)await request('/printer/gcode/script','KPM_STUDIO ACTION=HEAT BED='+bed)}catch(e){msg(e.message)}
   },when-Date.now());msg(new Date(when).toLocaleString())
  });
  button(p,t('Снять напоминание','Cancel reminder'),()=>{clearTimeout(alarm);alarmAt=0;msg('')});
  if(alarmAt)hint(new Date(alarmAt).toLocaleString());
  if(d.current)plot(d.current);
  plot(pick())
 }
 function plan(){
  hint(t('Перетащите выдержку до или после группы Homing + QGL. Зависимые шаги закреплены. Учитываются настройки основного профиля и материала.','Drag soak before or after Homing + leveling. Dependent stages are locked. Settings depend on the main and material profiles.'));
  let steps=[t('Прогрев стола','Heat bed'),'Homing + QGL / Z Tilt',t('Выдержка','Soak'),t('Предочистка','Pre-wipe'),'Tap','Bed Mesh',t('Рабочая температура','Print temperature'),t('Протирка','Wipe'),t('Стартовая линия','Prime line')];
  if(!cfg.after)[steps[1],steps[2]]=[steps[2],steps[1]];
  function flip(){cfg.after=!cfg.after;edit();draw()}
  steps.forEach((v,i)=>{
   let r=row();el(r,'span',(i+1)+' · '+v);
   if(i===1||i===2){
    if(i===(cfg.after?2:1)){r.draggable=true;r.ondragstart=e=>e.dataTransfer.setData('text/plain','soak');button(r,cfg.after?'↑':'↓',flip)}
    else{r.ondragover=e=>e.preventDefault();r.ondrop=e=>{e.preventDefault();if(e.dataTransfer.getData('text/plain')==='soak')flip()}}
   }
  });
  button(row(),'KPM Lab →',()=>go('health'))
 }
 // Images stay on this workstation. Never forward a Moonraker key to a webcam.
 let cam={url:'/webcam/?action=snapshot',auto:false},last='',lastPhase='',capturing=false;
 try{Object.assign(cam,JSON.parse(localStorage.getItem('kpm.camera')||'{}'))}catch{}
 function db(){
  return new Promise((ok,no)=>{let r=indexedDB.open('kpm.camera',1);r.onupgradeneeded=()=>r.result.createObjectStore('shots');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})
 }
 async function picture(){
  let u=new URL(cam.url,location.href);
  if(demo||u.origin!==location.origin||!/^https?:$/.test(u.protocol)||!/^\/(webcam\d*|camera\d*)\//.test(u.pathname))throw Error('/webcam/?action=snapshot');
  let r=await fetch(u,{redirect:'error',cache:'no-store',signal:AbortSignal.timeout(6000)});
  if(!r.ok||!/^image\/(jpeg|png|webp)/.test(r.headers.get('content-type')))throw Error('JPEG / PNG / WebP');
  let b=await createImageBitmap(await r.blob()),c=document.createElement('canvas');c.width=640;c.height=Math.round(640*b.height/b.width);
  if(c.height>1280)throw Error('Image size');
  c.getContext('2d').drawImage(b,0,0,c.width,c.height);b.close();return c
 }
 async function shoot(id,phase){
  let c=await picture(),s=await db(),tx=s.transaction('shots','readwrite'),o=tx.objectStore('shots');
  o.put(c.toDataURL('image/jpeg',.78),id+'.'+phase);
  let all=o.getAllKeys();all.onsuccess=()=>{for(let k of all.result.filter(v=>v!=='ref.empty').slice(0,-120))o.delete(k)};
  await new Promise((ok,no)=>{tx.oncomplete=ok;tx.onabort=()=>no(tx.error)});s.close()
 }
 async function images(id){
  if(!window.indexedDB)return;
  let p=row();
  try{
   let s=await db(),r=s.transaction('shots').objectStore('shots').openCursor();
   r.onsuccess=()=>{let x=r.result;if(!x)return;if(x.key.startsWith(id+'.')){let a=el(p,'div');el(a,'small',x.key.split('.').pop());el(a,'img').src=x.value}x.continue()};s.close()
  }catch(e){msg(e.message)}
 }
 function camera(){
  hint(t('Снимки хранятся в этом браузере, до 120 кадров. Нужны паспорта, открытая вкладка и адрес снимка на том же сервере. Первый слой определяется по current_layer.','Up to 120 frames in this browser. Requires recording, open tab and same-origin snapshot. Uses current_layer for layer one.'));
  let p=row(),save=()=>localStorage.setItem('kpm.camera',JSON.stringify(cam));
  field(p,cam,'url','Snapshot URL',null,save);
  field(p,cam,'auto',t('Автосъёмка','Auto capture'),null,save);
  let view=el(body,'div'),timer=0;
  let stream=async()=>{if(!open||tab!=='camera'||!view.isConnected)return;try{view.replaceChildren(await picture());timer=setTimeout(stream,1500)}catch(e){msg(e.message)}};
  let r=row();button(r,t('Просмотр','Live'),()=>{clearTimeout(timer);stream()});button(r,t('Стоп','Stop'),()=>{clearTimeout(timer);view.replaceChildren()});
  button(r,t('Запомнить пустой стол','Save empty bed'),async()=>{await shoot('ref','empty');draw()});
  button(r,t('Сравнить','Compare'),async()=>{
   let s=await db(),ref=await new Promise((ok,no)=>{let r=s.transaction('shots').objectStore('shots').get('ref.empty');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});s.close();
   if(!ref)throw Error('No reference');
   let c=await picture(),ctx=c.getContext('2d'),img=new Image();img.src=ref;await img.decode();
   let a=ctx.getImageData(0,0,c.width,c.height).data;ctx.drawImage(img,0,0,c.width,c.height);let b=ctx.getImageData(0,0,c.width,c.height).data,n=0;
   for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>135)n++;
   msg(t('Изменилось пикселей','Changed pixels')+' ≈ '+(400*n/a.length).toFixed(1)+'% · '+t('Проверьте стол визуально. Влияют свет и положение головы.','Inspect visually. Lighting and head position affect this.'))
  });images('ref')
 }
 function auto(j,hidden){
  if(demo||!cam.auto||capturing||hidden.includes('camera'))return;
  let id=j.id||last,phase=j.id?(j.phase==='prep'?'prep':j.phase==='print'&&j.layer===1?'layer':''):last?'end':'';
  if(!phase||!id||last===id&&lastPhase===phase)return;
  last=phase==='end'?'':id;lastPhase=phase;capturing=true;
  shoot(id,phase).catch(e=>msg(e.message)).finally(()=>capturing=false)
 }
 function keys(){
  hint(t('Сохраните профили, затем скачайте файл в config и подключите [include kpm_menu.cfg]. Выбор действует на следующий запуск. Пересоздайте меню после изменения списков.','Save profiles first. Put the file in config and add [include kpm_menu.cfg]. Selections apply once. Regenerate after list changes.'));
  let s='[menu __main __kpm]\ntype: list\nname: KPM\n';
  const add=(id,name,cmd,parent='__main __kpm')=>{s+='\n[menu '+parent+' __'+id+']\ntype: '+(cmd?'command':'list')+'\nname: '+name+'\n'+(cmd?'gcode:\n    '+cmd+'\n':'')};
  add('stage',"{printer.print_manager.workshop.stage}",'KPM_STATUS');
  add('eta',"'ETA %ds' % printer.print_manager.workshop.remaining".replace(/^(.+)$/,'{$1}'),'KPM_STATUS');
  add('mute','Mute','KPM_SOUND MUTE=1');add('skip','Skip next soak','KPM_SKIP_SOAK VALUE=1');
  for(let [key,items] of [['material',live?.catalog?.rows||['PLA','PETG','ABS']],['plate',live?.lab?.settings?.plates||[]],['nozzle',d.settings.tips]]){
   if(!items.length||key==='nozzle'&&!d.settings.automation)continue;
   add(key,key);
   ['Default',...items].forEach((a,i)=>add('item'+i,i+' '+String(a.name||a).replace(/[^a-zA-Z0-9 ._-]/g,'').slice(0,12),'KPM_STUDIO ACTION=SELECT '+key.toUpperCase()+'='+i,'__main __kpm __'+key))
  }
  add('manual','Manual');
  add('warm','Bed 60C?','KPM_STUDIO ACTION=HEAT BED=60','__main __kpm __manual');
  add('wipe','Wipe now?','KPM_STUDIO ACTION=WIPE','__main __kpm __manual');
  hint(t('Ручная очистка только с пустым столом и проверенной геометрией. Выполните homing заранее.','Manual wipe requires empty bed, verified geometry and homed axes.'));
  button(row(),'kpm_menu.cfg ↓',()=>download('kpm_menu.cfg',s));el(body,'pre',s)
 }
 function copies(){
  field(row(),cfg,'history',t('Копия перед изменением настроек','Back up before changes'));
  let p=row(),snapshot={settings:live?.settings,catalog:live?.catalog,studio:d.settings,machine:live?.machine};
  button(p,'JSON ↓',()=>download('KPM-transfer.json',JSON.stringify(snapshot,null,2)));
  let input=el(p,'input');input.type='file';input.accept='.json';let place=el(body,'div');
  input.onchange=async()=>{try{let f=input.files[0];if(!f||f.size>300000)throw Error('300 KB');review(JSON.parse(await f.text()))}catch(e){msg(e.message)}};
  function review(x){
   place.replaceChildren();
   let v=unpack(JSON.stringify(x)),old=live.settings;
   let changes=Object.keys(v).filter(k=>v[k]!==old[k]);
   el(place,'pre',changes.map(k=>k+'   '+old[k]+' → '+v[k]).join('\n')||'—');
   if(x.machine&&['lo','hi','kinematics','eddy_offset'].some(k=>JSON.stringify(x.machine[k])!==JSON.stringify(live.machine?.[k])))el(place,'p',t('⚠ Другая геометрия. Перенос координат заблокирован.','⚠ Different machine. Coordinate transfer blocked.'));
   for(let [label,keys] of [[t('Весь профиль','Main profile'),Object.keys(v)],[t('Геометрия','Geometry'),geoKeys],[t('Кроме геометрии','Except geometry'),Object.keys(v).filter(k=>!geoKeys.includes(k))],[t('Очистка','Cleaning'),['pattern','speed','cycles','clean_pct','clean2_pct','warm_pct','double','hotwipe']]]){
    button(place,label,()=>{
     let draft={...old};
     if(keys.some(k=>geoKeys.includes(k))&&x.machine&&['lo','hi','kinematics','eddy_offset'].some(k=>JSON.stringify(x.machine[k])!==JSON.stringify(live.machine?.[k])))throw Error('Geometry mismatch');
     for(let k of keys)draft[k]=v[k];
     stageSettings(unpack(JSON.stringify({settings:draft,catalog:keys.includes('material')?x.catalog:live.catalog})),label)
    })
   }
   if(x.studio)el(place,'pre',Object.keys(base).filter(k=>JSON.stringify(cfg[k])!==JSON.stringify(x.studio[k])).map(k=>'Studio · '+k+' → '+JSON.stringify(x.studio[k])).join('\n'));
   if(x.studio)button(place,'Studio',()=>{
    if(!Array.isArray(x.studio.tips)||!Array.isArray(x.studio.hidden)||!Array.isArray(x.studio.tasks)||!Array.isArray(x.studio.wipes)||!Object.keys(base).every(k=>Object.hasOwn(x.studio,k)))throw Error('Studio JSON');
    if(!['tips','tasks','wipes'].every(k=>x.studio[k].every(r=>typeof r?.name==='string'))||x.studio.hidden.includes('modules'))throw Error('Studio JSON');
    cfg=clone(x.studio);edit();draw()
   })
  }
  for(let b of d.backups.slice().reverse())button(p,date(b.time),()=>review(b))
 }
 function draw(){
  if(!open)return;
  tabs.replaceChildren();body.replaceChildren();actions.replaceChildren();
  if(cfg.hidden.includes(tab))tab='modules';
  for(let [k,v] of Object.entries(pages()))if(!cfg.hidden.includes(k)){
   let b=button(tabs,v,()=>{tab=k;draw()});b.setAttribute('aria-pressed',String(tab===k));b.classList.toggle('active',tab===k)
  }
  $('stTitle').textContent=pages()[tab];
  if(!cfg.automation&&['plan','heat','tips','wipes'].includes(tab))hint(t('Сценарии Studio выключены в модулях.','Studio automation is disabled in Modules.'));
  ({modules,jobs,heat,drives,layer,tips,wipes,care,checks,plan,camera,keys,copies})[tab]();
  button(actions,t('Сохранить Studio','Save Studio'),()=>send('SAVE',cfg)).className='primary';
  button(actions,t('Обновить','Reload'),()=>{if(!changed||confirm(t('Отменить правки Studio?','Discard Studio edits?'))){changed=false;reload()}})
 }
 return {page(id){open=id==='studio';if(open){draw();reload()}},lang:draw,
 audit:()=>studioAudit(live?.workshop?.settings||d.settings,live?.machine||{},t),
 sync(){
  if(!online)return;
  if(demo&&!open&&!changed)try{let stored=JSON.parse(localStorage.getItem(store));if(stored){d=stored;cfg=clone(d.settings)}}catch{}
  let w=live?.workshop,hidden=(w?.settings||d.settings).hidden;
  for(let b of document.querySelectorAll('[data-tab]')){
   if(b.dataset.tab==='studio')b.hidden=!demo&&!w;
   else if(hidden.includes(b.dataset.tab)){b.dataset.stOff='1';b.hidden=true}
   else if(b.dataset.stOff){delete b.dataset.stOff;b.hidden=false;eddyPanel?.visibility()}
  }
  if(w){
   let j=w.current;auto(j,hidden);
   if(w.due?.length)$('stDue').textContent='⚠ '+w.due.join(' · ');else $('stDue').textContent='';
   $('stDue').hidden=!w.due?.length||hidden.includes('care');

   $('stState').textContent=j.slow?t('⚠ Медленный прогрев','⚠ Slow heating'):w.remaining?'≈ '+w.remaining+' s':w.tip?.apply&&live.settings.tap&&!live.lab?.pinned?'Z '+w.tip.trim:'';
   if(open&&!changed&&!sending&&(w.rev!==d.rev||w.seq!==d.seq&&['drives','heat','layer'].includes(tab)))reload()
  }
 }}
}
