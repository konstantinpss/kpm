// The draft is independent of Moonraker refreshes and the normal form.
const setupSteps=[
 ['Оборудование','Сверьте датчик и способ выравнивания. CR Touch может определяться как BLTouch. Для обычного [probe] выберите тип вручную.','sensor level'],
 ['Печатная область','Укажите реальную поверхность без парковки. Ход осей можно скопировать и затем уменьшить. Пример Voron — при ходе Y357 глубина стола 350 мм.','bed_x bed_y bed_w bed_d'],
 ['Маршрут и корзина','Укажите безопасный порядок движения осей. Пример для задней станции Voron — сначала X0, затем Y корзины. Для боковой станции начало и конец корзины вводятся по Y. Проверьте высоту над бортиком.','side approach waypoint_x waypoint_y bmin bmax bx by bz station_z clearance edge'],
 ['Щётка','Укажите рабочие границы в машинных координатах. Измерьте высоту вручную. Начальные значения приведены для примера Voron.','left right front back margin wz pattern cycles speed'],
 ['Температуры и ретракт','Проценты берутся от температуры первого слоя. Профиль материала может заменить вторую температуру. Проверьте отсутствие второго ретракта в слайсере.','warm_pct clean_pct clean2_pct second end_hot first end_second double hotwipe retract recover',true],
 ['Касание соплом','Нужны откалиброванный датчик и чистое сопло. Привязка должна совпадать с Klipper. Для первого теста оставьте Tap выключенным.','tap eddy_temp ref_x ref_y tolerance retries trim',true],
 ['Сканирование','Для первого запуска проверьте полную карту. Локальный Tap включайте после проверки штатной точки.','rapid adaptive border pitch grid_min grid_max local_tap guard',true],
 ['Голова и балка','Измерьте вылеты от оси сопла. Для включения очистки после печати сначала сохраните размеры, проверьте маршрут и проанализируйте файл.','head_l head_r head_f head_rear gap beam axis beam_lo beam_hi beam_z',true],
 ['Фильтры','Назначайте только фильтры и вытяжку. Не выбирайте вентиляторы хотэнда и электроники. Скорость −1 оставляет управление принтеру.','fan_nevermore fan_evenmore fan_exhaust air base_nevermore base_evenmore base_exhaust after_min',true],
 ['Проверка изменений','Проверьте список. Перенос в форму не отправляет команд принтеру. Затем нажмите «Сохранить» и перейдите к пошаговой проверке.','']
].map(([title,hint,keys,optional])=>({title,hint,keys:keys.split(' ').filter(Boolean),optional}));
const setupFanLabels={fan_nevermore:'Nevermore',fan_evenmore:'Evermore',fan_exhaust:'Exhaust'};
const setupChoices=k=>k==='pattern'?['Зигзаг','Линейная','Круги','Волна']:choices[k];
const setupLabel=k=>setupFanLabels[k]||rowsById[k][1];
const setupDisplay=(k,v)=>typeof v==='boolean'?(v?'Включено':'Выключено'):setupChoices(k)?.[v]??(v===''?'Не назначен':String(v));
const currentSetup=()=>({...Object.fromEntries(Object.keys(defaults).map(k=>[k,readField(k)])),...Object.fromEntries(roles.map(k=>['fan_'+k,$('fan_'+k).value||'']))});
let setupDraft=null;
function setupHints(m){
 const hints={...m?.setup?.hints};
 if(m?.ref?.length===2)[hints.ref_x,hints.ref_y]=m.ref;
 if(m?.lo&&m.hi)Object.assign(hints,{bed_x:m.lo[0],bed_y:m.lo[1],bed_w:m.hi[0]-m.lo[0],bed_d:m.hi[1]-m.lo[1]});
 return hints
}
function wizardReady(){
 return online&&!busy&&!saving&&orig&&orig.revision===live?.revision&&(!setupDraft||setupDraft.revision===live.revision)
}
function wizardLock(){
 const ready=!!wizardReady();
 $('startSetup').disabled=!ready;
 $('setupNext').disabled=!ready;
 $('setupStatus').textContent=!ready?'Для настройки подключитесь к свободному принтеру и обновите данные.':demo?'Локальный режим · без чтения Klipper':'Данные Klipper и текущие поля KPM';
 if(setupDraft&&!ready)$('setupError').textContent='Настройка заблокирована. Проверьте подключение, состояние принтера и версию настроек.'
}
function beginSetup(){
 if(!wizardReady())return;
 const initial=currentSetup(),p={...initial},m=live.machine||{},hints=setupHints(m);
 // Never substitute mechanical travel for printable dimensions automatically.
 if(!dirty&&!demo&&orig.revision===0)for(const k of ['sensor','level'])if(hints[k]!=null)p[k]=hints[k];
 setupDraft={initial,p,m,hints,revision:orig.revision,at:0,fans:live.fan_names||[]};
 if(!dirty&&!demo&&orig.revision===0&&p.sensor<=2&&m.ref?.length===2)[p.ref_x,p.ref_y]=m.ref;
 $('setupDialog').showModal();showSetup()
}
function setupKeys(at,p){
 return setupSteps[at].keys.filter(k=>{
  if(k==='waypoint_x')return [0,3].includes(p.approach);
  if(k==='waypoint_y')return [1,3].includes(p.approach);
  if(k==='first')return !p.end_hot;
  if(at===5)return !p.sensor||p.sensor<=2&&!['eddy_temp','tolerance','retries'].includes(k);
  if(at===6)return p.sensor!==7&&(!p.sensor||!['rapid','local_tap'].includes(k));
  if(at===8)return !demo;
  return true
 })
}
function setupSource(at,m){
 const s=m.setup||{},data=[];
 if(at===0){
  if(m.kinematics)data.push(m.kinematics);
  if(s.nozzle)data.push('Ø '+s.nozzle+' mm');
  if(s.max_temp)data.push('max '+s.max_temp+' °C');
  if(m.eddy_offset)data.push('Eddy XY '+m.eddy_offset.join(' / '));
  data.push('Только прямоугольный стол, неподвижный по XY.')
 }
 if(at===1&&m.lo)data.push('XYZ min '+m.lo.join(' / ')+' · max '+m.hi.join(' / '));
 if(at===5&&m.ref)data.push('zero_reference_position '+m.ref.join(', '));
 if(at===6&&m.region?.length===4)data.push('mesh_min / mesh_max '+m.region.join(' / ')+' · '+(m.grid||[]).join(' × '));
 if(at===8)data.push('fan_generic · '+(setupDraft.fans.join(', ')||'—'));
 return data.join('\n')
}
function setupField(k){
 const {p,fans,hints,at}=setupDraft,fan=k in setupFanLabels;
 const [,title,init,min,max,step,unit]=rowsById[k]||[];
 const label=node('label'),opts=setupChoices(k),input=node(fan||opts?'select':'input');
 const id='wiz_'+k;input.id=id;label.htmlFor=id;
 label.append(node('span',setupLabel(k)+(unit?' · '+unit:'')));
 if(fan||opts){
  const list=fan?['',...fans,...(p[k]&&!fans.includes(p[k])?[p[k]]:[])]:opts;
  list.forEach((value,i)=>{
   const option=node('option',fan?(value?(fans.includes(value)?value:value+' · недоступен'):'Не назначен'):value);
   option.value=fan?value:String(i);input.append(option)
  });
  input.value=String(p[k])
 }else if(typeof init==='boolean'){
  input.type='checkbox';input.checked=p[k]
 }else{
  input.type='number';input.min=['bz','station_z'].includes(k)?(setupDraft.m?.lo?.[2]??min):min;input.max=max;input.step=step;input.value=Number.isFinite(p[k])?p[k]:''
 }
 if(tips[k])input.title=tips[k];
 const risk=k==='eddy_temp'?node('small',translate(heatRisk),'hint warn'):null;
 if(risk){risk.hidden=p[k]<=180;risk.setAttribute('role','alert')}
 input.oninput=()=>{
  if(risk)risk.hidden=!(input.valueAsNumber>180);
  p[k]=fan?input.value:opts?Number(input.value):input.type==='checkbox'?input.checked:input.valueAsNumber;
  $('setupError').textContent='';
  if(k==='approach'||k==='end_hot')showSetup()
 };
 label.append(input);if(risk)label.append(risk);
 if(hints[k]!=null)label.append(node('small',(at===1?'XYZ · ':'Klipper · ')+setupDisplay(k,hints[k])));
 $('setupFields').append(label)
}
function setupChanges(){
 const {p,initial}=setupDraft;
 return Object.keys(p).filter(k=>p[k]!==initial[k])
}
function showSetup(){
 const {p,at,m,hints}=setupDraft,step=setupSteps[at],last=at===setupSteps.length-1,keys=setupKeys(at,p);
 $('setupCount').textContent=(at+1)+' / '+setupSteps.length+' · '+(step.optional?'Можно пропустить':last?'Итог':'Обязательный шаг');
 $('setupProgress').max=setupSteps.length;$('setupProgress').value=at+1;
 $('setupTitle').textContent=step.title;$('setupHint').textContent=step.hint;
 $('setupSource').textContent=setupSource(at,m);
 $('setupBack').disabled=!at;
 $('setupSkip').hidden=!step.optional;
 $('setupImport').hidden=!keys.some(k=>hints[k]!=null);
 $('setupImport').textContent=at===1?'Заполнить поле по ходу XY':'Подставить из Klipper';
 $('setupNext').textContent=last?'Перенести в форму':'Далее';
 $('setupError').textContent='';const box=$('setupFields');box.innerHTML='';
 if(last){
  const changes=setupChanges();
  $('setupSource').textContent=[
   setupDisplay('sensor',p.sensor)+' · '+setupDisplay('level',p.level),
   'XY  '+p.bed_w+' × '+p.bed_d+' mm  ·  X'+p.bed_x+' Y'+p.bed_y,
   'Корзина'+'  X'+p.bx+' Y'+p.by+' Z'+p.bz+'  ·  '+setupDisplay('approach',p.approach),
   'Щётка'+'  X'+p.left+'…'+p.right+' Y'+p.front+'…'+p.back+' Z'+p.wz,
   'Tap · '+setupDisplay('tap',p.tap)+'  ·  '+setupLabel('finish')+' · '+setupDisplay('finish',p.finish)
  ].join('\n');
  if(!outside(p))box.append(node('p','Проверьте сторону и отступ от рабочего поля.','warn'));
  for(const k of changes){
   const row=node('div',null,'setupDiff');
   row.append(node('span',setupLabel(k)));row.append(node('b',setupDisplay(k,setupDraft.initial[k])+' → '+setupDisplay(k,p[k])));box.append(row)
  }
  if(!changes.length)box.append(node('p','Изменений нет'));
  if(setupDraft.initial.finish&&!p.finish)box.append(node('p','После изменения геометрии очистка в конце отключена.','warn'))
 }else if(!keys.length)box.append(node('p','Этот шаг недоступен для текущего оборудования или режима.'));
 else keys.forEach(setupField);
 $('setupBody').scrollTop=0;$('setupTitle').focus?.();wizardLock()
}
function checkSetupStep(at,p,m,fans){
 const keys=setupKeys(at,p);
 for(const k of keys){
  if(k in setupFanLabels)continue;
  const [,,init,min,max,step]=rowsById[k],v=p[k];
  if(typeof init==='number'&&(!Number.isFinite(v)||v<min||v>max||Math.abs((v-min)/step-Math.round((v-min)/step))>1e-6))
   throw Error(setupLabel(k)+' · '+min+' … '+max+' / '+step)
 }
 const s=m.setup;
 if(at===0&&s){
  if(!s.mesh||(!p.sensor&&!m.eddy_offset)||p.sensor===7&&!s.custom_hooks||
     p.level===0&&!s.qgl||p.level===1&&!s.tilt||p.level===3&&!s.level_hooks)
   throw Error('Проверьте датчик, bed_mesh и способ выравнивания в Klipper.')
 }
 if(at===1&&m.lo&&work(p).some((v,i)=>i<2?v<m.lo[i]:v>m.hi[i-2]))throw Error('Печатная область выходит за пределы хода XY.');
 if(at===2||at===3){
  if(m.lo){
   const axes=[['bx','left','right','waypoint_x'],['by','front','back','waypoint_y'],['clearance','station_z','wz','bz']];
   axes[Number(p.side>=2)].push('bmin','bmax');
   axes.forEach((list,i)=>{for(const k of list)if(keys.includes(k)&&(p[k]<m.lo[i]||p[k]>m.hi[i]))throw Error(setupLabel(k)+' · '+m.lo[i]+' … '+m.hi[i])})
  }
  const pos=p.side>=2?p.by:p.bx;
  if(p.bmin>=p.bmax||pos<p.bmin||pos>p.bmax)throw Error('Проверьте парковку и границы корзины.');
  if(at===3&&!station(p))throw Error('Проверьте геометрию станции.')
 }
 if(at===4&&p.warm_pct>p.clean_pct)throw Error('Преднагрев выше температуры предочистки.');
 if(at===4&&!p.end_hot&&p.end_second>p.first)throw Error('Вторая температура завершения выше первой');
 if(at===5&&p.tap&&!p.sensor&&s&&(!s.threshold||!s.force||!m.lo||m.lo[2]>=0||!m.ref||m.ref[0]!==p.ref_x||m.ref[1]!==p.ref_y))
  throw Error('Для Tap проверьте порог, force_move, нижний предел Z и точку привязки.');
 if(at===6&&p.grid_min>p.grid_max)throw Error('Минимум точек больше максимума');
 if(at===7&&p.beam&&!(p.beam_lo+p.beam_hi>0))throw Error('Введите вылет балки.');
 if(at===8&&!demo){
  const used=roles.map(k=>p['fan_'+k]).filter(Boolean);
  if(new Set(used).size!==used.length)throw Error('Один вентилятор нельзя назначить дважды.');
  if(used.some(v=>!fans.includes(v)))throw Error('Замените недоступный вентилятор или отключите роль.')
 }
}
function setupAdvance(skip=false){
 if(!wizardReady()||!setupDraft)return;
 const d=setupDraft,{at,p,m,fans,initial}=d;
 try{
  if(at===setupSteps.length-1){
   for(let i=0;i<at;i++)if(!setupSteps[i].optional||setupSteps[i].keys.some(k=>p[k]!==initial[k])||i===5&&p.tap)checkSetupStep(i,p,m,fans);
   const fields=checkProfile(Object.fromEntries(Object.keys(defaults).map(k=>[k,p[k]])));
   verifyBook(library,fields);
   for(const k in fields){if($(k).type==='checkbox')$(k).checked=fields[k];else $(k).value=fields[k]}
   for(const k of roles)$('fan_'+k).value=p['fan_'+k];
   dirty=dirty||setupChanges().length>0;
   closeSetup();lock();go('help');
   $('msg').textContent=dirty?'Проверьте поля и сохраните изменения.':'Изменений нет';return
  }
  if(skip){
   if(!setupSteps[at].optional)return;
   for(const k of setupSteps[at].keys)p[k]=initial[k]
  }else checkSetupStep(at,p,m,fans);
  if(p.sensor>2)p.tap=false;
  if(p.tap)p.double=true;
  if(at===setupSteps.length-2)p.finish=initial.finish&&!geoKeys.some(k=>p[k]!==orig.settings[k]);
  d.at++;showSetup()
 }catch(e){$('setupError').textContent=e.message}
}
function closeSetup(){setupDraft=null;$('setupDialog').close();wizardLock()}
$('startSetup').onclick=beginSetup;
$('setupImport').onclick=()=>{
 const {at,p,hints}=setupDraft;
 for(const k of setupKeys(at,p))if(hints[k]!=null)p[k]=hints[k];
 showSetup()
};
$('setupBack').onclick=()=>{if(setupDraft.at){setupDraft.at--;showSetup()}};
$('setupNext').onclick=()=>setupAdvance();
$('setupSkip').onclick=()=>setupAdvance(true);
$('setupCancel').onclick=closeSetup;
$('setupDialog').oncancel=e=>{e.preventDefault();closeSetup()};
function helpPage(test){
 $('guide').hidden=test;$('testGuide').hidden=!test;
 $('guideBtn').setAttribute('aria-pressed',String(!test));
 $('testBtn').setAttribute('aria-pressed',String(test))
}
$('guideBtn').onclick=()=>helpPage(false);
$('testBtn').onclick=()=>helpPage(true);
