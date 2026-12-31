// This panel has its own revision and save button. No changes to the print profile.
const lights=typeof document.createElementNS==='function'?makeLights():null;
function makeLights(){
 const root=$('lighting'),storeKey='kpm.lights.demo.1',tr=(ru,en)=>language==='en'?en:ru;
 const roles=['screen','left','right','nozzle','camera'];
 const states=['idle','heat','prep','print','pause','cool','done','cancel','error'];
 const parents={bed:'heat',hot:'heat',soak:'prep',level:'prep',wipe:'prep',tap:'prep',mesh:'prep'};
 const modes=['keep','off','solid','blink','breath','bed','hot'];
 const labels=()=>Object.fromEntries([...states,...Object.keys(parents)].map((s,i)=>[s,tr(
  ['Ожидание','Нагрев','Подготовка','Печать','Пауза','Охлаждение','Завершено','Отмена','Ошибка','Нагрев стола','Нагрев сопла','Стабилизация','Хоуминг и выравнивание','Очистка','Eddy Tap','Карта стола'][i],
  ['Idle','Heating','Preparation','Printing','Paused','Cooling','Complete','Cancelled','Error','Bed heating','Nozzle heating','Soak','Homing and leveling','Wiping','Eddy Tap','Bed mesh'][i])]));
 const names=()=>tr(['Дисплей','Энкодер ↖','Энкодер ↘','Сопло','Камера'],['Display','Encoder ↖','Encoder ↘','Nozzle','Chamber']);
 const mock={'neopixel btt_mini12864':3,'neopixel led_nozzle':1,'output_pin lights':1};
 let model,rev,remote,devices={},changed=false,scene='heat',follow=false,section='scenes',message='',savingLight=false;
 const clone=v=>JSON.parse(JSON.stringify(v));
 const options=(pairs,key)=>Object.entries(pairs).map(([v,t])=>`<option value="${v}" ${key===v?'selected':''}>${t}</option>`).join('');
 const ledNames=()=>Object.keys(devices).filter(k=>/^neopixel [A-Za-z0-9_]{1,64}$/.test(k)).map(k=>k.slice(9));
 function fresh(){
  let lcd=devices['neopixel btt_mini12864']>=3?'btt_mini12864':'';
  let zones={screen:[lcd,3,50],left:[lcd,1,80],right:[lcd,2,80],nozzle:['',1,100],camera:['',1,100]};
  const scenes={};
  states.forEach((s,i)=>{
   let c=['#448aff','#ff982e','#ad7aff','#52df97','#ffcc36','#39baff','#43dc84','#ff8339','#ff4146'][i];
   let fx=['breath','solid','solid','solid','blink','breath','breath','solid','blink'][i];
   scenes[s]={screen:['solid',i===3?'#ffffff':c,42,3],left:[i===1?'bed':fx,i===1?'#46f391':c,78,3],right:[i===1?'hot':fx,i===1?'#46f391':c,78,3],
    nozzle:[i===0?'off':'solid',i===8?c:'#ffffff',i===5?40:100,3],camera:['solid','#ffffff',[10,50,80,100,100,50,80,50,100][i],3]};
  });
  return {enabled:false,cool:45,zones,scenes};
 }
 const entry=()=>model.scenes[scene]||model.scenes[parents[scene]];
 function mark(){changed=true;message='';buttons()}
 function buttons(){
  if(!$('lampSave'))return;
  const pending=!demo&&live?.active&&!['complete','cancelled','error'].includes(printState);
  const oldModule=!demo&&live?.active&&printState==='complete'&&live.version==='0.12.0';
  const blocked=savingLight||!online||busy||pending||oldModule||(!demo&&(!remote||remote.suspended||remote.testing));
  $('lampSave').disabled=blocked||!changed||(!demo&&rev!==remote?.revision);
  $('lampTest').disabled=blocked||printState==='error'||demo||changed||!model.enabled||!!remote?.off||!!remote?.error;
  $('lampReset').disabled=savingLight;
  $('lampStatus').textContent=message||(!online?tr('Нет связи','Offline'):!demo&&!remote?tr('Требуется KPM 0.12.0','Requires KPM 0.12.0'):
   remote?.error|| (remote?.suspended?tr('Управление приостановлено','Suspended'):remote?.testing?tr('Идёт тест · 10 с','Testing · 10 s'):
    !demo&&rev!==remote?.revision?tr('Данные изменились. Нажмите «Отменить».','Settings changed. Click Revert.'):
    busy?tr('Печать, пауза или операция KPM. Дождитесь окончания.','Printing, paused or KPM busy. Wait until idle.'):
    pending?tr('KPM ожидает завершения цикла печати','KPM is waiting for the print cycle to finish'):
    oldModule?tr('Для сохранения после печати обновите модуль KPM до 0.12.1','Update KPM to 0.12.1 to save after printing'):
    changed?tr('Изменения не сохранены','Unsaved lighting settings'):demo?tr('Локальный режим','Local preview'):
    !model.enabled?tr('Управление отключено','Disabled'):remote?.off?tr('Свет выключен командой','Forced off'):tr('Активно','Active')));
 }
 function read(){
  remote=demo?null:live?.lighting;
  devices=demo?mock:remote?.devices||{};
  if(!model||(!changed&&rev!==remote?.revision)){
   let local;
   try{if(demo)local=JSON.parse(localStorage.getItem(storeKey))}catch{}
   model=clone(local||remote?.config||fresh());rev=remote?.revision;
   if(!root.hidden)render()
  }
  buttons()
 }
 function paint(){
  if(root.hidden||!model||!$('lampStatus'))return;
  let t=performance.now()/1000;
  let temp=Number($('lampTemp').value)/100;
  const s=follow?remote?.state:scene;
  $('lampCaption').textContent=labels()[s]||'—';
  $('lampManual').textContent=remote?.manual?.length?tr('Вручную · ','Manual · ')+remote.manual.map(r=>names()[roles.indexOf(r)]).join(', '):'';
  roles.forEach((r,i)=>{
   const [mode,c,b,p]=entry()[r],zone=model.zones[r],el=$('lamp-'+r);
   let rgb=[1,3,5].map(x=>parseInt(c.slice(x,x+2),16)),v=Math.min(b,zone[2])/100;
   if(mode==='blink')v*=Number(t%p<p/2);
   if(mode==='breath')v*=.55-.45*Math.cos(2*Math.PI*t/p);
   if(mode==='bed'||mode==='hot')rgb=rgb.map((x,j)=>[34,114,255][j]*(1-temp)+x*temp);
   if(mode==='off'||mode==='keep')v=0;
   if(follow){
    const liveColor=remote?.colors?.[r];
    v=liveColor?1:0;
    rgb=i===4?Array(3).fill(255*(liveColor?.[0]||0)):[0,1,2].map(j=>255*(liveColor?.[j]||0))
   }
   if(!zone[0])v=0;
   const shade=rgb.map(x=>Math.round(x*v)),fill='rgb('+shade.join(',')+')';
   el.style.fill=fill;el.style.filter=v?'drop-shadow(0 0 5px '+fill+')':'none';
   if(i===0)$('lampInk').style.fill=shade.reduce((a,x)=>a+x,0)>260?'#10181e':'#cfe6f5';
   if(i===4)$('lampPct').textContent=zone[0]&&(follow?remote?.colors?.camera:mode!=='keep')?Math.round(shade[0]/2.55)+'%':'—'
  })
 }
 function render(){
  if(root.hidden||!model)return;
  const n=names(),inherited=!!parents[scene]&&!model.scenes[scene],mapping=section==='devices';
  let mNames=tr(['Не управлять','Выключить','Постоянный','Мигание','Дыхание','По столу','По соплу'],['Unmanaged','Off','Steady','Blink','Breathe','Bed temp','Nozzle temp']);
  const num=(v,min,max,id)=>`<input type="number" required id="${id}" min="${min}" max="${max}" step="1" value="${v}">`;
  root.innerHTML=`<h1>${tr('Индикация','Lighting')}</h1>
   <div class="lampTop"><label><input id="lampEnable" type="checkbox" ${model.enabled?'checked':''}>${tr('Управлять подсветкой','Control lighting')}</label>
   <span id="lampStatus" role="status"></span></div>
   <div class="lampGrid"><section><h2>Mini12864</h2>
   <svg id="lampPanel" viewBox="0 0 400 240" width="100%" xmlns="http://www.w3.org/2000/svg">
   <rect x="3" y="12" width="394" height="180" rx="14" fill="#22282f" stroke="#525961" stroke-width="2"/>
   <g fill="#11161b" stroke="#555f68">${[[16,24],[384,24],[16,179],[384,179]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="5"/>`).join('')}</g>
   <rect x="22" y="39" width="248" height="128" rx="7" fill="#0d1116"/>
   <rect id="lamp-screen" x="30" y="47" width="232" height="112" rx="3"/>
   <g id="lampInk" pointer-events="none" font-family="monospace" font-size="16"><text x="45" y="73">KPM  /  ${follow?'LIVE':'DEMO'}</text>
   <path d="M45 87H246" stroke="currentColor" opacity=".3"/><text id="lampCaption" x="45" y="113" font-size="13"></text>
   <text x="45" y="143" font-size="12">${follow?tr('Цвета из Klipper','Klipper colors'):tr('Предпросмотр','Preview')}</text></g>
   <path id="lamp-left" d="M298 133A46 46 0 0 1 363 68L354 77A33 33 0 0 0 307 124Z"/>
   <path id="lamp-right" d="M301 136A46 46 0 0 0 366 71L357 80A33 33 0 0 1 310 127Z"/>
   <circle cx="332" cy="102" r="31" fill="#12161a" stroke="#4a5056" stroke-width="3"/><path d="M332 78V88" stroke="#aaa" stroke-width="3"/>
   <circle id="lamp-nozzle" cx="15" cy="221" r="9" stroke="#888"/><text x="34" y="226" fill="currentColor" font-size="14">${n[3]}</text>
   <rect id="lamp-camera" x="155" y="214" width="69" height="13" rx="4" stroke="#888"/><text x="235" y="226" fill="currentColor" font-size="14">${n[4]}</text><text x="356" y="226" font-size="14" fill="currentColor" id="lampPct"></text></svg>
   <label>${tr('Имитировать состояние','Simulate state')}<select id="lampScene">${options(labels(),scene)}</select></label>
   <label>${tr('Доля целевой температуры','Fraction of target temperature')}<input type="range" min="0" max="100" value="65" id="lampTemp"></label>
   <label><input id="lampFollow" type="checkbox" ${follow?'checked':''} ${!remote?.config?.enabled||changed?'disabled':''}>${tr('Показания Klipper','Klipper readings')}</label><small id="lampManual"></small>
   <p class="hint">${tr('Нажмите на экран, половину кольца или индикатор, чтобы выбрать зону. Текст LCD условный.','Click the LCD, either ring half or an indicator to select a zone. LCD text is illustrative.')}</p>
   <button id="lampTest">${tr('Проверить на принтере · 10 с','Test on printer · 10 s')}</button></section>
   <section><h2>${mapping?tr('Устройства','Devices'):labels()[scene]}</h2><div class="lampTabs subnav"><button id="lampScenes" aria-pressed="${!mapping}">${tr('Сценарии','Scenes')}</button><button id="lampDevices" aria-pressed="${mapping}">${tr('Устройства','Devices')}</button></div>
   ${mapping?`<p class="hint">${tr('Выберите устройство, номер диода с единицы и предел яркости. Камера доступна только для PWM lights.','Select a device, one-based LED index and brightness cap. Chamber requires PWM lights.')}</p>`:
    `${parents[scene]?`<label><input id="lampInherit" type="checkbox" ${inherited?'checked':''}>${tr('Наследовать','Inherit')} · ${labels()[parents[scene]]}</label>`:''}`}
   <div class="lampTable">
   ${roles.map((r,i)=>{
     let [name,index,cap]=model.zones[r], [mode,color,level,period]=entry()[r];
     let choices=i===4?(devices['output_pin lights']?['lights']:[]):ledNames();
     if(name&&!choices.includes(name)&&/^[A-Za-z0-9_]+$/.test(name))choices.push(name);
     return `<div class="lampLine" id="lampRow${i}">
     <strong>${n[i]}</strong>${mapping?`
     <label>${tr('Выход','Output')}<select id="lampDev${i}">${options({'':'—',...Object.fromEntries(choices.map(k=>[k,k]))},name)}</select></label>
     ${i!==4?`<label>LED #${num(index,1,devices['neopixel '+name]||1024,'lampIdx'+i)}</label>`:'<span></span>'}
     <label>Max %${num(cap,0,100,'lampCap'+i)}</label>`:`
     <label>${tr('Эффект','Effect')}<select id="lampFx${i}">${options(Object.fromEntries(modes.slice(0,i===4?3:7).map((k,j)=>[k,mNames[j]])),mode)}</select></label>
     ${i===4?'<span></span>':`<label>${tr('Цвет','Color')}<input id="lampRgb${i}" type="color" value="${color}"></label>`}
     <label>%${num(level,0,100,'lampB'+i)}</label>
     ${['blink','breath'].includes(mode)?`<label>${tr('Сек.','Sec')}${num(period,1,15,'lampP'+i)}</label>`:''}`}
     </div>`
   }).join('')}</div>
   ${mapping?`<label>${tr('Охлаждение сопла до, °C','Nozzle cooldown target, °C')}${num(model.cool,30,90,'lampCool')}</label>`:
   `<p class="hint">${tr('Яркость ограничена настройками устройства. Температурный режим меняет синий цвет на выбранный по мере нагрева.','Device caps limit brightness. Temperature mode fades from blue to the selected color as the heater approaches its target.')}</p>`}
   <div class="lampActions panelActions"><button id="lampReset">${tr('Отменить','Revert')}</button><button id="lampSave">${demo?tr('Сохранить локально','Save locally'):tr('Сохранить индикацию','Save lighting')}</button></div></section></div>`;
  $('lampDevices').onclick=()=>{section='devices';render()};
  $('lampScenes').onclick=()=>{section='scenes';render()};
  $('lampScene').onchange=e=>{scene=e.target.value;follow=false;render()};
  $('lampFollow').onchange=e=>{follow=e.target.checked;render()};
  $('lampEnable').onchange=e=>{model.enabled=e.target.checked;mark()};
  if($('lampInherit'))$('lampInherit').onchange=e=>{
   if(e.target.checked)delete model.scenes[scene];else model.scenes[scene]=clone(entry());
   mark();render()
  };
  function bind(id,obj,k,refresh=false){
   let el=$(id);if(!el)return;
   el.oninput=()=>{
    if(el.type==='number'&&!el.checkValidity())return;
    obj[k]=el.type==='number'?el.valueAsNumber:el.value;
    mark();if(refresh)render();else paint()
   };
   el.onblur=()=>{if(el.type==='number')el.value=obj[k]}
  }
  bind('lampCool',model,'cool');
  roles.forEach((r,i)=>{
   $('lamp-'+r).onclick=()=>{
    const row=$('lampRow'+i);
    for(const node of root.querySelectorAll('.lampLine'))node.classList.toggle('chosen',node===row);
    row.scrollIntoView({block:'nearest'});row.querySelector('select').focus({preventScroll:true})
   };
   if(mapping){
    bind('lampDev'+i,model.zones[r],0,true);bind('lampIdx'+i,model.zones[r],1);bind('lampCap'+i,model.zones[r],2)
   }else{
    const row=$('lampRow'+i);
    if(inherited||!model.zones[r][0]){
     row.querySelectorAll('input,select').forEach(e=>e.disabled=true);
     if(!model.zones[r][0])row.querySelector('strong').textContent+=' · —';
    }
    ['Fx','Rgb','B','P'].forEach((tag,k)=>bind('lamp'+tag+i,entry()[r],k,k===0))
   }
  });
  $('lampReset').onclick=()=>{model=null;changed=false;message='';follow=false;read()};
  $('lampSave').onclick=()=>commit(false);
  $('lampTest').onclick=()=>commit(true);
  paint();buttons()
 }
 async function commit(test){
  if(savingLight)return;
  try{
   let seen=new Set();
   for(const [role,[name,index]] of Object.entries(model.zones)){
    if(!name)continue;
    const k=role==='camera'?'output_pin lights':'neopixel '+name;
    if(seen.has(k+':'+index)||model.enabled&&!(devices[k]>=index))throw Error(tr('Проверьте устройство и уникальность индексов','Check device and unique indices'));
    seen.add(k+':'+index)
   }
   if(model.enabled&&!seen.size)throw Error(tr('Выберите устройство','Select a device'));
   if(!test&&!demo&&model.enabled&&model.zones.camera[0]&&!confirm(tr('Подтвердите, что output_pin lights управляет только освещением камеры.','Confirm that output_pin lights controls only chamber lighting.')))return;
   savingLight=true;buttons();
   if(demo)localStorage.setItem(storeKey,JSON.stringify(model));
   else{
    const hex=Array.from(new TextEncoder().encode(JSON.stringify(model)),v=>v.toString(16).padStart(2,'0')).join('');
    await request('/printer/gcode/script',test?'KPM_LIGHTING_TEST REV='+rev+' STATE='+scene:'KPM_LIGHTING_SET REV='+rev+' DATA='+hex)
   }
   changed=false;message='';if(!demo)await sync();
  }catch(e){message=e.message}
  finally{savingLight=false;buttons()}
 }
 setInterval(paint,200);
 return {sync:read,redraw:render,page(id){document.querySelector('footer').hidden=id==='lighting';if(id==='lighting'){read();render()}}}
}
