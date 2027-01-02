let cursor=null,drag=null;
const ink=['#8298b0','#f29938','#a58bf8','#15b590','#489ef1'];
function frame(p){
 const [x,y,u,v]=work(p),m=live?.machine,wide=p.side>=2;
 const a=Math.min(x,p.left,p.bx,wide?p.bx:p.bmin,m?.lo?.[0]??x),b=Math.min(y,p.front,p.by,wide?p.bmin:p.by,m?.lo?.[1]??y);
 const c=Math.max(u,p.right,p.bx,wide?p.bx:p.bmax,m?.hi?.[0]??u),d=Math.max(v,p.back,p.by,wide?p.bmax:p.by,m?.hi?.[1]??v);
 const span=Math.max(c-a,d-b,1),pad=.12*span;
 return {a,b,c,d,span,view:[a-pad,-d-pad,c-a+2*pad,d-b+2*pad].join(' ')}
}
function rectangle(b,color,alpha=.12,dash=''){
 const [x,y,r,t]=b;
 if(!b.every(Number.isFinite)||x>=r||y>=t)return '';
 return '<rect x="'+x+'" y="'+(-t)+'" width="'+(r-x)+'" height="'+(t-y)+'" vector-effect="non-scaling-stroke" fill="'+color+'" fill-opacity="'+alpha+'" stroke="'+color+'" stroke-width="1.5" stroke-dasharray="'+(dash||'none')+'"/>'
}
function pathXY(pts,color,dash='none'){
 if(!pts.flat().every(Number.isFinite))return '';
 return '<polyline points="'+pts.map(([x,y])=>x+','+(-y)).join(' ')+'" vector-effect="non-scaling-stroke" stroke="'+color+'" stroke-width="2" fill="none" stroke-dasharray="'+dash+'"/>'
}
function leg(p,[x,y]){
 const a=p.waypoint_x,b=p.waypoint_y;
 return [[x,y],...[[[a,y],[a,p.by]],[[x,b],[p.bx,b]],[],[[a,b]]][p.approach],[p.bx,p.by]]
}
function beamBox(p,f,lo,hi){return p.axis?[lo,f.b,hi,f.d]:[f.a,lo,f.c,hi]}
function baseDrawing(p,f){
 const [x,y,u,v]=work(p),m=live?.machine,k=f.span/36;
 let svg=rectangle([x,y,u,v],ink[0],.09);
 if(m?.lo)svg+=rectangle([...m.lo.slice(0,2),...m.hi.slice(0,2)],'var(--dim)',0,'3 4');
 for(let i=1;i<10;i++){
  const a=x+i*p.bed_w/10,b=y+i*p.bed_d/10;
  svg+='<path d="M'+a+' '+(-y)+'V'+(-v)+' M'+x+' '+(-b)+'H'+u+'" stroke="var(--line)" stroke-width=".5" fill="none"/>'
 }
 svg+=rectangle([p.left,p.front,p.right,p.back],ink[3],.65);
 svg+=rectangle(p.side>=2?[p.bx-k/4,p.bmin,p.bx+k/4,p.bmax]:[p.bmin,p.by-k/4,p.bmax,p.by+k/4],ink[4],.65);
 return svg+'<g font-size="'+k+'" fill="var(--dim)" text-anchor="middle"><text x="'+((x+u)/2)+'" y="'+(-f.b+k*2.7)+'">X · '+x+' … '+u+' мм</text><text x="'+((x+u)/2)+'" y="'+(-f.d-k*1.7)+'">Y · '+y+' … '+v+' мм</text></g>'
}
function headAt(p,f,[x,y]){
 const g=p.gap,q=p.axis?x:y;
 return (p.beam?rectangle(beamBox(p,f,q-p.beam_lo-g,q+p.beam_hi+g),ink[2],.22)+rectangle(beamBox(p,f,q-p.beam_lo,q+p.beam_hi),ink[2],.19):'')+
 rectangle([x-p.head_l-g,y-p.head_f-g,x+p.head_r+g,y+p.head_rear+g],ink[1],.13,'4 3')+
 rectangle([x-p.head_l,y-p.head_f,x+p.head_r,y+p.head_rear],ink[1],.24)+
 '<circle cx="'+x+'" cy="'+(-y)+'" r="'+f.span/90+'" stroke="var(--text)" fill="var(--accent)"/>'
}
function clampXY([x,y],f){
 const m=live?.machine;
 return [Math.max(m?.lo?.[0]??f.a,Math.min(x,m?.hi?.[0]??f.c)),Math.max(m?.lo?.[1]??f.b,Math.min(y,m?.hi?.[1]??f.d))]
}
function eddyRegion(p,m){
 if(!m?.eddy_offset||!m.lo||!m.hi)return null;
 const field=work(p);
 return field.map((v,i)=>{
  const j=i%2,off=m.eddy_offset[j],reserve=5+(j===0?(m.overshoot||0):0);
  return i<2?Math.ceil(Math.max(v+10,m.lo[j]+off+reserve)):Math.floor(Math.min(v-10,m.hi[j]+off-reserve))
 })
}
function drawMachine(){
 const p=draftGeometry(),m=live?.machine;
 for(const k of ['bz','station_z'])$(k).min=m?.lo?.[2]??-1000;
 const range=eddyRegion(p,m);
 $('eddyRange').textContent=!p.sensor&&range&&range[0]<range[2]&&range[1]<range[3]?
 'Расчётная область Eddy · '+range.join(' / ')+' мм · '+(m.local_capable?'Локальный Tap доступен':'Только штатная точка')+' · Проверьте края, зажимы и развороты. Настройки Klipper не меняются.':'';
 $('limits').textContent=m?.lo?['X','Y','Z'].map((k,i)=>k+' '+m.lo[i]+' … '+m.hi[i]).join(' · ')+' мм · Карта '+(m.region?.join(' / ')||'—')+' · Привязка '+(m.ref?.join(' / ')||'—'):'Нет данных Klipper. Используются введённые размеры.';
 for(const [keys,visible] of [[['beam_lo','beam_hi','beam_z','axis'],p.beam],[['waypoint_x'],[0,3].includes(p.approach)],[['waypoint_y'],[1,3].includes(p.approach)],[['tap','ref_x','ref_y','trim'],p.sensor<=2],[['eddy_temp','rapid','tolerance','retries','drift_max'],!p.sensor],[['adaptive','pitch','border','grid_min','grid_max'],p.sensor!==7],[['local_tap'],!p.sensor&&readField('adaptive')&&readField('tap')]]){
  for(const key of keys){const row=$(key).closest?.('.row');if(row)row.hidden=!visible}
 }
 for(const key of parkKeys.slice(1)){
  const line=$(key).closest?.('.row'),mode=readField('park_mode');
  if(line)line.hidden=!readField('park')||(['park_x','park_y'].includes(key)&&mode!==3)||(key==='park_edge'&&![1,2,4].includes(mode))
 }
 const panel=$('ztemp').closest?.('section');if(panel)panel.hidden=p.sensor>2;
 if(!Object.values(p).every(v=>typeof v==='boolean'||Number.isFinite(v))||p.bed_w<=0||p.bed_d<=0){
  $('geoWarning').textContent='Проверьте размеры и координаты.';$('xy').innerHTML='';$('slice').innerHTML='';return
 }
 const f=frame(p),z=sweep(p);
 cursor=clampXY(cursor||[p.bed_x+p.bed_w/2,p.bed_y+p.bed_d/2],f);
 const [x,y]=cursor;
 $('xy').setAttribute('viewBox',f.view);
 $('xy').innerHTML=baseDrawing(p,f)+rectangle(z.head,ink[1],.06,'6 4')+(p.beam?rectangle(beamBox(p,f,...z.beam),ink[2],.08,'5 4'):'')+pathXY(leg(p,cursor),'var(--accent)','5 4')+headAt(p,f,cursor);
 $('drawInfo').textContent='Сопло X '+x.toFixed(1)+' · Y '+y.toFixed(1)+' мм   /   Поле '+p.bed_w+' × '+p.bed_d+' мм';
 const horizontal=p.axis===1,q=horizontal?x:y,l=horizontal?p.head_l:p.head_f,r=horizontal?p.head_r:p.head_rear;
 const from=horizontal?f.a:f.b,to=horizontal?f.c:f.d,origin=horizontal?p.bed_x:p.bed_y;
 const h=p.wz,bar=h+p.beam_z,size=f.span/36,top=Math.max(size*6,bar+size*3,p.clearance+size);
 $('sliceTitle').textContent='Разрез '+(horizontal?'XZ':'YZ')+' · при Z '+h+' мм';
 $('slice').setAttribute('viewBox',[from-size*3,-top,to-from+size*6,top+size*3].join(' '));
 $('slice').innerHTML=rectangle([origin,-size*.7,origin+(horizontal?p.bed_w:p.bed_d),0],ink[0],.42)+
 rectangle([q-l-p.gap,h,q+r+p.gap,h+size*2],ink[1],.18,'4 3')+
 (p.beam?rectangle([q-p.beam_lo,bar,q+p.beam_hi,bar+size*1.2],ink[2],.5):'')+
 pathXY([[from,p.station_z],[to,p.station_z]],ink[3],'4 4')+
 pathXY([[q-size*.6,h+size],[q,h],[q+size*.6,h+size]],ink[1])+
 '<text x="'+origin+'" y="'+size*2+'" font-size="'+size+'" fill="var(--dim)">Z0 · переход '+p.station_z+' мм'+(p.beam?' · низ балки '+bar.toFixed(2)+' мм':'')+'</text>';
 const errors=[];
 if(!station(p)||!outside(p))errors.push('Проверьте границы станции и сторону стола.');
 if(!measured(p))errors.push('Не все вылеты измерены. Спуск заблокирован.');
 if(m?.lo){
  const wide=p.side>=2;
  const points=[...leg(p,cursor),[p.left,p.front],[p.right,p.back],...[p.bmin,p.bmax].map(v=>wide?[p.bx,v]:[v,p.by])];
  if(points.some(pt=>pt.some((v,i)=>v<m.lo[i]||v>m.hi[i]))||[p.clearance,p.station_z,p.wz,p.bz].some(v=>v<m.lo[2]||v>m.hi[2]))errors.push('Координаты вне хода принтера.')
 }
 $('geoWarning').textContent=errors.join(' ')||'Пунктирные области у станции показывают запас при спуске. Для проверки детали откройте анализ G-кода.';
 $('geoWarning').style.color=errors.length?'var(--warning)':'var(--dim)'
}
function pointAt(e){
 const svg=$('xy'),pt=svg.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;
 const v=pt.matrixTransform(svg.getScreenCTM().inverse());
 cursor=[v.x,-v.y];drawMachine()
}
$('xy').onpointerdown=e=>{drag=e.pointerId;$('xy').setPointerCapture(drag);pointAt(e)};
$('xy').onpointermove=e=>{if(drag===e.pointerId)pointAt(e)};
$('xy').onlostpointercapture=$('xy').onpointercancel=$('xy').onpointerup=()=>{drag=null};
$('center').onclick=()=>{cursor=null;drawMachine()};
$('atBin').onclick=()=>{cursor=[readField('bx'),readField('by')];drawMachine()};
$('atBrush').onclick=()=>{cursor=[(readField('left')+readField('right'))/2,(readField('front')+readField('back'))/2];drawMachine()};
$('useLimits').onclick=()=>{
 const {lo,hi}=live.machine;
 for(const [k,v] of Object.entries({bed_x:lo[0],bed_y:lo[1],bed_w:hi[0]-lo[0],bed_d:hi[1]-lo[1]}))$(k).value=v;
 $('finish').checked=false;cursor=null;$('controls').oninput()
};
$('useRef').onclick=()=>{[$('ref_x').value,$('ref_y').value]=live.machine.ref;$('finish').checked=false;$('controls').oninput()};
function estimate(b,first,n){
 const region=live?.machine?.region;
 if(region?.length!==4||n('sensor')===7)return {};
 const physical=work(draftGeometry()),[A,B,C,D]=region.map((v,i)=>i<2?Math.max(v,physical[i]):Math.min(v,physical[i])),[x,y,r,t]=b,d=n('line_dist')+1,len=n('line_length'),mode=n('line_mode');
 const X=Math.max(A+3,Math.min(C-3-len,(x+r-len)/2)),Y=Math.max(B+3,Math.min(D-3-len,(y+t-len)/2));
 const dist=w=>Math.hypot(w.at(-1)[2]-first[0],w.at(-1)[3]-first[1]);
 const count=Math.max(1,Math.min(3,n('line_passes')||1));
 const tracks=[[X,B+3,0,1],[x-d,Y,-1,0],[r+d,Y,1,0],[X,y-d,0,-1],[X,t+d,0,1]]
 .filter((_,i)=>mode===4||mode===i+1&&mode<4)
 .map(([l,h,dx,dy])=>Array.from({length:count},(_,i)=>{
  const step=i*(n('line_width')+.5),a=l+step*dx,c=h+step*dy,u=a+Math.abs(dy)*len,v=c+Math.abs(dx)*len;
  return i%2?[u,v,a,c]:[a,c,u,v]
 })).filter(rows=>rows.every(([a,c,u,v])=>Math.min(a,u)>=A+2&&Math.max(a,u)<=C-2&&Math.min(c,v)>=B+2&&Math.max(c,v)<=D-2&&
 (Math.max(a,u)<=x-d||Math.min(a,u)>=r+d||Math.max(c,v)<=y-d||Math.min(c,v)>=t+d)))
 .sort((a,c)=>dist(a)-dist(c))[0]||[];
 const stripe=tracks[0],box=tracks.reduce(([a,c,u,v],[l,h,f,j])=>[Math.min(a,l,f),Math.min(c,h,j),Math.max(u,l,f),Math.max(v,h,j)],b);
 const m=live.machine,base=m.ref||[(region[0]+region[2])/2,(region[1]+region[3])/2];
 let mesh=region.slice(),ref=base,local=false;
 const wanted=n('local_tap')&&n('tap')&&!n('sensor')&&n('adaptive');
 const low=n('grid_min'),high=Math.min(n('grid_max'),m.algorithm==='lagrange'?5:31);
 if(n('adaptive')&&low<=high&&box.every((v,i)=>i<2?v>=region[i]:v<=region[i])){
  const candidate=[0,1].map(i=>Math.floor((b[i]+b[i+2])*500+.5)/1000);
  if(wanted&&m.local_capable&&candidate.every((v,i)=>
   v>=Math.max(m.lo[i]+2,region[i]+1)&&v<=Math.min(m.hi[i]-2,region[i+2]-1)&&
   [v,v+m.eddy_offset[i]].every(z=>z>=physical[i]+10&&z<=physical[i+2]-10))){
    ref=candidate;local=true
  }
  if(ref.every((v,i)=>region[i]<=v&&v<=region[i+2])){
   const bounds=box.map((v,i)=>i<2?Math.max(region[i],Math.floor(Math.min(ref[i]-10,v-n('border')))):Math.min(region[i],Math.ceil(Math.max(ref[i-2]+10,v+n('border')))));
   const counts=[0,1].map(i=>Math.max(low,Math.min(high,2*Math.ceil((bounds[i+2]-bounds[i])/(2*n('pitch')))+1)));
   if(counts.every((v,i)=>bounds[i+2]-bounds[i]>=v-1))mesh=[...bounds,...counts]
  }
 }
 if(mesh.length===4){ref=base;local=false}
 return {mesh,stripe,ref,local,wanted,tracks}
}
function scanEstimate(mesh,m,rapid){
 if(!m?.grid||m.grid.length!==2||!(m.speed>0))return '';
 const full=[...m.region,...m.grid],method='BED_MESH_CALIBRATE METHOD='+(rapid?'rapid_scan':'scan');
 const model=([x,y,u,v,a,b])=>((u-x+2*(rapid?m.overshoot||0:0))*b+v-y)/m.speed+
    (rapid ? .15*(b-1) : .15*a*b);
 const ratios=(live.stats?.runs||[]).filter(r=>r.ok&&r.scan_seconds>0&&r.scan_method===method&&
    Array.isArray(r.scan_full)&&r.scan_full.join()===full.join()&&r.scan_speed===m.speed)
    .map(r=>r.scan_seconds/model(r.area||full)).filter(x=>Number.isFinite(x)&&x>0).sort((a,b)=>a-b);
 const scale=ratios.length?ratios[Math.floor(ratios.length/2)]:1;
 const std=model(full)*scale,t=mesh.length===6?model(mesh)*scale:std;
 const delta=std-t;
 return (rapid?'Rapid Scan':'Scan')+' ≈ '+t.toFixed(1)+' с · Штатная карта ≈ '+std.toFixed(1)+' с · '+
  (delta>=0?'Экономия':'Дольше на')+' '+Math.abs(delta).toFixed(1)+' с ('+Math.round(100*Math.abs(delta)/std)+' %) · '+
  (ratios.length?'По истории':'Оценка без истории')+' · Один проход без прогрева и Tap.'
}
function parkingView(p,r,n,m){
 const t=(ru,en)=>language==='en'?en:ru;
 if(!n('park')||!r?.bounds||!r.last?.every(Number.isFinite))return null;
 const skip=reason=>({detail:reason,svg:'',blocked:true});
 const lo=m?.lo,hi=m?.hi,mode=n('park_mode'),edge=n('park_edge');
 const z=Math.max(r.end_z+n('park_lift'),n('park_min'),p.clearance);
 if(!Number.isFinite(z)||r.end_z<r.top-.001)return skip(t('Конечный Z ниже детали','End Z below print'));
 if(hi&&z>hi[2]-.1)return skip(t('Недостаточно хода Z','Insufficient Z travel'));
 let dest=[p.bx,p.by];
 if(mode===3)dest=[n('park_x'),n('park_y')];
 else if(mode){
  if(!lo||!hi)return skip(t('Нужны пределы Klipper','Klipper limits required'));
  const x=lo[0]+edge,y=lo[1]+edge,u=hi[0]-edge,v=hi[1]-edge;
  if(x>u||y>v)return skip(t('Большой отступ','Inset too large'));
  const corners=[[x,v],[u,v],[x,y],[u,y]], [a,b,c,d]=r.bounds;
  const distance=([i,j])=>Math.hypot(Math.max(a-i,i-c,0),Math.max(b-j,j-d,0));
  dest=mode===4?corners.reduce((best,item)=>distance(item)>distance(best)?item:best):corners[mode-1]
 }
 const [x,y]=dest,points=leg({...p,bx:x,by:y},r.last);
 if(!points.flat().every(Number.isFinite)||lo&&hi&&points.some(pt=>pt.some((v,i)=>v<lo[i]||v>hi[i])))return skip(t('За пределами хода','Outside travel'));
 const after=n('finish')&&n('park_after')&&r.ok;
 if(n('finish')&&!n('park_skip')&&!n('park_after'))return null;
 const color='#0aa8bb';
 const svg=(after?'':pathXY(points,color,'6 4'))+'<circle cx="'+x+'" cy="'+(-y)+'" r="4" fill="'+color+'" stroke="currentColor"/>';
 let detail='X'+x+' Y'+y+' · Z≈'+Number(z.toFixed(2));
 if(n('finish'))detail+=' · '+(after?t('после щётки','after wipe'):t('при пропуске','if skipped'));
 if(!hi)detail+=' · '+t('без проверки хода','limits unknown');
 return {svg,detail,points,z}
}
function drawPlan(n){
 const p=draftGeometry(),f=frame(p);
 if(result&&result.snapshot!==JSON.stringify(p)){
  result=null;$('report').textContent='Геометрия изменилась. Повторите проверку.';$('backLive').hidden=true
 }
 if(!Number.isFinite(f.span)){$('drawing').innerHTML='';$('verdict').textContent='Проверьте координаты.';return}
 const r=result||live?.route||{},zone=sweep(p),step=Number($('routeStep').value)||0;
 let img=baseDrawing(p,f)+rectangle(zone.head,ink[1],.14),conflict='';
 if(p.beam)img+=rectangle(beamBox(p,f,...zone.beam),ink[2],.15);
 $('analysisSvg').setAttribute('viewBox',f.view);
 $('meshPlan').textContent=$('scanTime').textContent='';$('planned').textContent='';$('extent').textContent='';
 if(r.bounds){
  const {mesh,stripe,ref,local,wanted,tracks}=estimate(r.bounds,r.first||r.bounds,n);
  if(mesh)img+=rectangle(mesh.slice(0,4),'#569cf9',0,'5 3');
  if(mesh){
   const tap=n('tap')&&n('sensor')<=2&&live.machine.ref;
   $('meshPlan').textContent='XY · '+mesh.slice(0,4).join(' / ')+' мм'+(tap?' · '+(local?'Локальный Tap':wanted?'Tap · возврат к штатной точке':'Tap')+' X'+ref[0]+' Y'+ref[1]:'');
   if(tap)img+='<circle cx="'+ref[0]+'" cy="'+(-ref[1])+'" r="'+f.span/80+'" stroke="var(--text)" fill="#f29938"/>';
   if(!n('sensor'))$('scanTime').textContent=scanEstimate(mesh,live.machine,n('rapid'))
  }
  if(stripe){
   for(const [a,b,c,d] of tracks){
    img+=pathXY([[a,b],[c,d]],'#ed589c');
    conflict||=clash(zone,Math.min(a,c),Math.min(b,d),Math.max(a,c),Math.max(b,d),n('line_height'))
   }
  }
  $('planned').textContent=(r.preset||r.material||'Материал не определён')+' · '+(!mesh?'Нет границ карты для предпросмотра':mesh.length>4?'Карта '+mesh[4]+' × '+mesh[5]:'Штатная карта')+' · '+(stripe?'Линия '+n('line_length')+' мм':n('line_mode')===5?'Корзина':n('line_mode')?'Линия пропущена':'Без продувки');
  const paths=(r.segments||[]).map(([a,b,c,e,arc])=>'M'+a+' '+(-b)+(arc?'H'+c+'V'+(-e)+'H'+a+'Z':'L'+c+' '+(-e))).join('');
  img+=rectangle(r.bounds,'var(--good)',.07)+'<path stroke="var(--good)" opacity=".7" stroke-width=".55" fill="none" d="'+paths+'"/>';
  $('extent').textContent='Задание · '+r.bounds.map(v=>v.toFixed(1)).join(' / ')+' мм · верх Z '+r.top.toFixed(2)+' мм'
 }
 const allowed=r.ok&&measured(p)&&outside(p)&&!conflict&&(!dirty||result);
 const start=r.last?.every(Number.isFinite)?r.last:[p.bed_x+p.bed_w/2,p.bed_y+p.bed_d/2];
 let points=leg(p,start);
 const idx=Math.min(step||6,allowed?6:4);
 if(idx<4)points=points.slice(0,Math.min(points.length,Math.max(1,idx)));
 if(idx===6){
  const vertical=p.side>=2;
  const w=(vertical?p.back-p.front:p.right-p.left)-2*p.margin,d=vertical?p.right-p.left:p.back-p.front;
  if(w>0&&d>0&&n('cycles')<=8){
   const pts=wearPath(brushPoints(n('pattern'),n('cycles'),w,d),d);
   points.push(...pts.map(([x,y])=>vertical?[p.right-y,p.front+p.margin+x]:[p.left+p.margin+x,p.back-y]))
  }
 }
 const park=parkingView(p,r,n,live?.machine);
 if(park)$('extent').textContent+=(language==='en'?' · Parking · ':' · Парковка · ')+park.detail;
 if(n('finish')||!n('park'))img+=pathXY(points,'var(--accent)','4 2');
 if(park)img+=park.svg;
 if(step&&(!n('park')||n('finish')))img+=headAt(p,f,points.at(-1));
 $('drawing').innerHTML=img;
 $('bands').textContent='Зона головы с запасом · '+zone.head.map(v=>v.toFixed(1)).join(' / ')+' мм'+(p.beam?' · порог балки Z '+zone.floor.toFixed(2):' · балка отключена');
 $('stepName').textContent=['Обзор','Подъём','Подход','Подход','Над корзиной','Спуск','Проход по щётке'][step]+(!r.last?' · условный старт из центра':'')+(step>=5&&!allowed?' · спуск запрещён':'');
 $('verdict').textContent=conflict?'Спуск заблокирован · линия продувки и '+conflict:!measured(p)?'Спуск заблокирован · нет размеров':dirty&&!result?'Для новых настроек повторите анализ.':r.reason||'Выберите файл для проверки';
 $('verdict').style.color=allowed?'var(--good)':'var(--warning)'
}
