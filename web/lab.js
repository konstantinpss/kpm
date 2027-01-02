if(typeof document.createElementNS==='function')labPanel=(()=>{
 const initial=/*DEFAULTS*/{},root=$('labBody'),nav=$('labNav'),actions=$('labActions');
 let tab=0,p,rev=-1,changed=false,working=false,data={maps:[],refs:{},tests:[]},seq=-1,loadingLab=false,refresh=()=>{},timer;
 const tr=(ru,en)=>language==='en'?en:ru,clone=o=>JSON.parse(JSON.stringify(o)),msg=s=>$('labMessage').textContent=s;
 function el(parent,tag,text='',cls=''){let e=document.createElement(tag);e.className=cls;e.textContent=text;parent.append(e);return e}
 const row=(parent=root)=>el(parent,'div','','labrow'),note=(s,w=false)=>el(root,'p',s,w?'labwarn':''),title=s=>el(root,'h3',s);
 function btn(parent,s,fn){let e=el(parent,'button',s);e.type='button';e.onclick=fn;return e}
 function touch(){changed=true;lockLab()}
 function field(r,s,o,k,options=null,cb=touch){
  let l=el(r,'label',s),v=o[k],e=el(l,options?'select':'input');
  if(typeof v==='boolean')l.classList.add('checkField');
  if(options){for(let [id,name] of options)e.add(new Option(name,id));e.value=v}
  else if(typeof v==='boolean'){e.type='checkbox';e.checked=v}
  else{e.type=typeof v==='number'?'number':'text';e.step='any';e.value=v}
  e.oninput=()=>{o[k]=e.type==='checkbox'?e.checked:typeof v==='number'?(options?+e.value:e.valueAsNumber):e.value;cb()};
  return e
 }
 function list(key,max,add,blank,fields){
  let a=p[key];a.forEach((v,i)=>{
   let r=row();el(r,'b',String(i+1));fields(r,v,i);
   btn(r,'↑',()=>{if(i){a.splice(i-1,0,...a.splice(i,1));touch();draw()}}).disabled=!i;
   btn(r,'×',()=>{a.splice(i,1);touch();draw()}).title=tr('Удалить','Remove')
  });
  if(a.length<max)btn(row(),'+ '+add,()=>{a.push(clone(blank));touch();draw()})
 }
 function lockLab(){
  const blocked=working||!online||busy||live?.active||live?.lab?.cooling||(!demo&&!live?.lab);
  for(let b of $('health').querySelectorAll('[data-lab-op]'))b.disabled=!!(blocked||demo||changed||dirty);
  if($('labStop'))$('labStop').disabled=demo||!live?.lab?.cooling;
  if($('labSave'))$('labSave').disabled=!!(blocked||!changed||(!demo&&rev!==live?.lab?.rev));
  $('labState').textContent=[demo?'DEMO':'',changed?tr('Есть изменения','Unsaved'):'',live?.lab?.fault,live?.lab?.last,live?.lab?.cooling?tr('Охлаждение','Cooling'):'',!demo&&!live?.lab?'KPM ≥ 0.15.0':''].filter(Boolean).join(' · ')
 }
 async function command(s){
  if(working&&s!=='STOP')return;
  working=true;lockLab();msg(tr('Выполняется…','Working…'));
  try{
   if(/^(EXPAND|BACKLASH)/.test(s))s+=' REV='+rev+' MAIN='+live.revision;
   if(!demo)await request('/printer/gcode/script','KPM_LAB ACTION='+s,1200000);
   if(s.startsWith('SAVE')){
    if(demo)localStorage.setItem('kpm.lab',JSON.stringify(p));
    changed=false;rev=-1
   }
   seq=-1;await sync();msg(tr('Готово','Done'))
  }catch(e){msg(e.message)}finally{working=false;lockLab()}
 }
 function saveLab(){
  const pinned=plateState().pinned;
  if(pinned&&!p.plates.some(v=>v.id===pinned))return msg(tr('Перед удалением или сменой ID активной пластины выберите «Авто» в разделе «Печать».','Select Auto in Print before deleting or renaming the active plate ID.'));
  if(p.plates.some(x=>x.temp>180&&x.tap)&&!confirm(tr('Tap выше 180 °C может повредить PEI. Продолжить?','Tap above 180 °C may damage PEI. Continue?')))return;
  if((p.shutdown||p.apply||p.stable||p.verify||Object.keys(p.hooks).length)&&!confirm(tr('Активные опции могут изменить движения, Z, нагрев или выключить систему после печати. Сохранить?','Options can affect motion, Z, heaters or shut down the host after printing. Save?')))return;
  if(JSON.stringify(p).match(/[:,\[]null[,}\]]/))return msg(tr('Заполните числовые поля','Fill in numeric fields'));
  const hex=[...new TextEncoder().encode(JSON.stringify(p))].map(x=>x.toString(16).padStart(2,'0')).join('');
  command('SAVE REV='+rev+' DATA='+hex)
 }
 function op(r,s,fn){let b=btn(r,s,fn);b.dataset.labOp='1';return b}
 const date=x=>new Date(x*1000).toLocaleString(language==='ru'?'ru-RU':'en-GB');
 function graph(series){
  let c=el(root,'canvas');c.width=760;c.height=200;
  return function paint(lines=series){
   let g=c.getContext('2d'),v=lines.flat().filter(Number.isFinite);g.clearRect(0,0,760,200);
   if(!v.length)return;
   let a=Math.min(...v),b=Math.max(...v),d=b-a||.001;
   g.font='14px system-ui';g.fillStyle='#849ab0';
   for(let i=0;i<5;i++){g.fillText((a+d*i/4).toFixed(4),4,180-i*40);g.fillRect(76,174-i*40,675,1)}
   lines.forEach((line,j)=>{g.beginPath();g.strokeStyle=ink[(1+j)%5];g.lineWidth=2;
    line.forEach((v,i)=>{if(Number.isFinite(v)){let x=80+i*665/Math.max(1,line.length-1),y=174-160*(v-a)/d;g.lineTo(x,y);g.fillStyle=g.strokeStyle;g.fillRect(x-3,y-3,6,6)}});g.stroke()})
  }
 }
 /*MECHANICS*/
 function health(){
  const st=live.stats||{},runs=(st.runs||[]).slice(-20),last=runs.at(-1)||{};
  title(tr('Здоровье принтера','Printer health'));
  btn(row(),tr('Паспорт механики →','Mechanical history →'),()=>{tab=8;draw()});
  note(tr('Щётка · проходы ','Brush · passes ')+(st.brush||0)+' / '+live.settings.brush_limit+' · '+((st.mm||0)/1000).toFixed(2)+' m · '+tr('Фильтр ','Filter ')+(st.hours||0).toFixed(1)+' h');
  title(tr('Первая коррекция приводов за запуск, мм','First drive adjustments per run, mm'));
  const keys=[...new Set(runs.flatMap(v=>Object.keys(v.drives?.[0]||{})))];
  if(keys.length){let r=row();keys.forEach((k,i)=>el(r,'b','Z'+k+' '+(last.drives?.[0]?.[k]??'—')).style.color=ink[(1+i)%5]);graph(keys.map(k=>runs.map(v=>v.drives?.[0]?.[k])))()}
  else note(tr('Нет данных QGL / Z Tilt. Включите историю и выполните выравнивание через KPM.','No QGL / Z Tilt data. Enable history and run leveling through KPM.'));
  if(last.drive_alert)note(tr('Отклонение от медианы ','Deviation from median ')+JSON.stringify(last.drive_alert),true);
  title(tr('Разброс Tap по запускам, мм','Tap range per run, mm'));graph([runs.map(v=>v.spread)])();
  title(tr('Интеллектуальный прогрев','Smart warm-up'));
  let r=row();
  field(r,tr('Измерять Eddy после выравнивания','Probe with Eddy after leveling'),p,'stable');
  field(r,tr('Окно, с','Window, s'),p,'window');
  field(r,tr('Допуск размаха, мм','Max range, mm'),p,'limit');
  if('rate_limit' in p)field(r,tr('Допуск дрейфа, мкм/мин','Max drift, µm/min'),p,'rate_limit');
  field(r,tr('Таймаут, мин','Timeout, min'),p,'timeout');
  note(tr('Eddy измеряет одну опорную точку без касания. За полное окно размах и модуль скорости дрейфа должны уложиться в допуски, а стол к концу проверки — в ±2 °C от цели. Ноль отключает проверку скорости.','Eddy measures one reference point without contact. Range and absolute drift must pass over a full window with the bed within ±2 °C at decision time. Zero disables the rate check.'));
  let chart=el(root,'div');refresh=()=>renderWarmup(chart,live.lab);
  title(tr('Подход с четырёх направлений','Four-direction test'));
  note(tr('Пустой стол, G28, QGL, BED_MESH_CLEAR, смещения 0. Измеряется разница Z после подхода с ±5 мм. Это косвенная проверка повторяемости, люфт XY по ней определить нельзя.','Empty bed, G28, leveling, BED_MESH_CLEAR, zero offsets. Compare Z after ±5 mm approaches. This cannot quantify XY backlash.'));
  op(row(),tr('Проверить подход','Test approaches'),()=>confirm(tr('Запустить перемещения и 8 измерений Eddy?','Start motion and 8 Eddy measurements?'))&&command('BACKLASH'));
  el(root,'pre',data.tests.filter(v=>v.kind==='BACKLASH').slice(-6).map(v=>date(v.time)+'   ΔX→Z '+(v.values[1]-v.values[0]).toFixed(5)+'   ΔY→Z '+(v.values[3]-v.values[2]).toFixed(5)).join('\n'))
 }
 function maps(){
  title(tr('Архив карт · 20 запусков','Mesh archive · 20 runs'));
  let r=row();field(r,tr('Уплотнять адаптивную сетку','Refine adaptive grid'),p,'dense');field(r,tr('Перепроверять выброс Eddy','Recheck Eddy spikes'),p,'verify');field(r,tr('Порог, мм','Threshold, mm'),p,'alert');
  note(tr('При превышении порога перепада шаг следующей адаптивной сетки уменьшается на 35% в заданных пределах. Выброс проверяется тремя замерами и повторным сканированием.','Over the span threshold, reduce the next adaptive pitch by 35% within limits. Check a spike with three probes and a new scan.'));
  let all=data.maps.slice().reverse();if(!all.length)return note(tr('После сканирования с включённой историей здесь появится карта.','Enable history and run a scan to see maps.'));
  let opt={map:all[0].id,base:'',d:true},fmt=v=>[v.id,(v.plate||'—')+' · '+date(v.time)+' · '+v.bed+' °C'];
  r=row();field(r,tr('Карта','Mesh'),opt,'map',all.map(fmt),()=>{opt.base='';choicesLab()});
  let sel=field(r,tr('Сравнить','Compare'),opt,'base',[],()=>plot());field(r,'3D',opt,'d',null,()=>plot());
  let info=note(''),c=el(root,'canvas'),g=c.getContext('2d'),rot=-.48;
  c.width=760;c.height=460;let current;
  function choicesLab(){
   current=all.find(v=>v.id===opt.map);let base=data.refs[current.plate];
   sel.replaceChildren(new Option(tr('Высоты','Heights'),''));
   if(base)sel.add(new Option(tr('Эталон','Reference'),'ref'));
   for(let v of all.filter(v=>v.plate===current.plate&&v!==current)){let [id,name]=fmt(v);sel.add(new Option(name,id))}
   plot()
  }
  function at(m,x,y){
   let [a,b,u,v]=m.bounds,h=m.grid,l=h[0].length-1,n=h.length-1;
   if(x<a||y<b||x>u||y>v)return null;
   let i=(x-a)*l/(u-a),j=(y-b)*n/(v-b),s=Math.min(l-1,Math.floor(i)),t=Math.min(n-1,Math.floor(j)),f=k=>h[k][s]*(1-i+s)+h[k][s+1]*(i-s);
   return f(t)*(1-j+t)+f(t+1)*(j-t)
  }
  function plot(){
   let m=current,base=opt.base==='ref'?data.refs[m.plate]:all.find(v=>v.id===opt.base),[a,b,u,v]=m.bounds;
   let h=m.grid.map((r,j)=>r.map((z,i)=>{let old=base?at(base,a+(u-a)*i/(r.length-1),b+(v-b)*j/(m.grid.length-1)):0;return old===null?null:z-old}));
   let vals=h.flat().filter(Number.isFinite),lo=Math.min(...vals),hi=Math.max(...vals),range=Math.max(.001,Math.abs(lo),Math.abs(hi));
   g.clearRect(0,0,760,460);
   info.textContent=vals.length?(base?'ΔZ':'Z')+'   '+lo.toFixed(4)+' … '+hi.toFixed(4)+' mm   ·   XY '+m.bounds.join(' / ')+'\n'+tr('Уклон X / Y ','Slope X / Y ')+m.tilt.join(' / ')+' mm/100 mm · Eddy '+m.eddy+' °C · Tap '+(m.tap??'—'):tr('Нет пересечения','No overlap');
   let q=opt.d?rot:0,patches=[];
   function pt(i,j,z){
    let x=(i/(h[0].length-1)-.5)*(u-a),y=(j/(h.length-1)-.5)*(v-b),k=(opt.d?445:410)/Math.max(u-a,v-b),depth=(x*Math.sin(q)+y*Math.cos(q))*k;
    return [380+(x*Math.cos(q)-y*Math.sin(q))*k,228-depth*(opt.d?.44:1)-(opt.d?z*74/range:0),depth]
   }
   for(let j=1;j<h.length;j++)for(let i=1;i<h[0].length;i++){
    let corners=[[i-1,j-1],[i,j-1],[i,j],[i-1,j]],z=corners.map(([x,y])=>h[y][x]);
    if(z.includes(null))continue;patches.push([corners.map(([x,y],k)=>pt(x,y,z[k])),z.reduce((a,b)=>a+b)/4])
   }
   patches.sort((a,b)=>b[0][0][2]-a[0][0][2]);
   for(let [points,z] of patches){g.beginPath();for(let [x,y] of points)g.lineTo(x,y);g.closePath();g.fillStyle='hsl('+(114-110*z/range)+' 66% 52%)';g.fill();g.strokeStyle='#14293955';g.stroke()}
  }
  c.onpointerdown=e=>c.setPointerCapture(e.pointerId);c.onpointermove=e=>{if(c.hasPointerCapture(e.pointerId)){rot+=e.movementX*.01;plot()}};
  choicesLab();note(tr('Синий ниже · зелёный около нуля · красный выше. Потяните для вращения. Разность по общей области включает сдвиг нуля.','Blue low · green near zero · red high. Drag to rotate. Differences include datum shifts within the overlap.'));
  op(row(),tr('Сделать эталоном пластины','Set plate reference'),()=>confirm(tr('Заменить эталон?','Replace reference?'))&&command('REF ID='+current.id));
  title(tr('Уклон по запускам · X оранжевый, Y фиолетовый','Slope history · X orange, Y purple'));
  graph([0,1].map(i=>data.maps.map(v=>v.tilt[i])))()
 }
 function plates(){
  title(tr('Профили пластин','Build plates'));
  const pin=plateState().pinned;
  note(pin?tr('В разделе «Печать» закреплена пластина ','Print has a pinned plate ')+pin:tr('В режиме «Авто» этот профиль используется, если нет выбора в файле или Studio.','Auto uses this default if neither the file nor Studio selects a plate.'));
  btn(row(),tr('К выбору пластины','Select in Print'),()=>go('printing'));
  let pick=field(row(),tr('По умолчанию','Default'),p,'plate',[['—','—']],touch);
  function options(){pick.replaceChildren(new Option(tr('Основные настройки','Main settings'),''));for(let v of p.plates)pick.add(new Option(v.id+' · '+v.name,v.id));pick.value=p.plate}
  options();note(tr('ID латиницей, например PEI. В PRINT_START можно передать PLATE=PEI. Поправка заменяет базовую. Если Tap запрещён, отключите его в основных настройках. Без Tap поправка не применяется.','Use IDs such as PEI. PRINT_START accepts PLATE=PEI. The profile replaces the base trim. Disable Tap in main settings when forbidden. No trim is applied without Tap.'));
  list('plates',12,tr('Пластина','Plate'),{id:'P'+(p.plates.length+1),name:'PEI',tap:false,max:100,temp:150,trim:0},(r,v)=>{
   for(let [k,s] of [['id','ID'],['name',tr('Название','Name')],['max',tr('Стол ≤ °C','Bed ≤ °C')],['tap',tr('Разрешить Tap','Allow Tap')],['temp','Tap °C'],['trim','Z mm']])field(r,s,v,k,null,()=>{touch();options()})
  })
 }
 let planText='150, 170, 180';
 function expansion(){
  title(tr('Мастер температурной поправки Z','Temperature correction wizard'));
  note(tr('1. Пустая тестовая пластина, выгруженный пластик, чистое сопло. Прогрейте стол, выполните G28, QGL и BED_MESH_CLEAR. Проверьте маршрут к корзине, нулевые смещения и калибровку Tap.','1. Empty test plate, unloaded filament and clean nozzle. Heat the bed, run G28, leveling and BED_MESH_CLEAR. Check the bucket path, zero offsets and Tap calibration.'));
  note(tr('2. Каждая точка запускается вручную. Нагрев над корзиной, три касания, отключение нагрева сопла. Выше 180 °C есть риск повредить PEI.','2. Start each point separately. Heat over bucket, tap three times, turn off nozzle heat. Above 180 °C risks PEI damage.'),true);
  let r=row(),v={temps:planText};
  field(r,tr('План, °C','Plan, °C'),v,'temps',null,plan);let targets=row();
  function plan(){
   planText=v.temps;targets.replaceChildren();for(let t of new Set(v.temps.split(/[, ]+/).map(Number).filter(x=>Number.isInteger(x)&&x>=110&&x<=260).slice(0,12))){
    op(targets,t+' °C',()=>{if(confirm(tr('Начать нагрев и Tap? ','Start heating and Tap? ')+t+' °C')&&(t<=180||confirm(tr('Возможно повреждение PEI. Продолжить?','PEI damage possible. Continue?'))))command('EXPAND HOT='+t+' HOT_OK=1')})
   }lockLab()
  }plan();
  let tests=data.tests.filter(v=>v.kind==='EXPAND'&&v.plate===(plateState().pinned||p.plate)).reverse().slice(0,12);
  for(let t of tests){let r=row();el(r,'span',date(t.time)+' · '+t.temp+' °C · Z '+t.z.toFixed(5)+' · Δ '+(Math.max(...t.values)-Math.min(...t.values)).toFixed(5));
   btn(r,tr('В таблицу','Use point'),()=>{p.curve=p.curve.filter(v=>v[0]!==t.temp);p.curve.push([t.temp,+t.z.toFixed(6)]);p.curve.sort((a,b)=>a[0]-b[0]);touch();draw()})}
  note(tr('3. Перенесите точки одной серии в таблицу. Проверяйте знак по первому слою. Общая кривая добавляет Z(печать) − Z(Tap) к поправке. За пределами таблицы запуск блокируется.','3. Use points from one session. Check the sign on a first layer. Global curve adds Z(print) − Z(Tap) to trim. Out-of-range starts are blocked.'));
  list('curve',12,tr('Точка','Point'),[150,0],(r,a)=>{field(r,'°C',a,0,null,()=>{touch();plot()});field(r,'Z mm',a,1,null,()=>{touch();plot()})});
  const label=note(''),paint=graph([]);function plot(){label.textContent=p.curve.map(v=>v[0]+' °C').join(' → ');paint([p.curve.map(v=>v[1])])}plot();
  field(row(),tr('Применять общую кривую · только Eddy Tap','Apply global curve · Eddy Tap only'),p,'apply')
 }
 function flow(){
  title(tr('Последовательность подготовки','Preparation sequence'));
  note(tr('Порядок обязательных этапов фиксирован. Вставляйте только проверенные сигнальные макросы KPM_HOOK_* без движения, нагрева, ожидания и изменения координат. KPM не может проверить их содержимое.','Required steps are fixed. Insert trusted KPM_HOOK_* signals only, without motion, heat, waits or coordinate changes. KPM cannot verify their contents.'),true);
  let toggles=row();
  for(let [key,s] of [['double',tr('Двойная очистка','Double wipe')],['tap','Tap'],['adaptive',tr('Адаптивная карта','Adaptive mesh')],['hotwipe',tr('Горячая очистка','Hot wipe')],['finish',tr('Финишная очистка','End wipe')]]){
   let src=$(key),v={on:src.checked};
   let control=field(toggles,s,v,'on',null,()=>{src.click();draw()});
   control.disabled=src.disabled||busy||live.active
  }
  note(tr('Переключатели этапов меняют основную форму. Сохраните её основной кнопкой. Слоты макросов сохраняются в KPM Lab.','Stage switches edit the main form. Save them with the main Save button. Macro slots are saved in KPM Lab.'));
  let macros=[...new Set([...(live.lab?.caps?.hooks||[]),...Object.values(p.hooks)])];
  for(let [name,key,link] of [
   [tr('Прогрев','Warm up'),'before_home','prep'],['G28 → QGL / Z Tilt','after_level','machine'],
   [tr('Стабильность Z → предочистка','Z stability → pre-wipe'),'after_wipe','prep'],
   [tr('Ноль → карта','Zero → mesh'),'after_mesh','prep'],[tr('Нагрев → очистка → Z','Heat → wipe → Z'),'before_line','printing'],
   [tr('Продувочная линия → печать','Prime line → print'),'','printing']]){
   let r=row();btn(r,name+' ↗',()=>go(link));
   if(key){let f=field(r,'↓',p.hooks,key,[['','—'],...macros.map(v=>[v,v])],()=>{if(!p.hooks[key])delete p.hooks[key];touch()});f.value=p.hooks[key]||''}
  }
 }
 function finish(){
  title(tr('Ретракт · сумма до 3 мм','Retraction · up to 3 mm total'));
  note(tr('Пустой список использует основные настройки. Ретракт выполняется и без очистки.','Empty lists use the main settings. Retraction also runs without wiping.'));
  list('retracts',5,tr('Шаг','Step'),[1,25,0],(r,a)=>['mm','mm/s','ms'].forEach((s,i)=>field(r,s,a,i)));
  title(tr('Этапы очистки после печати','End wipes'));
  note(tr('Включите очистку в «Завершении печати». Первая температура 0 означает текущую уставку. Далее только охлаждение до 110 °C или выше.','Enable end cleaning in the main settings. First temperature 0 uses the current target. Then cool only, down to 110 °C or above.'));
  list('stages',5,tr('Проход','Wipe'),[p.stages.length?150:0,0,20,4],(r,a)=>{
   field(r,'°C',a,0);field(r,tr('Рисунок','Pattern'),a,1,['Zigzag',tr('Линия','Line'),tr('Круг','Circle'),tr('Волна','Wave')].map((s,i)=>[i,s]));field(r,'mm/s',a,2);field(r,tr('Циклы','Cycles'),a,3)
  });
  title(tr('Охлаждение и выключение','Cooling and shutdown'));
  let r=row();for(let [k,s] of [['cool',tr('Контроль охлаждения','Monitor cooling')],['bed',tr('Стол °C','Bed °C')],['hot',tr('Сопло °C','Nozzle °C')],['post',tr('Минимум, мин','Minimum, min')],['exhaust','Exhaust %'],['shutdown','QUIET_SHUTDOWN']])field(r,s,p,k);
  note(tr('Только после завершения файла. Вытяжка при заданном проценте заменяет штатную постфильтрацию до выполнения обоих условий температуры и времени. Выключение вызывает ваш макрос.','Only after file completion. A nonzero exhaust replaces normal post-filtering until both temperature and time conditions are met. Shutdown calls your macro.'));
  btn(row(),tr('Отменить ожидание KPM','Cancel KPM wait'),()=>command('STOP')).id='labStop'
 }
 function simulation(pSettings=p){simulationInner(pSettings)}
 function simulationInner(pSettings){
  title(tr('Маршрут XY без движения принтера','XY preview without printer motion'));
  btn(row(),tr('Выбрать G-код в анализаторе','Choose G-code in analyzer'),()=>go('analysis'));
  let h=live.machine||{},p0={...live.settings,...draftGeometry()},n=k=>readField(k),b=result?.bounds;
  if(result&&result.snapshot!==JSON.stringify(shape()))return note(tr('Геометрия изменилась. Повторите анализ.','Geometry changed. Analyze again.'),true);
  if(!b)return note(tr('Сначала проанализируйте файл.','Analyze a file first.'));
  let f=frame(p0),{mesh,stripe,ref}=estimate(b,result.first||b,n),path=[],p=p0;
  let add=(s,v)=>{if(v?.slice(0,2).every(Number.isFinite))path.push([s,v.slice(0,2)])};
  let wipes=live.stats?.brush||0;
  function clean(mode,count,local=false,wipe=true){
   let x=p.waypoint_x,y=p.waypoint_y,[a,c]=path.at(-1)[1];
   if(!local)for(let v of [[[x,c],[x,p.by]],[[a,y],[p.bx,y]],[],[[x,y]]][p.approach])add('↗',v);
   add(tr('Корзина','Bucket'),[p.bx,p.by]);if(!wipe)return;
   let vert=p.side>=2,l=vert?p.front:p.left,u=vert?p.back:p.right,t=vert?p.right:p.back,d=t-(vert?p.left:p.front);
   let points=brushPoints(mode,count,u-l-p.margin*2,d).map(([x,y])=>{let v=[l+x+p.margin,p.alternate?t-d+(wipes%3)*d/4+(d-y)/2:t-y];return vert?v.reverse():v});
   if(p.alternate&&wipes%2)points.reverse();wipes++;for(let v of points)add(tr('Щётка','Brush'),v)
  }
  add('G28',live.lab?.caps?.home||[p.ref_x,p.ref_y]);if(!n('level'))for(let v of live.lab?.caps?.qgl||[])add('QGL',v);
  if(n('double')){clean(n('pattern'),n('cycles'));clean(n('pattern'),n('cycles'),true)}
  if(n('tap'))add('Tap',ref||[p.ref_x,p.ref_y]);
  if(mesh){
   let [x,y,a,c,,rows=h.grid?.[1]||5]=mesh,[dx,dy]=h.eddy_offset||[0,0];
   for(let j=0;j<rows;j++)for(let X of j%2?[a,x]:[x,a])add('Mesh',[X-dx,y+(c-y)*j/(rows-1)-dy])
  }
  clean(n('pattern'),n('cycles'),false,n('hotwipe'));
  if(stripe){add('Prime',stripe);add('Prime',stripe.slice(2))}
  add(tr('Начало','Start'),result.first);let split=path.length;add('PRINT_END',result.last);
  if(n('finish')&&result.ok&&result.last)for(let [i,v] of (pSettings.stages.length?pSettings.stages:[[0,n('pattern'),n('speed'),n('cycles')],[0,n('pattern'),n('speed'),n('cycles')]]).entries())clean(v[1],v[3],!!i);
  note(tr('Схема по полям формы. Синяя рамка — габарит детали. Траектория печати, Z и пользовательские макросы не моделируются.','Form-based schematic. Blue box shows model bounds. Print toolpath, Z and custom macros are omitted.'));
  if(!result.ok)note(translate(result.reason||'—'),true);
  let svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox',f.view);root.append(svg);
  let t=note(''),r=row(),play=btn(r,'▶ / Ⅱ',()=>{if(timer){clearInterval(timer);timer=null}else{if(+slider.value>=path.length-1)slider.value=0;timer=setInterval(()=>{slider.value=+slider.value+.25;paint();if(+slider.value>=path.length-1){clearInterval(timer);timer=null}},45)}}),slider=el(r,'input');
  slider.type='range';slider.min=0;slider.max=path.length-1;slider.step=.25;slider.value=0;slider.oninput=paint;
  function paint(){
   let i=Math.floor(+slider.value),[s,a]=path[i],end=path[i+1]?.[1]||a,[x,y]=a.map((v,j)=>v+(end[j]-v)*(i+1===split?0:+slider.value-i));
   let distance=Math.hypot(Math.max(0,b[0]-x-p.head_r,x-p.head_l-b[2]),Math.max(0,b[1]-y-p.head_rear,y-p.head_f-b[3]));
   t.textContent=s+' · X '+x.toFixed(1)+' Y '+y.toFixed(1)+' · '+tr('До габарита XY ','XY separation ')+distance.toFixed(1)+' mm';
   svg.innerHTML=rectangle(work(p),ink[0])+rectangle(b,ink[4])+rectangle([p.left,p.front,p.right,p.back],ink[1])+rectangle(p.side<2?[p.bmin,p.by-1,p.bmax,p.by+1]:[p.bx-1,p.bmin,p.bx+1,p.bmax],ink[3])+pathXY(path.slice(0,split).map(v=>v[1]),ink[3])+pathXY(path.slice(split).map(v=>v[1]),ink[2])+headAt(p,f,[x,y])
  }paint()
 }
 function diagnostics(){
  title(tr('Проверка конфигурации','Configuration review'));
  let lab=live.lab||{},c=lab.caps||{},m=live.machine||{};
  note('KPM '+live.version+' · '+(m.kinematics||'—')+' · '+(m.hi||[]).join(' × ')+'\n'+tr('Проверить макросы ','Review macros ')+(c.review?.join(', ')||'—')+'\nQUIET_SHUTDOWN '+(c.shutdown?'✓':'—'));
  let info=live.cycle||{};
  if(info.tap_xy)note('Tap XY '+info.tap_xy.join(' / ')+' → '+(info.tap_actual_xy||info.tap_xy).join(' / '));
  if(info.bump)note(tr('Осмотрите пластину · X, Y, ΔZ ','Check surface · X, Y, ΔZ ')+info.bump.join(' / '),true);
  if(live.last||info.error){
   let s=live.last||info.error;note(s,true);
   const tips=[[/spike|карт/i,tr('Осмотрите пластину и сравните с эталоном.','Inspect the plate and compare it with the reference.')],[/lift|разброс|unstable/i,tr('Проверьте чистоту сопла и повторяемость на прогретом столе.','Check nozzle cleanliness and repeatability on a warm bed.')],[/temperature outside/i,tr('Проверьте диапазон кривой и температуры Tap и печати.','Check curve limits and both temperatures.')],[/plate/i,tr('Проверьте ID, допуск Tap и предел нагрева пластины.','Check plate ID, Tap permission and bed limit.')]];
   let tip=tips.find(([re])=>re.test(s));if(tip)note(tip[1])
  }
  note(tr('Проверьте фактический XY Tap, высоту возврата Z5 и нулевые смещения при ошибке привязки. Отчёт исключает текст ошибок, конфиги, имена файлов и параметры команд.','For datum errors check actual Tap XY, Z5 return and offsets. Reports omit raw errors, configuration files, filenames and command arguments.'));
  el(root,'pre',(info.steps||[]).map(([t,s])=>t+' s   '+translate(s)).join('\n'));
  let pre=el(root,'pre');refresh=()=>pre.textContent=(live.lab?.trace||[]).slice().reverse().map(([t,d,v])=>date(t)+'    '+d+' s   '+v.join(' ')).join('\n');
  btn(row(),tr('Скачать отчёт JSON','Download JSON report'),async()=>{
   let version='—';if(!demo)try{version=(await request('/printer/info')).software_version}catch{}
   let report={version:live.version,klipper:version,dimensions:m.hi,region:m.region,eddy:m.eddy_offset,review:c.review,
    cycle:Object.fromEntries(['tap','tap_xy','tap_actual_xy','spread','offset','scans','span','spike','drives','hot','target','tap_temp','stable_span','stable_rate','stable_seconds','bump','spot','ok'].map(k=>[k,info[k]])),
    trace:(data.trace||lab.trace||[]).map(([t,d,v])=>[t,d,v.map(k=>/^(G\d+|M\d+|PROBE|BED_MESH_CLEAR|BED_MESH_CALIBRATE|SET_GCODE_OFFSET|QUAD_GANTRY_LEVEL|SET_KINEMATIC_POSITION)$/.test(k)?k:'…')])};
   let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));a.download='KPM-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
  })
 }
 function draw(){
  clearInterval(timer);timer=null;refresh=()=>{};nav.replaceChildren();root.replaceChildren();actions.replaceChildren();
  let names=tr(['Здоровье','Карты','Пластины','Поправка Z','Подготовка','Завершение','Симуляция','Диагностика','Паспорт механики'],['Health','Meshes','Plates','Z correction','Preparation','Finish','Simulation','Diagnostics','Mechanical history']);
  names.forEach((s,i)=>btn(nav,s,()=>{tab=i;draw()}).setAttribute('aria-pressed',String(tab===i)));
  [health,maps,plates,expansion,flow,finish,simulation,diagnostics,mechanics][tab]();
  const firstHeading=root.firstElementChild;
  $('labTitle').textContent=names[tab];
  if(firstHeading?.tagName==='H3'){
   $('labTitle').textContent=firstHeading.textContent;
   firstHeading.remove()
  }
  if(changed&&rev!==live.lab?.rev&&!demo)note(tr('Настройки изменились. Перечитайте их перед сохранением.','Settings changed. Reload before saving.'),true);
  let save=btn(actions,tr('Сохранить KPM Lab','Save KPM Lab'),saveLab);save.id='labSave';
  btn(actions,tr('Перечитать','Reload'),()=>{if(!changed||confirm(tr('Отменить изменения?','Discard changes?'))){changed=false;rev=seq=-1;update()}});
  refresh();lockLab()
 }
 async function update(){
  if($('health').hidden||!live?.settings)return;
  let next=live.lab?.rev||0;
  if(!p||!changed&&rev!==next){
   p=clone(live.lab?.settings||initial);if(demo)try{p=JSON.parse(localStorage.getItem('kpm.lab'))||p}catch{}
   if(demo)p.rate_limit??=0;
   rev=next;draw()
  }
  refresh();lockLab();
  if(!loadingLab&&!demo&&live.lab&&seq!==live.lab.seq){
   loadingLab=true;try{
    let h=(await request('/printer/objects/query?kpm_health')).status.kpm_health;
    if(h){data=h;seq=h.seq;if(!changed&&[0,1,3,7,8].includes(tab)&&!root.contains(document.activeElement))draw();else if(!changed&&(tab===3&&working||tab===8))draw()}
   }catch(e){msg(e.message)}finally{loadingLab=false}
  }
 }
 return {pending:()=>changed||working,plates(){tab=2;if(p)draw();update()},page(id){clearInterval(timer);timer=null;if(id==='health'){if(p)draw();update()}},lang(){if(p)draw()},sync:update}
})();
