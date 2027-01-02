// Presentation only. Never feed an outline back into collision or motion planning.
let mapHome=false,mapJob={},mapEnabled=false,mapKey='',mapReader=null,mapShape=null;
let mapZoom=1,mapCentre=null,mapFrame=null,mapDrag=null;
const mapHidden=new Set(),mapPref='kpm.home.map';
try{mapEnabled=localStorage.getItem(mapPref)==='1'}catch{}
function outlineReader(){
 const polygons=[],walls=[];
 let points=0,x,y,e=0,relative=false,absolute=true,outer=false,layer=0;
 function read(raw){
  if(raw.length>65536)return;
  if(/^;\s*(?:LAYER_CHANGE|CHANGE_LAYER|LAYER:\s*\d+)/i.test(raw))layer++;
  const feature=raw.match(/^;\s*(?:TYPE|FEATURE):\s*(.*)/i);
  if(feature)outer=/^(?:outer wall|external perimeter|wall-outer)\s*$/i.test(feature[1]);
  const cmd=raw.split(';',1)[0].trim().toUpperCase();
  if(cmd.startsWith('EXCLUDE_OBJECT_DEFINE')&&points<5000){
   const match=cmd.match(/\bPOLYGON\s*=\s*(\[.*\])/);
   if(match)try{
    const poly=JSON.parse(match[1]);
    if(poly.length>=3&&points+poly.length<=5000&&poly.every(p=>Array.isArray(p)&&p.length===2&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<10000))){
     polygons.push([...poly,poly[0]]);points+=poly.length
    }
   }catch{}
  }
  if(polygons.length||layer>1||walls.length>=6000)return;
  const op=cmd.split(/\s+/,1)[0];
  if(op==='M83'||op==='M82')relative=op==='M83';
  if(op==='G90'||op==='G91')absolute=op==='G90';
  if(!['G0','G1','G2','G3','G92'].includes(op))return;
  const d={};
  for(const [,k,v] of cmd.matchAll(/([XYEIJ])\s*([-+]?[\d.]+)/g))d[k]=Number(v);
  if(op==='G92'){e=d.E??e;x=d.X??x;y=d.Y??y;return}
  const a=absolute?d.X??x:x+(d.X||0),b=absolute?d.Y??y:y+(d.Y||0);
  const delta=d.E===undefined?0:relative||!absolute?d.E:d.E-e;
  if(outer&&delta>0&&[x,y,a,b].every(v=>Number.isFinite(v)&&Math.abs(v)<10000)){
   if(op==='G1'||op==='G0')walls.push([[x,y],[a,b]]);
   else if('I' in d||'J' in d){
    const cx=x+(d.I||0),cy=y+(d.J||0),r=Math.hypot(x-cx,y-cy);
    const start=Math.atan2(y-cy,x-cx),end=Math.atan2(b-cy,a-cx);
    let sweep=end-start;
    if(op==='G2'&&sweep>=0)sweep-=2*Math.PI;
    if(op==='G3'&&sweep<=0)sweep+=2*Math.PI;
    if(r>0&&r<10000)walls.push(Array.from({length:17},(_,j)=>[cx+r*Math.cos(start+sweep*j/16),cy+r*Math.sin(start+sweep*j/16)]))
   }
  }
  x=a;y=b;e+=delta
 }
 return {read,done:()=>layer>1||walls.length>=6000,shape:()=>({paths:polygons.length?polygons:walls,polygon:!!polygons.length})}
}
async function loadOutline(filename,signal){
 const parts=filename.split('/');
 if(parts.some(v=>!v||v==='..'||v==='.'||v.includes('\\')))return;
 const max=4194304,headers={Range:'bytes=0-'+(max-1)};
 if(key)headers['X-Api-Key']=key;
 const res=await fetch('/server/files/gcodes/'+parts.map(encodeURIComponent).join('/'),{headers,signal,redirect:'error',cache:'no-store'});
 if(!res.ok||!res.body)return;
 const reader=res.body.getReader(),dec=new TextDecoder(),outline=outlineReader();
 let carry='',size=0;
 try{
  while(size<max&&!outline.done()){
   const {done,value}=await reader.read();
   if(done){outline.read(carry);break}
   const chunk=value.subarray(0,max-size);size+=chunk.length;
   const lines=(carry+dec.decode(chunk,{stream:true})).split('\n');carry=lines.pop();
   if(carry.length>65536)break;
   for(const line of lines){outline.read(line);if(outline.done())break}
  }
 }finally{await reader.cancel().catch(()=>{});reader.releaseLock()}
 return outline.shape()
}
function mapView(){
 if(!mapFrame)return;
 const [x,y,w,h]=mapFrame;
 const [a,b]=mapCentre||[x+w/2,y+h/2];
 $('bedView').setAttribute('viewBox',[a-w/2/mapZoom,b-h/2/mapZoom,w/mapZoom,h/mapZoom].join(' '))
}
function mapPoint(ev){
 const svg=$('bedView'),pt=svg.createSVGPoint();
 pt.x=ev.clientX;pt.y=ev.clientY;
 return pt.matrixTransform(svg.getScreenCTM().inverse())
}
function mapScale(by,pt){
 if(!mapFrame)return;
 const [x,y,w,h]=mapFrame,[a,b]=mapCentre||[x+w/2,y+h/2],old=mapZoom;
 mapZoom=Math.max(1,Math.min(12,old*by));
 if(mapZoom===1)mapCentre=null;
 else if(pt)mapCentre=[pt.x+(a-pt.x)*old/mapZoom,pt.y+(b-pt.y)*old/mapZoom];
 mapView()
}
$('bedFit').onclick=()=>mapScale(0);
$('bedPlus').onclick=()=>mapScale(1.5);
$('bedMinus').onclick=()=>mapScale(1/1.5);
$('bedView').onwheel=ev=>{ev.preventDefault();mapScale(ev.deltaY>0 ? .8 : 1.25,mapPoint(ev))};
$('bedView').onpointerdown=ev=>{
 $('bedView').setPointerCapture(ev.pointerId);mapDrag=mapPoint(ev);
 $('bedXY').textContent='X '+mapDrag.x.toFixed(1)+' · Y '+(-mapDrag.y).toFixed(1)
};
$('bedView').onpointermove=ev=>{
 const pt=mapPoint(ev);
 $('bedXY').textContent='X '+pt.x.toFixed(1)+' · Y '+(-pt.y).toFixed(1);
 if(mapDrag&&mapZoom>1){
  const [x,y,w,h]=mapFrame,[a,b]=mapCentre||[x+w/2,y+h/2];
  mapCentre=[a+mapDrag.x-pt.x,b+mapDrag.y-pt.y];mapView()
 }
};
$('bedView').onlostpointercapture=()=>mapDrag=null;
$('bedToggle').onclick=()=>{
 mapEnabled=!mapEnabled;
 try{localStorage.setItem(mapPref,mapEnabled?'1':'0')}catch{}
 renderBedMap()
};
function renderBedMap(){
 const t=(ru,en)=>language==='en'?en:ru;
 $('bedPanel').hidden=!mapEnabled;
 $('bedToggle').textContent=mapEnabled?t('Скрыть карту','Hide map'):t('Показать карту','Show map');
 $('bedToggle').setAttribute('aria-expanded',String(mapEnabled));
 if(!mapEnabled||!mapHome||!orig){
  if(mapReader){mapReader.abort();mapReader=null;mapKey=''}
  return
 }
 const running=['printing','paused'].includes(mapJob.state)||live?.active||!!(live?.busy&&live?.cycle?.time&&!live.cycle.ok&&!live.cycle.error);
 const last=!running&&!result&&!dirty&&live.cycle?.ok&&!!(live.cycle?.tap_xy||live.cycle?.parking);
 const useCycle=running||last;
 const stale=running&&!live.active&&!live.busy&&live.cycle?.ok;
 const cycle=useCycle&&!stale?live.cycle||{}:{};
 const job=running&&['printing','paused'].includes(mapJob.state)&&mapJob.filename||'';
 const id=job?JSON.stringify([job,cycle.time]):'';
 if(id!==mapKey){
  mapReader?.abort();mapReader=null;mapKey=id;mapShape=null;
  if(job){
   const ctrl=mapReader=new AbortController();
   loadOutline(job,ctrl.signal).catch(()=>null).then(shape=>{
    if(!ctrl.signal.aborted){mapReader=null;mapShape=shape;renderBedMap()}
   })
  }
 }
 const r=running&&!stale?live.route||{}:useCycle?{}:result||{},n=useCycle?k=>live.settings[k]:readField;
 const p=useCycle?live.settings:draftGeometry(),f=frame(p);
 if(!Number.isFinite(f.span)){$('bedView').innerHTML='';$('bedLayers').replaceChildren();$('bedLayers').dataset.signature='';return}
 const bounds=cycle.bounds||r.bounds,shape=running?mapShape:r.outline;
 const plan=!useCycle&&bounds?estimate(bounds,r.first||bounds,n):{};
 const scan=n('sensor')===7?[]:(cycle.scan_bounds||cycle.area||plan.mesh||live.machine?.region||[]).slice(0,4);
 const tap=useCycle?(cycle.tap_actual_xy||cycle.tap_xy||cycle.tap_plan_xy):
  n('tap')&&n('sensor')<=2&&(plan.ref||[n('ref_x'),n('ref_y')]);
 const local=useCycle?cycle.tap_local:plan.local;
 const fallback=useCycle?cycle.tap_local_requested&&!local:plan.wanted&&!local;
 const target=local?t('центр задания','job center'):fallback?t('возврат к штатной точке','standard point fallback'):'';
 const phase=useCycle?(cycle.tap_actual_xy?t('факт','actual'):cycle.tap_xy?t('касание','contact'):t('план','planned')):
  plan.ref?t('предпросмотр','preview'):t('настройки','configured');
 const tapLabel=['Tap',phase,target].filter(Boolean).join(' · ');
 const tracks=useCycle?(cycle.tracks||(cycle.line?[cycle.line]:[])):plan.tracks||[];
 const xy=arr=>arr.map(v=>+v.toFixed(2)).join(' / ');
 const rows=[],k=f.span/90;
 function layer(id,label,color,svg,detail){
  if(!svg)return;
  rows.push({id,label,color,svg,detail})
 }
 let grid=rectangle(work(p),ink[0],.06);
 for(let i=1;i<10;i++){
  const [x,y,a,b]=work(p),u=x+p.bed_w*i/10,v=y+p.bed_d*i/10;
  grid+='<path d="M'+u+' '+(-y)+'V'+(-b)+' M'+x+' '+(-v)+'H'+a+'" stroke="var(--line)" stroke-width=".6" vector-effect="non-scaling-stroke"/>'
 }
 layer('bed',t('Стол','Bed'),ink[0],grid,p.bed_w+' × '+p.bed_d+' mm');
 if(scan.length===4)layer('mesh',t('Область сканирования','Scan area'),'#408de8',rectangle(scan,'#408de8',.09,'6 4'),xy(scan));
 layer('bin',t('Корзина','Bucket'),'#a58bf8',rectangle(p.side>=2?[p.bx-k,p.bmin,p.bx+k,p.bmax]:[p.bmin,p.by-k,p.bmax,p.by+k],'#a58bf8',.75),'X '+p.bx+' · Y '+p.by);
 layer('brush',t('Щётка','Brush'),ink[3],rectangle([p.left,p.front,p.right,p.back],ink[3],.8),xy([p.left,p.front,p.right,p.back]));
 if(shape?.paths?.length){
  const d=shape.paths.map(row=>'M'+row.map(([x,y])=>x+','+(-y)).join('L')).join('');
  layer('model',t('Контур модели','Model outline'),'#d99928','<path d="'+d+'" stroke="#d99928" stroke-width="1.6" vector-effect="non-scaling-stroke" fill="'+(shape.polygon?'#d99928':'none')+'" fill-opacity=".12"/>',shape.polygon?t('Полигоны объектов','Object polygons'):t('Внешние стенки первого слоя','First-layer outer walls'))
 }else if(bounds)layer('model',t('Габариты модели','Model bounds'),'#d99928',rectangle(bounds,'#d99928',.09,'3 4'),xy(bounds));
 if(tracks.length)layer('purge',t('Линия продувки','Purge line'),'#ed589c',tracks.map(([a,b,c,d])=>pathXY([[a,b],[c,d]],'#ed589c')).join(''),tracks.length+' × '+n('line_length')+' mm'+(running&&!cycle.volume?t(' · план',' · planned'):''));
 const park=parkingView(p,last?cycle.park_file:r,n,live?.machine);
 if(park){
  const actual=useCycle&&cycle.parking;
  const label=t('Парковка','Parking');
  if(actual?.ok)layer('parking',label,'#0aa8bb','<circle cx="'+actual.xy[0]+'" cy="'+(-actual.xy[1])+'" r="4" fill="#0aa8bb"/>',xy(actual.xy)+' · Z'+actual.z.toFixed(2));
  else layer('parking',label,'#0aa8bb',actual?.reason?' ':park.svg||' ',actual?.reason||park.detail)
 }
 if(tap&&tap.every(Number.isFinite))layer('tap',tapLabel,'#f16c3c','<circle cx="'+tap[0]+'" cy="'+(-tap[1])+'" r="'+k+'" fill="#f16c3c" stroke="currentColor" vector-effect="non-scaling-stroke"/>','X '+Number(tap[0].toFixed(4))+' · Y '+Number(tap[1].toFixed(4)));
 $('bedSource').textContent=running?t('Текущая печать','Current print'):last?t('Последняя подготовка','Last preparation'):result?t('Предпросмотр файла','File preview'):t('Геометрия принтера','Printer geometry');
 $('bedFile').textContent=job||(!running&&result?.name)||'';
 if(running&&!tap&&n('tap')&&n('sensor')<=2)$('bedFile').textContent+=' · '+t('Ожидание координат Tap','Waiting for Tap coordinates');
 if(!last&&!shape?.paths?.length&&!bounds)$('bedFile').textContent+=' '+(running?t('Контур пока недоступен','Outline unavailable'):t('Выберите файл в разделе «Анализ G-кода».','Select a file in G-code analysis.'));
 const svg=$('bedView'),legend=$('bedLayers');
 mapFrame=f.view.split(' ').map(Number);mapView();
 svg.innerHTML=rows.map(o=>'<g data-layer="'+o.id+'" opacity="'+(mapHidden.has(o.id)?0:1)+'"><title>'+o.label+' · '+o.detail+'</title>'+o.svg+'</g>').join('');
 const signature=JSON.stringify(rows.map(o=>[o.id,o.label,o.detail]));
 if(legend.dataset.signature===signature)return;
 legend.dataset.signature=signature;legend.replaceChildren();
 for(const o of rows){
  const b=document.createElement('button');b.type='button';b.style.setProperty('--swatch',o.color);
  b.append(node('span',o.label),node('small',o.detail));
  b.setAttribute('aria-pressed',String(!mapHidden.has(o.id)));
  b.onclick=()=>{
   if(mapHidden.has(o.id))mapHidden.delete(o.id);else mapHidden.add(o.id);
   b.setAttribute('aria-pressed',String(!mapHidden.has(o.id)));
   svg.querySelector('[data-layer="'+o.id+'"]').setAttribute('opacity',mapHidden.has(o.id)?0:1)
  };
  legend.append(b)
 }
}
