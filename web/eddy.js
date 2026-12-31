if(typeof document.createElementNS==='function')eddyPanel=makeEddyPanel();
function makeEddyPanel(){
 const root=$('eddy'),tab=document.querySelector('[data-tab=eddy]'),el=k=>$('ec'+k);
 const tr=(ru,en)=>language==='en'?en:ru,fmt=(n,d=1)=>Number.isFinite(n)?n.toFixed(d):'—';
 let driftSession='';
 let e={},state={},waiting=false,step=0,stopped=false,hist=[],selected=[],trace=[],keyName='',lastCfg='',seen='',lastSave=null;
 const read=(k,f)=>{try{return JSON.parse(localStorage.getItem(k))??f}catch{return f}};
 function store(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch{}}
 function txt(k,v){if(el(k).textContent!==v)el(k).textContent=v}
 function visible(){return !root.hidden}
 function visibility(){
  tab.hidden=readField('sensor')!==0||!!tab.dataset.stOff;
  if(tab.hidden&&visible())go('machine')
 }
 function card(parent,label,value){
  let row=document.createElement('div'),l=document.createElement('small'),v=document.createElement('strong');
  l.textContent=label;v.textContent=value;row.append(l,v);parent.append(row)
 }
 function stage(n){
  step=Math.min(4,Math.max(0,n));
  for(const [i,b] of [...el('Steps').children].entries())b.setAttribute('aria-pressed',String(i===step));
  root.querySelectorAll('.ecstep').forEach((b,i)=>b.hidden=i!==step);
  el('Next').disabled=step===4;el('Back').disabled=!step;
  if(keyName)store(keyName+'.step',step);
  if(step===2)drawDrift()
 }
 for(const [i,b] of [...el('Steps').children].entries())b.onclick=()=>stage(i);
 el('Back').onclick=()=>stage(step-1);el('Next').onclick=()=>stage(step+1);
 for(let d of [1,.1,.05,.01,.005])for(let sign of [-1,1]){
  const b=document.createElement('button');b.dataset.ec='STEP';b.dataset.dz=d*sign;
  b.textContent=(sign<0?'−':'+')+d;el('Jogs').append(b)
 }
 function snippet(){
  const v=[...el('Edit').querySelectorAll('input')].map(x=>x.valueAsNumber);
  const machine=live?.machine;
  const valid=v.every(Number.isFinite)&&v[2]>0&&v[3]>50&&v[4]>50&&v[4]<=260&&
   v[4]<(machine?.setup?.max_temp??501)&&v.slice(0,3).every((x,i)=>x>=(machine?.lo?.[i]??0)&&x<=(machine?.hi?.[i]??1000));
  txt('Snippet',valid?'# [temperature_probe '+e.chip+']\ncalibration_position: '+v.slice(0,3).join(', ')+'\ncalibration_bed_temp: '+v[3]+'\ncalibration_extruder_temp: '+v[4]:tr('Проверьте значения и пределы принтера','Check values and printer limits'))
 }
 function configure(){
  const c=e.cfg||{},pt=c.calibration_position,temps=[c.calibration_bed_temp,c.calibration_extruder_temp];
  txt('Config',tr('Действующие настройки','Active settings')+' · XYZ '+(pt?.join(', ')||'—')+' · '+tr('Стол','Bed')+' '+fmt(temps[0])+' °C · '+tr('Сопло','Nozzle')+' '+fmt(temps[1])+' °C');
  let signature=JSON.stringify([e.chip,c,language]);
  if(signature===lastCfg)return;
  lastCfg=signature;el('Edit').replaceChildren();
  const values=[...(pt||[live?.settings.ref_x,live?.settings.ref_y,1]),...temps];
  ['X','Y','Z',tr('Стол','Bed'),tr('Сопло','Nozzle')].forEach((k,i)=>{
   let l=document.createElement('label'),x=document.createElement('input');x.type='number';x.step='any';x.value=values[i]??'';
   l.textContent=k;x.oninput=snippet;l.append(x);el('Edit').append(l)
  });snippet()
 }
 function hasTap(){return e.threshold>0&&e.height&&e.allowed?.includes('GUESS')&&!!e.drift_info}
 function drawDrift(){
  const r=e.drift_info||{},points=r.points||[],tap=el('DriftMode').value==='1';
  const hint=tap?tr('Начните на холодном принтере после выравнивания. Klipper автоматически повторяет касания при нагреве катушки. Следите за соплом.','Start cold after leveling. Klipper repeats contacts automatically as the coil warms up. Watch the nozzle.'):
   tr('Начните на холодном принтере. Подтверждайте каждый ручной замер после настройки зазора.','Start cold and confirm each manual sample after adjusting the gap.');
  txt('DriftHint',(!demo&&e.chip&&!e.drift_info)?tr('Обновите модуль KPM для управления дрейфом.','Update the KPM module for drift controls.'):hint);
  const label=r.done?tr('Готово','Done'):r.aborted?tr('Прервано','Aborted'):e.drift?tr('Идёт замер','Sampling'):tr('Последняя серия','Last run');
  txt('Progress',r.sensor?label+' · '+(r.tap?'Tap':tr('Вручную','Manual'))+' · '+tr('Замеров','Samples')+' '+r.count+
    (e.drift&&r.next!=null?' · '+tr('Следующий','Next')+' '+fmt(r.next,2)+' °C':'')+' · '+tr('Цель','Target')+' '+r.target+' °C':'');
  txt('Expansion',points.length?tr('Изменение Z от первого замера','Z change since first sample')+' · '+fmt(points.at(-1)[1],5)+' mm':'');
  el('DriftPlot').hidden=!points.length;
  txt('Range',points.length?'Eddy · '+fmt(points[0][0],2)+' → '+fmt(points.at(-1)[0],2)+' °C'+(r.last_live?tr(' · последняя точка по телеметрии',' · last point from live data'):''):'');
  if(points.length)plot('DriftPlot',[points.map(v=>v[1])],5,points.map(v=>v[0]));
  plot('Temps',[trace],1)
 }
 el('DriftMode').onchange=drawDrift;
 el('Temps').parentElement.ontoggle=()=>plot('Temps',[trace],1);
 function data(s){
  state=s;e=s.print_manager.eddy||{};
  if(!e.chip){hist=[];selected=[];seen='';keyName='';return}
  const run=e.drift_info||{},canTap=hasTap(),picker=el('DriftMode');
  picker.options[1].disabled=!canTap;
  if(driftSession!==e.session){
   driftSession=e.session;picker.value=canTap?'1':'0';el('DriftWipe').checked=false;
   el('Target').value=Math.min(70,e.cfg?.max_validation_temp||60)
  }
  if(!canTap)picker.value='0';
  if(e.drift&&run.sensor){
   picker.value=run.tap?'1':'0';el('Target').value=run.target;el('Delta').value=run.step;el('DriftWipe').checked=run.wipe
  }
  let k='kpm.eddy.v1.'+e.chip;
  if(k!==keyName){
   keyName=k;hist=read(k,[]);if(!Array.isArray(hist))hist=[];
   selected=[];trace=[];lastSave=read(k+'.restart',null);stage(Number(read(k+'.step',0))||0);
   el('Hot').value=s.print_manager.settings.eddy_temp;el('Bed').value=Math.round(s.heater_bed?.target||0)
  }
  if(lastSave&&lastSave.session!==e.session){
   stage(lastSave.step);lastSave=null;store(k+'.restart',null);
   txt('Msg',tr('Klipper перезапущен. Проверьте сохранённые значения и выполните хоуминг.','Klipper restarted. Check saved settings and home before continuing.'))
  }
  if(Number.isFinite(e.temp)&&visible()){trace.push(e.temp);trace=trace.slice(-300)}
  for(const row of e.rows||[])record({...row,kind:row.tap?'Tap':'Eddy',uid:e.session+'-'+row.id});
  if(e.pending&&Object.keys(e.pending).length&&!e.action) {
   const labels=(e.summary||Object.values(e.pending).flat()).join(', ');
   record({kind:labels,uid:e.session+'-pending-'+labels,values:[],temp:e.temp,hot:s.extruder?.temperature,bed:s.heater_bed?.temperature})
  }
 }
 function record(row){
  if(hist.some(r=>r.uid===row.uid))return;
  hist=[{...row,date:new Date().toISOString()},...hist].slice(0,80);store(keyName,hist);
  if(row.values.length)selected=[row.uid,...selected].slice(0,2);
  seen=''
 }
 function plot(id,series,digits,xs){
  const c=el(id),w=c.clientWidth,h=Number(c.getAttribute('height'));
  if(!w)return;
  c.width=w;const g=c.getContext('2d'),all=series.flat().filter(Number.isFinite);
  if(!all.length)return;
  const min=Math.min(...all),max=Math.max(...all),range=max-min||.00001;
  g.font='11px monospace';g.fillStyle=getComputedStyle(root).color;
  for(let i=0;i<3;i++){let y=12+i*(h-24)/2;g.fillText(fmt(max-i*(max-min)/2,digits),0,y+3);g.fillRect(66,y,w-66,.4)}
  series.forEach((v,j)=>{
   g.strokeStyle=g.fillStyle=j?'#db9030':getComputedStyle(root).getPropertyValue('--accent').trim()||'#2196f3';
   g.lineWidth=2;g.beginPath();v.forEach((x,i)=>{
    const ratio=xs&&xs.at(-1)>xs[0]?(xs[i]-xs[0])/(xs.at(-1)-xs[0]):i/Math.max(1,v.length-1);
    const a=70+ratio*(w-76),b=12+(max-x)*(h-24)/range;
    g.lineTo(a,b);g.fillRect(a-2,b-2,4,4)
   });g.stroke()
  })
 }
 function history(){
  const signature=JSON.stringify([language,hist[0]?.uid,selected,keyName]);
  if(signature===seen)return;seen=signature;
  el('Rows').replaceChildren();el('Csv').disabled=!hist.length;
  for(const r of hist){
   const row=document.createElement('tr'),cell=row.insertCell(),v=r.values.slice().sort((a,b)=>a-b),n=v.length;
   if(n){
    const cb=document.createElement('input');cb.type='checkbox';cb.checked=selected.includes(r.uid);cb.setAttribute('aria-label',r.kind+' '+r.date);
    cb.onchange=()=>{selected=cb.checked?[r.uid,...selected].slice(0,2):selected.filter(i=>i!==r.uid);history()};cell.append(cb)
   }
   for(const x of [new Date(r.date).toLocaleString(),r.kind,fmt(r.dist),fmt(r.temp),fmt(r.bed),fmt(r.hot),n||'—',...[v[0],v[n-1],r.mean,n?(v[Math.floor(n/2)]+v[Math.floor((n-1)/2)])/2:null,r.spread,r.sigma].map(x=>fmt(x,6))])row.insertCell().textContent=x;
   el('Rows').append(row)
  }
  let series=selected.map(k=>hist.find(r=>r.uid===k)).filter(Boolean);
  el('Plot').hidden=!series.length;
  let [a,b]=series,delta='';
  if(b)delta=a.kind===b.kind&&a.dist===b.dist&&a.xy&&b.xy&&String(a.xy)===String(b.xy)?
    'ΔZ = '+fmt(a.mean-b.mean,6)+' mm · ΔT Eddy = '+fmt(a.temp!=null&&b.temp!=null?a.temp-b.temp:null)+' °C':
    tr('Разные условия. Сравните разброс и σ.','Different conditions. Compare range and σ.');
  txt('Diff',!hist.length?tr('Серий пока нет','No runs yet'):series.map((r,i)=>(i?'🟠 ':'● ')+r.kind+' '+fmt(r.dist)+' mm '+new Date(r.date).toLocaleTimeString()).join('   ')+'   '+delta);
  plot('Plot',series.map(r=>r.values),5)
 }
 el('Csv').onclick=()=>{
  const csv=['utc,method,lift_mm,bed_c,nozzle_c,eddy_c,x,y,sample,z_mm,mean_mm,range_mm,sigma_mm'];
  for(const r of hist)(r.values.length?r.values:[null]).forEach((z,i)=>csv.push([r.date,r.kind.replace(/[^a-zA-Z0-9_ .-]/g,' '),r.dist,r.bed,r.hot,r.temp,r.xy?.[0],r.xy?.[1],i+1,z,r.mean,r.spread,r.sigma].join(',')));
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv.join('\r\n')],{type:'text/csv'}));a.download='KPM-Eddy.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 };
 function update(){
  visibility();if(!visible())return;
  const t=state.extruder||{},b=state.heater_bed||{},both=h=>fmt(h.temperature)+' / '+fmt(h.target,0)+' °C';
  const status=el('Status');status.replaceChildren();
  for(const [name,value] of [['Eddy',fmt(e.temp)+' °C'],['MCU',fmt(e.mcu)+' °C'],[tr('Стол','Bed'),both(b)],[tr('Сопло','Nozzle'),both(t)],['XYZ',(e.pos||[]).map(x=>fmt(x,2)).join(' · ')||'—']])card(status,name,value);
  const details=el('Details');details.replaceChildren();
  const yes=v=>v?tr('Готово','Ready'):'—';
  for(const [name,value] of [['CHIP',e.chip||'—'],['XY',e.offsets?.join(' / ')||'—'],[tr('Ток катушки','Drive current'),e.current??'—'],[tr('Высота','Height'),yes(e.height)],[tr('Порог Tap','Tap threshold'),e.threshold??'—'],[tr('Компенсация','Compensation'),e.enabled?tr('Активна','Active'):e.thermal?tr('Выключена','Off'):'—'],[tr('Оси','Homed'),e.axes||'—']])card(details,name,value);
  const active=e.manual||e.drift,homed=['x','y','z'].every(k=>e.axes?.includes(k));
  const lock=demo||!online||!e.chip||busy||live?.active||waiting||e.action||e.auto;
  txt('Notice',demo?tr('Демонстрация. Команды доступны на принтере.','Preview. Commands require a printer.'):!online?tr('Нет связи','Disconnected'):!e.chip?tr('Нужны обновлённый KPM и один датчик Eddy.','Update KPM and configure exactly one Eddy.'):busy||live.active||waiting||e.action||e.auto?tr('Занято','Busy')+' · '+(e.action||'Klipper'):dirty?tr('Сохраните изменения профиля.','Save profile changes.'):active?tr('Идёт калибровка','Calibration in progress'):tr('Точка измерения','Reference')+' X'+live.settings.ref_x+' Y'+live.settings.ref_y);
  el('Manual').hidden=!e.manual;txt('Z','Z '+fmt(e.z,4)+' mm');el('First').hidden=!e.virtual||e.height;
  txt('Log',(e.log||[]).slice().reverse().join('\n')||'—');txt('Phase',e.phase||'—');
  txt('Pending',e.other?tr('Есть другие изменения Klipper. Проверьте их в консоли.','Other Klipper changes pending. Check the console.'):(e.summary||Object.values(e.pending||{}).flat()).join(', '));
  txt('ThermalHelp',!e.drift&&(b.target||t.target)?tr('Перед калибровкой дрейфа выключите нагрев и остудите принтер.','Turn off heaters and cool the printer before drift calibration.'):'');
  for(const k of ['DriftMode','Target','Delta','DriftWipe'])el(k).disabled=!!(active||waiting||e.action||busy||e.auto);
  if(!active&&!e.cfg?.calibration_extruder_temp)el('DriftWipe').checked=false;
  el('DriftWipe').disabled||=!e.cfg?.calibration_extruder_temp||!e.allowed?.includes('WIPE');
  configure();
  for(const btn of root.querySelectorAll('[data-ec]')){
   const a=btn.dataset.ec,control=['STEP','ACCEPT','ABORT','COMPLETE'].includes(a);
   let disabled=lock||printState==='error'&&!control&&a!=='OFF'||!e.allowed?.includes(a)||dirty&&!control&&a!=='OFF';
   if(control)disabled||=!active||!e.owner||(a==='COMPLETE'?e.manual:!e.manual&&a!=='ABORT');
   else if(a!=='OFF')disabled||=active||(a==='SAVE'?!e.save:e.save||e.other);
   if(['HOME','LEVEL'].includes(a)&&e.virtual&&!e.height)disabled=true;
   if(['CENTER','PAPER','CONTACT','DRIFT','GUESS','REFINE','VERIFY','TEST','WIPE'].includes(a)||a==='DRIVE'&&e.height)disabled||=!homed;
   if(['LEVEL','CENTER','CONTACT','DRIFT','GUESS','REFINE','VERIFY','TEST','WIPE'].includes(a))disabled||=!e.height;
   if(a==='CONTACT'||a==='TEST'&&el('Mode').value==='1')disabled||=!e.threshold;
   if(a==='DRIFT')disabled||=!e.drift_info||e.temp==null||!!b.target||!!t.target;
   if(a==='COMPLETE')disabled||=!e.drift||!(e.drift_info?.count>=3);
   if(a==='REFINE')disabled||=e.phase!=='GUESS';
   if(a==='VERIFY')disabled||=e.phase!=='REFINE';
   btn.disabled=!!disabled
  }
  el('Stop').disabled=demo;el('Compare').disabled=root.querySelector('[data-ec=TEST]').disabled;
  if(step===2)drawDrift();
  history()
 }
 function num(k){
  let x=el(k);if(!x.checkValidity()||!Number.isFinite(x.valueAsNumber))throw Error(tr('Проверьте поле','Check input')+' '+x.parentElement.textContent);return x.valueAsNumber
 }
 function args(a,btn,dist){
  if(a==='HEAT')return ' BED='+num('Bed')+' HOT='+num('Hot');
  if(a==='DRIVE'&&!e.height)return ' MANUAL=1';
  if(a==='STEP')return ' DZ='+btn.dataset.dz;
  if(a==='DRIFT'){
   const target=num('Target'),delta=num('Delta');
   if(target<e.temp+3*delta||target>(e.cfg?.max_validation_temp||60))throw Error(tr('Проверьте цель. Нужно минимум три шага, верхний предел','Allow at least three steps. Upper limit')+' '+(e.cfg?.max_validation_temp||60)+' °C');
   return ' TARGET='+target+' STEP='+delta+' TAP='+Number(el('DriftMode').value)+' WIPE='+Number(el('DriftWipe').checked)
  }
  if(a==='TEST')return ' TAP='+Number(el('Mode').value)+' COUNT='+num('Count')+' DIST='+(dist??num('Dist'))+' WIPE='+Number(el('Wipe').checked);
  return ''
 }
 async function start(btn,compare=false){
  if(waiting||btn.disabled||demo||!e.chip||!online)return;
  const a=compare?'TEST':btn.dataset.ec;
  try{
   let distances=compare?[3,4,5]:[null],parts=distances.map(d=>args(a,btn,d));
   let hot=Math.max(state.extruder?.temperature||0,state.extruder?.target||0,a==='DRIFT'?e.cfg?.calibration_extruder_temp||0:0,a==='HEAT'?num('Hot'):0);
   const touch=['CONTACT','GUESS','REFINE','VERIFY'].includes(a)||a==='TEST'&&el('Mode').value==='1';
   let warning=hot>180&&(touch||['DRIFT','HEAT','WIPE'].includes(a))?tr('Выше 180 °C. Риск повреждения покрытия и подтекания.','Above 180 °C. Surface damage and ooze risk.')+'\n':'';
   if(a==='COMPLETE')warning+=tr('Завершить калибровку по собранным точкам?','Finish calibration using the samples collected so far?')+'\n';
   if(a==='SAVE')warning+=tr('Сохранить параметры Klipper и перезапустить принтер?','Save Klipper settings and restart?');
   else if(a==='DRIVE'&&!e.height)warning+=tr('Датчик вручную установлен над центром на высоте около 20 мм?','Sensor manually centered about 20 mm above the bed?');
   else if(!['STEP','OFF','ABORT'].includes(a))warning+=tr('Стол свободен, траектория проверена? Следите за принтером.','Bed clear and path checked? Monitor the printer.');
   if(a==='DRIFT'&&el('DriftMode').value==='1')warning+='\n'+tr('Подтвердить серию автоматических касаний без пауз на подтверждение?','Confirm automatic contacts without individual prompts?');
   if(a==='WIPE'||a==='DRIFT'&&el('DriftWipe').checked||a==='TEST'&&el('Wipe').checked)warning+='\n'+tr('Маршрут к щётке проверен?','Brush route verified?');
   if(warning&&!window.confirm(warning+'\n'+a+parts.join('\n')+(a==='VERIFY'?' × 5':'')))return;
   const session=e.session,rev=live.revision;let seq=e.seq;
   waiting=true;stopped=false;el('Cancel').hidden=!compare;txt('Msg','');update();
   if(a==='SAVE'){lastSave={session,step};store(keyName+'.restart',lastSave)}
   for(const part of parts){
    if(stopped||!visible()||!online||session!==e.session||live.revision!==rev)break;
    const script='KPM_EDDY ACTION='+a+' SESSION='+session+' SEQ='+seq+' REV='+rev+part+((touch||a==='DRIFT')&&hot>180?' HOT_OK=1':'');
    await request('/printer/gcode/script',script,1200000);
    seq++;
    if(compare&&(!visible()||stopped||document.hidden))break
   }
   txt('Msg',a==='SAVE'?tr('Ожидание перезапуска…','Waiting for restart…'):tr('Команда выполнена','Command completed'))
  }catch(err){txt('Msg',String(err.message))}
  finally{waiting=false;el('Cancel').hidden=true;await sync();update()}
 }
 el('Cancel').onclick=()=>{stopped=true};
 el('Mode').onchange=update;
 el('Hot').oninput=()=>{if(+el('Hot').value>180)txt('Msg',tr('Выше 180 °C. Проверьте покрытие и чистоту сопла.','Above 180 °C. Check surface and nozzle.'));else txt('Msg','')};
 root.querySelectorAll('[data-ec]').forEach(btn=>btn.onclick=()=>start(btn));
 el('Compare').onclick=()=>start(el('Compare'),true);
 el('Stop').onclick=async()=>{
  if(demo)return;stopped=true;
  try{
   const r=await fetch('/printer/emergency_stop',{method:'POST',headers:key?{'X-Api-Key':key}:{},signal:AbortSignal.timeout(5000)});
   if(!r.ok)throw Error(r.status);
   txt('Msg',tr('Аварийный стоп отправлен','Emergency stop sent'))
  }catch(err){txt('Msg',tr('Нет подтверждения остановки. Проверьте принтер немедленно!','Stop unconfirmed. Check printer immediately!'))}
 };
 stage(0);
 el('Stop').disabled=demo;
 window.addEventListener('resize',()=>{if(visible()){seen='';update()}});
 return {visibility,data,sync:update,page(id){if(id!=='eddy'){stopped=true;return}seen='';update()}}
}
