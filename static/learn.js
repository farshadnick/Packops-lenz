'use strict';
const $=id=>document.getElementById(id);
const fa=n=>new Intl.NumberFormat('fa-IR').format(n);
const el=(tag,txt='',cls='')=>{let e=document.createElement(tag);if(txt)e.textContent=txt;if(cls)e.className=cls;return e};
const NS='http://www.w3.org/2000/svg';
function sv(tag,attrs={},parent){const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));if(parent)parent.append(e);return e}
function svgText(parent,txt,x,y,cls,attrs={}){const t=sv('text',{x,y,class:cls,'text-anchor':'middle',...attrs},parent);t.textContent=txt;return t}
const colors={gold:['#aa8751','#715836','#4c3b28'],blue:['#6288bd','#3b5884','#294060'],mint:['#55967e','#356e60','#254d47'],red:['#bd6b6b','#854b51','#5a3743'],slate:['#596c89','#37485f','#29364b']};
const TYPES={code:'کد یا Artifact',chip:'موتور پردازش / Runtime',server:'سرویس یا میزبان',app:'برنامه ساخته شده',platform:'مرز اجرا و منابع',tile:'واحد داده یا وضعیت',browser:'کلاینت مرورگر',packet:'درخواست یا پیام',db:'ذخیره‌ساز پایدار',cache:'ذخیره‌ساز موقت',queue:'صف یا Stream',lock:'کنترل دسترسی'};
const chap={software:['01','مبانی نرم‌افزار'],web:['02','مبانی وب'],database:['03','پایگاه داده'],cache:['04','کش'],messaging:['05','پیام‌رسانی'],architecture:['06','معماری نرم‌افزار'],workflow:['07','فرایند توسعه'],capstone:['08','پروژهٔ نهایی']};
const reduce=matchMedia('(prefers-reduced-motion: reduce)');
let lessons=[],li=0,si=0,done=new Set();
let flowIndex=0,flowTimer=null,flowPaused=false;
try{done=new Set(JSON.parse(localStorage.getItem('packops-visual-progress')||'[]'))}catch{}
function polygon(g,pts,fill,cls=''){return sv('polygon',{points:pts.map(p=>p.join(',')).join(' '),fill,class:cls,stroke:'#101a28','stroke-width':1.5,'stroke-linejoin':'round'},g)}
function prism(g,x,y,w,d,h,pal,shadow=true){
 const topY=y-h;const t=[[x,topY-d/2],[x+w/2,topY],[x,topY+d/2],[x-w/2,topY]];
 const b=[[x,y-d/2],[x+w/2,y],[x,y+d/2],[x-w/2,y]];
 if(shadow)sv('ellipse',{cx:x,cy:y+d/2+2,rx:w*.55,ry:Math.max(9,d*.17),fill:'#040914',opacity:.45},g);
 polygon(g,[t[3],t[2],b[2],b[3]],pal[1],'surface');
 polygon(g,[t[2],t[1],b[1],b[2]],pal[2],'surface');
 polygon(g,t,pal[0],'surface');
 sv('polyline',{points:[t[3],t[2],t[1]].map(p=>p.join(',')).join(' '),stroke:'#d6e0e9','stroke-width':1.4,opacity:.6,fill:'none'},g);
 return {x,y:topY,w,d,h};
}
function cylinder(g,x,y,w,d,h,pal){
 const top=y-h,rx=w*.40,ry=d*.34;
 sv('ellipse',{cx:x,cy:y+ry+5,rx:rx*1.14,ry:ry*.6,fill:'#050a13',opacity:.45},g);
 sv('path',{d:`M ${x-rx} ${top} V ${y} A ${rx} ${ry} 0 0 0 ${x+rx} ${y} V ${top} Z`,fill:pal[1],stroke:'#101a28','stroke-width':1.5,class:'surface'},g);
 for(let i=1;i<=2;i++){let yy=top+i*h/3;sv('path',{d:`M ${x-rx} ${yy} A ${rx} ${ry} 0 0 0 ${x+rx} ${yy}`,fill:'none',stroke:'#c3cfda',opacity:.35,'stroke-width':1.5},g)}
 sv('ellipse',{cx:x,cy:top,rx,ry,fill:pal[0],stroke:'#101a28','stroke-width':1.5,class:'surface'},g);
 return {x,y:top,w,d,h};
}
function icon(g,kind,x,y,scale){
 const a=sv('g',{transform:`translate(${x} ${y}) scale(${scale})`,class:'face-icon'},g);
 const path=d=>sv('path',{d},a),rect=(x,y,w,h,rx=2)=>sv('rect',{x,y,width:w,height:h,rx},a);
 if(kind==='code'){path('M -8 -9 L -20 0 L -8 9 M 8 -9 L 20 0 L 8 9 M 4 -14 L -4 14')}
 else if(kind==='chip'){rect(-16,-11,32,22,3);rect(-9,-5,18,10,1);for(let i=-12;i<=12;i+=8){path(`M ${i} -11 V -16 M ${i} 11 V 16`)}}
 else if(kind==='server'){rect(-19,-11,38,10,2);rect(-19,2,38,10,2);path('M -13 -6 H -9 M -13 7 H -9 M 0 -6 H 13 M 0 7 H 13')}
 else if(kind==='browser'){rect(-20,-14,40,25,3);path('M -20 -6 H 20 M -15 -10 H -13 M -6 15 H 6 M 0 11 V 15')}
 else if(kind==='queue'){rect(-22,-7,11,14,2);rect(-5,-7,11,14,2);rect(12,-7,11,14,2)}
 else if(kind==='db'||kind==='cache'){path('M -17 -2 C -17 -11 17 -11 17 -2 C 17 7 -17 7 -17 -2 M -17 -2 V 5 C -17 14 17 14 17 5 V -2')}
 else if(kind==='lock'){rect(-13,-3,26,19,3);path('M -8 -3 V -9 A 8 8 0 0 1 8 -9 V -3 M 0 4 V 9')}
 else if(kind==='packet'){rect(-18,-11,36,22,2);path('M -18 -11 L 0 2 L 18 -11')}
 else if(kind==='app'){rect(-15,-12,30,24,3);path('M -8 0 L -1 -6 M -8 0 L -1 6 M 3 6 H 10')}
 else if(kind==='platform'){path('M -19 -1 L 0 -11 L 19 -1 L 0 9 Z M -19 6 L 0 16 L 19 6')}
 else {rect(-16,-11,32,22,3);path('M -9 -4 H 9 M -9 3 H 9')}
}
function label(g,x,y,name,sub,anchorX,anchorY){
 const width=Math.max(76,Math.min(190,name.length*9.5+24));
 if(anchorX!==undefined){sv('path',{d:`M ${anchorX} ${anchorY} L ${x} ${y-15}`,class:'leader'},g);sv('circle',{cx:anchorX,cy:anchorY,r:3.3,class:'label-dot'},g)}
 sv('rect',{x:x-width/2+2,y:y-13+3,width,height:29,rx:7,fill:'#030710',opacity:.65},g);sv('rect',{x:x-width/2,y:y-15,width,height:29,rx:7,class:'label-bg'},g);
 svgText(g,name,x,y+4,'label-main');if(sub){let words=sub.split(' '),rows=[''];for(let w of words){let j=rows.length-1;if(rows[j].length+w.length>23&&rows[j])rows.push(w);else rows[j]+=(rows[j]?' ':'')+w}rows.slice(0,2).forEach((line,i)=>svgText(g,line,x,y+33+i*16,'label-sub'))}
}
function object(g,item,p,callout=null){
 let [kind,name,sub,col]=item,pal=colors[col]||colors.blue;
 const b=sv('g',{class:'scene-object',tabindex:'0',role:'button','aria-label':name+': '+sub},g);const tip=sv('title',{},b);tip.textContent=name+' — '+sub;
 const v=(kind==='db'||kind==='cache')?cylinder(b,p.x,p.y,p.w,p.d,p.h,pal):prism(b,p.x,p.y,p.w,p.d,kind==='code'||kind==='packet'||kind==='tile'?Math.min(34,p.h):p.h,pal);
 if(kind==='server'){for(let i=0;i<3;i++){let yy=p.y-p.h+10+i*12;sv('path',{d:'M '+(p.x-p.w*.40)+' '+(yy+p.d*.08)+' L '+(p.x-p.w*.10)+' '+(yy+p.d*.4),stroke:'#a7bccf','stroke-width':2,opacity:.6,fill:'none'},b);sv('circle',{cx:p.x-p.w*.34,cy:yy+p.d*.14,r:2.4,fill:col==='red'?'#ff8b89':'#8bd6b1'},b)}}
 icon(b,kind,v.x,v.y,Math.min(p.w/95,1.8));
 if(callout)label(b,callout.x,callout.y,name,sub,p.x+(callout.x<p.x?-p.w/2:p.w/2),p.y-p.h);
 else label(b,p.x,p.y+p.d/2+28,name,sub,p.x,p.y+p.d/2);
 const select=()=>{let e=$('object-detail');e.hidden=false;e.textContent=name+' | '+sub+' — '+(TYPES[kind]||'مفهوم آموزشی')};
 b.addEventListener('click',select);b.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select()}});
}
function connect(g,a,b,reverse=false,active=true){
 const s=reverse?b:a,t=reverse?a:b,dx=t.x-s.x;
 const dir=dx>=0?1:-1;const x1=s.x+dir*(s.w/2+3),x2=t.x-dir*(t.w/2+7);
 const y1=s.y-s.h/2,y2=t.y-t.h/2;
 const d=Math.abs(dx)<40?`M ${s.x} ${y1} C ${s.x+72} ${y1}, ${t.x+72} ${y2}, ${t.x} ${y2}`:`M ${x1} ${y1} C ${(x1+x2)/2} ${y1}, ${(x1+x2)/2} ${y2}, ${x2} ${y2}`;
 const line=sv('path',{d,class:'connection'+(active?'':' inactive'),'marker-end':'url(#arrowhead)'},g);
 if(!active)return;
 const i=flowIndex++;
 if(reduce.matches){line.classList.add('flow-static');return}
 const begin=(i*1.1)+'s';
 sv('animate',{attributeName:'stroke',values:'#8da5cb;#e7bd65;#81d5b1',keyTimes:'0;.2;1',begin,dur:'1.1s',fill:'freeze'},line);
 const packet=sv('g',{class:'data-packet',opacity:0},g);
 sv('rect',{x:-12,y:-7,width:24,height:14,rx:4,fill:'#e7bd65',stroke:'#fff','stroke-width':.8},packet);
 sv('path',{d:'M -6 -2 H 5 M -6 2 H 2',stroke:'#172538','stroke-width':1.5},packet);
 sv('animateMotion',{path:d,begin,dur:'1.1s',fill:'freeze'},packet);
 sv('animate',{attributeName:'opacity',values:'0;1;1;0',keyTimes:'0;.08;.85;1',begin,dur:'1.1s',fill:'freeze'},packet);
}
function stopFlow(){clearInterval(flowTimer);flowTimer=null}
function updateFlowStatus(){
 stopFlow();const status=$('flow-status'),svg=$('scene-svg');
 if(!flowIndex){status.textContent='مسیر فعال در این مرحله ندارد؛ اجزا را انتخاب کن.';return}
 if(reduce.matches){status.textContent=fa(flowIndex)+' مسیر فعال؛ حرکت کاهش یافته است.';return}
 const tick=()=>{const n=Math.min(flowIndex,Math.floor(svg.getCurrentTime()/1.1)+1);
 const label=svg.getCurrentTime()>=flowIndex*1.1?'✓ جریان مرحله کامل شد': 'در حال انتقال · '+fa(n)+' از '+fa(flowIndex);if(status.textContent!==label)status.textContent=label;
 if(svg.getCurrentTime()>=flowIndex*1.1)stopFlow()};
 tick();if(!flowPaused&&!document.hidden)flowTimer=setInterval(tick,160);
}
function draw(step){
 const svg=$('scene-svg');stopFlow();flowIndex=0;svg.replaceChildren();
 const title=sv('title',{id:'svg-title'},svg);title.textContent=step.title;const desc=sv('desc',{id:'svg-desc'},svg);desc.textContent=step.caption+'؛ '+step.items.map(x=>x[1]+' '+x[2]).join('، ');
 const defs=sv('defs',{},svg),marker=sv('marker',{id:'arrowhead',markerWidth:8,markerHeight:8,refX:6,refY:3,orient:'auto',markerUnits:'strokeWidth'},defs);sv('path',{d:'M0 0 L6 3 L0 6',fill:'none',stroke:'#a4b9da','stroke-width':1.2},marker);
 const grid=sv('g',{class:'floor-grid'},svg);for(let i=-7;i<=7;i++){const x=420+i*52;sv('line',{x1:x-240,y1:130,x2:x+240,y2:410},grid);sv('line',{x1:x+240,y1:130,x2:x-240,y2:410},grid)}
 const g=sv('g',{class:'scene-in'},svg),items=step.items,n=items.length;
 if(step.layout==='stack'){
  const baseY=397;const ps=items.map((_,i)=>({x:420,y:baseY-i*64,w:362-i*65,d:130-i*18,h:30+i*3}));
  items.forEach((v,i)=>{const pp=ps[i];const labelY=baseY-i*64-pp.h-8;object(g,v,pp,{x:i%2?705:135,y:labelY})});
 }else if(step.layout==='memory'){
  const base={x:420,y:390,w:455,d:185,h:36};object(g,items[0],base,{x:125,y:362});
  const heap={x:420,y:220,w:230,d:80,h:28};object(g,items[1],heap,{x:680,y:182});
  const left={x:300,y:323,w:125,d:70,h:32},right={x:540,y:323,w:125,d:70,h:32};
  if(items[2])object(g,items[2],left,{x:130,y:290});if(items[3])object(g,items[3],right,{x:704,y:303});
 }else{
  let pos=[];
  if(step.layout==='single'){pos=[{x:420,y:316,w:260,d:150,h:90}];prism(g,420,358,390,220,18,colors.slate)}
  else if(step.layout.startsWith('cache')){pos=[{x:170,y:275,w:145,d:90,h:65},{x:620,y:160,w:150,d:92,h:58},{x:620,y:365,w:150,d:92,h:58}]; if(step.layout==='cacheMiss'){connect(g,pos[0],pos[1],false,false);connect(g,pos[0],pos[2])}else if(step.layout==='cacheFill'){connect(g,pos[2],pos[0]);connect(g,pos[0],pos[1])}else if(step.layout==='cacheHit'){connect(g,pos[1],pos[0])}else{connect(g,pos[0],pos[1]);connect(g,pos[0],pos[2])}}
  else if(step.layout==='branch'){
   pos=[{x:194,y:282,w:132,d:82,h:55}];let k=n-1;for(let i=0;i<k;i++){let yy=k===1?282:k===2?180+i*200:120+i*150;pos.push({x:626,y:yy,w:135,d:70,h:50})}
   for(let i=1;i<n;i++)connect(g,pos[0],pos[i],false,items[i][3]!=='red');
  }else if(step.layout==='grid'){
   if(n===2)pos=[{x:255,y:275,w:175,d:90,h:58},{x:585,y:275,w:175,d:90,h:58}];
   else if(n===3)pos=[{x:170,y:278,w:138,d:82,h:52},{x:420,y:278,w:138,d:82,h:52},{x:670,y:278,w:138,d:82,h:52}];
   else pos=Array.from({length:n},(_,i)=>({x:i%2?590:250,y:170+Math.floor(i/2)*210,w:155,d:83,h:47}));
  }else if(step.layout==='split')pos=[{x:245,y:293,w:205,d:110,h:58},{x:595,y:293,w:205,d:110,h:58}];
  else{
   let w=n===2?165:n===3?140:115;pos=Array.from({length:n},(_,i)=>({x:n===1?420:110+i*(620/(n-1)),y:275,w,d:78,h:54}));
   for(let i=0;i<n-1;i++)connect(g,pos[i],pos[i+1],step.layout==='reverse',!(items[i][3]==='red'&&items[i+1][3]==='slate'))
  }
  items.forEach((v,i)=>object(g,v,pos[i]));
 }
 $('scene-caption').textContent=step.caption;svg.setCurrentTime(0);flowPaused=false;$('pause-motion').setAttribute('aria-pressed','false');$('pause-motion').textContent='توقف';$('pause-motion').disabled=reduce.matches||!flowIndex;if(document.hidden)svg.pauseAnimations();else svg.unpauseAnimations();updateFlowStatus();
}
function persist(){try{localStorage.setItem('packops-visual-progress',JSON.stringify([...done]))}catch{}}
function outline(){
 const query=$('search').value.toLowerCase().trim();const out=$('outline');out.replaceChildren();
 for(const [id,[num,title]] of Object.entries(chap)){
  const all=lessons.filter(l=>l.chapter===id),filtered=all.filter(l=>(l.title+' '+l.en+' '+title).toLowerCase().includes(query));
  if(!filtered.length)continue;
  const group=el('section','','group');const count=all.filter(l=>done.has(l.id)).length;group.append(el('h3',num+' · '+title+'  '+fa(count)+'/'+fa(all.length)));
  filtered.forEach((l,i)=>{const b=el('button','','lesson-btn'+(done.has(l.id)?' done':''));b.type='button';b.setAttribute('aria-current',String(l===lessons[li]));b.append(el('span',done.has(l.id)?'✓':num+'.'+(all.indexOf(l)+1),'index'),el('span',l.title));b.addEventListener('click',()=>go(lessons.indexOf(l),0));group.append(b)});out.append(group)
 }
 if(!out.children.length)out.append(el('p','درسی پیدا نشد.','step-count'));
 $('lesson-count').textContent=fa(lessons.length)+' درس · '+fa(lessons.reduce((a,l)=>a+l.steps.length,0))+' مرحله';
 $('overall-bar').style.width=(100*done.size/lessons.length)+'%';
 $('overall-text').textContent=fa(done.size)+' از '+fa(lessons.length)+' درس کامل شده';
}
function render(){
 const l=lessons[li],step=l.steps[si];if(!l||!step)return;
 $('chapter').textContent='CHAPTER '+chap[l.chapter][0]+' / '+l.chapter.toUpperCase();$('lesson-title').textContent=l.title;$('english').textContent=l.en;$('completion').textContent=done.has(l.id)?'✓ کامل شده':'در حال یادگیری';
 $('step-count').textContent='مرحله '+fa(si+1)+' از '+fa(l.steps.length);$('step-title').textContent=step.title;$('scene-title').textContent=step.title;$('step-copy').textContent=step.text;$('object-detail').hidden=true;
 const track=$('step-track');track.replaceChildren();l.steps.forEach((_,i)=>{const b=el('button','','step-dot'+(i<si?' complete':''));b.type='button';b.setAttribute('aria-label','مرحله '+fa(i+1));if(i===si)b.setAttribute('aria-current','step');b.onclick=()=>go(li,i);track.append(b)});
 const metrics=$('metrics');metrics.replaceChildren();metrics.hidden=!step.metrics.length;step.metrics.forEach(x=>{const r=el('div','','metric-row');r.append(el('span',x[0]),el('strong',x[1]));metrics.append(r)});
 $('source-links').replaceChildren();(l.sourceRefs||[]).forEach(s=>{const a=el('a','اسلاید '+fa(s.number));a.href=s.url;a.target='_blank';a.rel='noopener noreferrer';$('source-links').append(a)});
 $('prev').disabled=li===0&&si===0;$('next').textContent=si<l.steps.length-1?'مرحله بعد: '+l.steps[si+1].title+' ←':li<lessons.length-1?'تکمیل و درس بعد ←':'تکمیل دوره و تمرین ←';
 draw(step);mountLabs(l,si);outline();history.replaceState(null,'','#'+l.id+'/step-'+(si+1));
}
function go(l,s){li=Math.max(0,Math.min(l,lessons.length-1));si=Math.max(0,Math.min(s,lessons[li].steps.length-1));render()}
function next(){const l=lessons[li];if(si<l.steps.length-1)return go(li,si+1);done.add(l.id);persist();if(li<lessons.length-1)go(li+1,0);else{render();location.href='/practice'}}
function prev(){if(si>0)return go(li,si-1);if(li>0)go(li-1,lessons[li-1].steps.length-1)}
async function boot(){
 try{const r=await fetch('/static/learn-scenes.json');if(!r.ok)throw Error('load');lessons=await r.json();let n=location.hash.match(/^#([a-z0-9-]+)\/step-(\d+)$/);const index=n?lessons.findIndex(l=>l.id===n[1]):-1;go(index<0?0:index,n?Number(n[2])-1:0)}
 catch(e){$('step-title').textContent='درس‌ها بارگذاری نشدند';$('step-copy').textContent='صفحه را دوباره بارگذاری کن. اگر مشکل باقی ماند سرویس Compose را بررسی کن.'}
}
$('next').onclick=()=>lessons.length&&next();$('prev').onclick=()=>lessons.length&&prev();$('replay').onclick=()=>lessons.length&&draw(lessons[li].steps[si]);$('search').oninput=()=>lessons.length&&outline();
$('nav-toggle').onclick=()=>{let w=$('workspace');if(matchMedia('(max-width:650px)').matches){w.classList.toggle('nav-open');$('nav-toggle').setAttribute('aria-expanded',String(w.classList.contains('nav-open')))}else{w.classList.toggle('nav-hidden');$('nav-toggle').setAttribute('aria-expanded',String(!w.classList.contains('nav-hidden')))}};
document.addEventListener('keydown',e=>{if(['INPUT','BUTTON','TEXTAREA','A','SUMMARY'].includes(document.activeElement?.tagName)||document.activeElement?.namespaceURI===NS)return;if(e.key==='ArrowLeft'){e.preventDefault();next()}if(e.key==='ArrowRight'){e.preventDefault();prev()}});
$('pause-motion').onclick=()=>{const svg=$('scene-svg');flowPaused=!flowPaused;$('pause-motion').setAttribute('aria-pressed',String(flowPaused));$('pause-motion').textContent=flowPaused?'ادامه':'توقف';if(flowPaused){svg.pauseAnimations();stopFlow()}else{svg.unpauseAnimations();updateFlowStatus()}};
document.addEventListener('visibilitychange',()=>{const svg=$('scene-svg');if(document.hidden){svg.pauseAnimations();stopFlow();pauseCode();cancelTraffic()}else if(!flowPaused&&lessons.length){svg.unpauseAnimations();updateFlowStatus()}});
reduce.addEventListener('change',()=>{if(lessons.length)draw(lessons[li].steps[si])});

// Bounded, original traffic simulation; no server or network is contacted.
let traffic={mode:'local',up:[true,true,true],sessions:[false,false,false],shared:false,next:0,count:0,ok:0,bad:0,log:[]},trafficTimer=null;
function cancelTraffic(){if(trafficTimer!==null){clearTimeout(trafficTimer);trafficTimer=null;$('traffic-send').disabled=false;paintTraffic();}}
function resetTraffic(){cancelTraffic();traffic={mode:$('session-mode').value,up:[true,true,true],sessions:[false,false,false],shared:false,next:0,count:0,ok:0,bad:0,log:[]};$('traffic-fail').textContent='خاموش کردن API-1';paintTraffic();}
function paintTraffic(active=-1,phase=''){
 const board=$('traffic-board');board.replaceChildren();const source=el('div','Browser → Load Balancer','traffic-source');board.append(source);
 const routes=sv('svg',{viewBox:'0 0 600 56',preserveAspectRatio:'none',class:'traffic-routes','aria-hidden':'true'},board);
 traffic.up.forEach((up,i)=>{const end=100+i*200,d=`M 300 0 C 300 24, ${end} 24, ${end} 56`;
 sv('path',{d,class:'traffic-route'+(up?'':' off')+(active===i?' selected':'')},routes);
 if(active===i&&(phase.startsWith('GET')||phase.startsWith('POST'))){
 if(!reduce.matches){const dot=sv('circle',{r:5,fill:'#e7bd65'},routes);sv('animateMotion',{path:d,dur:'.62s',fill:'freeze'},dot)}
 }
 });
 const nodes=el('div','','traffic-nodes');
 traffic.up.forEach((up,i)=>{const card=el('div','','traffic-node'+(up?'':' down')+(i===active?' active':''));card.append(el('strong','API-'+(i+1)),el('span',up?'HEALTHY':'DOWN','node-state'),el('span',traffic.sessions[i]?'session ✓':'session —','node-session'));if(i===active&&phase)card.append(el('span',phase,'travelling-packet'));nodes.append(card)});board.append(nodes);
 if(traffic.mode==='shared')board.append(el('div',traffic.shared?'Shared store · session ✓':'Shared store · session —','shared-store'));
 $('traffic-result').textContent='موفق: '+fa(traffic.ok)+' · ناموفق: '+fa(traffic.bad)+(traffic.count?' · درخواست '+fa(traffic.count):' · اولین درخواست، ورود است.');
 const log=$('traffic-log');log.replaceChildren();traffic.log.slice(-5).reverse().forEach(x=>log.append(el('div',x.text,x.ok?'event-ok':'event-bad')));
}
function sendTraffic(){
 if(trafficTimer!==null)return;
 const available=traffic.up.map((x,i)=>x?i:-1).filter(i=>i>=0);if(!available.length)return;
 let index=traffic.mode==='sticky'&&traffic.up[0]?0:available.find(i=>i>=traffic.next)??available[0];traffic.next=(index+1)%traffic.up.length;
 const login=traffic.count===0,method=login?'POST /login':'GET /profile';
 $('traffic-send').disabled=true;paintTraffic(index,method);
 const finish=()=>{trafficTimer=null;traffic.count++;if(login){if(traffic.mode==='shared')traffic.shared=true;else traffic.sessions[index]=true}
 const ok=traffic.mode==='shared'?traffic.shared:traffic.sessions[index];
 if(ok)traffic.ok++;else traffic.bad++;
 traffic.log.push({ok,text:method+' → API-'+(index+1)+' → '+(ok?'200 OK':'401 Unauthorized')});
 traffic.log=traffic.log.slice(-5);$('traffic-send').disabled=false;paintTraffic(index,ok?'200 OK':'401 Unauthorized')};
 trafficTimer=setTimeout(finish,reduce.matches?0:680)
}
$('session-mode').onchange=resetTraffic;$('traffic-reset').onclick=resetTraffic;$('traffic-send').onclick=sendTraffic;
$('traffic-fail').onclick=()=>{cancelTraffic();traffic.up[0]=!traffic.up[0];if(!traffic.up[0])traffic.sessions[0]=false;$('traffic-fail').textContent=traffic.up[0]?'خاموش کردن API-1':'راه‌اندازی API-1';paintTraffic()};

// Each generator is executable JavaScript, and yields at the corresponding displayed source line.
// No eval, Function, external requests or execution of user-provided strings.
const samples={
 variables:{title:'Variables · Type',label:'تعداد تلاش',value:2,lines:['const retries = input;','const healthy = retries < 3;','const host = "api-1";','console.log(host, healthy);'],*run(input){const retries=input;yield [0,{retries}];const healthy=retries<3;yield [1,{retries,healthy}];const host='api-1';yield [2,{retries,healthy,host}];yield [3,{retries,healthy,host},host+' '+healthy]}},
 condition:{title:'If / Else',label:'تعداد تلاش',value:2,lines:['const retries = input;','if (retries < 3) {','  console.log("Retry");','} else {','  console.log("Fail");','}'],*run(input){const retries=input;yield [0,{retries}];yield [1,{retries,condition:retries<3}];if(retries<3)yield [2,{retries},'Retry'];else yield [4,{retries},'Fail']}},
 loop:{title:'Loop · Function',label:'تعداد سرورها (۰ تا ۹)',value:3,lines:['const servers = Array.from({length: input},','  (_, i) => "api-" + (i + 1));','const check = host => host + ": OK";','for (const host of servers) {','  const result = check(host);','  console.log(result);','}'],*run(input){const servers=Array.from({length:input},(_,i)=>'api-'+(i+1));yield [1,{servers}];const check=host=>host+': OK';yield [2,{servers,check:'function'}];for(const host of servers){yield [3,{host,servers}];const result=check(host);yield [4,{host,result}];yield [5,{host,result},result]}}},
 structures:{title:'Array · Map · Set',label:'عدد نمونه',value:2,lines:['const list = [input, 2, input];','const map = new Map([["port", 8080]]);','const unique = new Set(list);','console.log([...unique]);'],*run(input){const list=[input,2,input];yield [0,{list}];const map=new Map([['port',8080]]);yield [1,{list,map:Object.fromEntries(map)}];const unique=new Set(list);yield [2,{list,unique:[...unique]}];yield [3,{unique:[...unique]},JSON.stringify([...unique])]}},
 object:{title:'Class · Object',label:'شناسهٔ سرور',value:1,lines:['class Server {','  constructor(id) { this.id = id; }','  health() { return "api-" + this.id + ": OK"; }','}','const server = new Server(input);','console.log(server.health());'],*run(input){class Server{constructor(id){this.id=id}health(){return 'api-'+this.id+': OK'}}yield [0,{Server:'class'}];const server=new Server(input);yield [4,{server}];yield [5,{server},server.health()]}},
 exception:{title:'Try · Catch',label:'پورت نمونه (۰ نامعتبر است)',value:3,lines:['try {','  if (input === 0) throw new Error("Invalid port");','  console.log("Port " + input);','} catch (error) {','  console.log(error.message);','}'],*run(input){try{yield [1,{input}];if(input===0)throw new Error('Invalid port');yield [2,{input},'Port '+input]}catch(error){yield [4,{error:error.message},error.message]}}},
 cache:{title:'Cache miss → fill → hit',label:'شناسهٔ کالا',value:1,lines:['const cache = new Map();','const key = "product:" + input;','for (let request = 1; request <= 2; request++) {','  if (!cache.has(key)) {','    cache.set(key, 100); // simulated DB read','  }','  console.log(cache.get(key));','}'],*run(input){const cache=new Map();yield [0,{cache:{}}];const key='product:'+input;yield [1,{key}];for(let request=1;request<=2;request++){yield [2,{request,key}];yield [3,{request,hit:cache.has(key)}];if(!cache.has(key)){cache.set(key,100);yield [4,{cache:Object.fromEntries(cache)}]};yield [6,{request,cache:Object.fromEntries(cache)},String(cache.get(key))]}}},
 queue:{title:'Producer · Queue · Consumer',label:'تعداد پیام',value:3,lines:['const queue = [];','for (let i = 0; i < input; i++) {','  queue.push("job-" + i);','}','while (queue.length) {','  const job = queue.shift();','  console.log("ACK " + job);','}'],*run(input){const queue=[];yield [0,{queue:[]}];for(let i=0;i<input;i++){queue.push('job-'+i);yield [2,{queue:[...queue]}]}while(queue.length){const job=queue.shift();yield [5,{job,queue:[...queue]}];yield [6,{job,queue:[...queue]},'ACK '+job]}}},
 routing:{title:'Round robin',label:'تعداد درخواست',value:5,lines:['const replicas = ["api-1", "api-2", "api-3"];','for (let i = 0; i < input; i++) {','  const target = replicas[i % replicas.length];','  console.log(target);','}'],*run(input){const replicas=['api-1','api-2','api-3'];yield [0,{replicas}];for(let i=0;i<input;i++){yield [1,{i}];const target=replicas[i%replicas.length];yield [2,{i,target}];yield [3,{i,target},target]}}},
 http:{title:'HTTP request · JSON',label:'شناسهٔ سفارش',value:4,lines:['const request = {method: "GET", id: input};','const response = {status: 200, order: request.id};','const body = JSON.stringify(response);','console.log(body);'],*run(input){const request={method:'GET',id:input};yield [0,{request}];const response={status:200,order:request.id};yield [1,{response}];const body=JSON.stringify(response);yield [2,{body}];yield [3,{body},body]}},
 source:{title:'Source code → execution',label:'ورودی عددی',value:3,lines:['const inputValue = input;','const doubled = inputValue * 2;','console.log(doubled);'],*run(input){const inputValue=input;yield [0,{inputValue}];const doubled=inputValue*2;yield [1,{inputValue,doubled}];yield [2,{doubled},String(doubled)]}}
};
samples.retry={title:'Bounded retry',label:'تعداد خطاهای موقت',value:2,lines:['for (let attempt = 0; attempt < 3; attempt++) {','  const ok = attempt >= input;','  if (ok) { console.log("ACK"); break; }','  console.log("Retry " + (attempt + 1));','  if (attempt === 2) console.log("DLQ");','}'],*run(input){for(let attempt=0;attempt<3;attempt++){yield [0,{attempt}];const ok=attempt>=input;yield [1,{attempt,ok}];if(ok){yield [2,{attempt,ok},'ACK'];break}yield [3,{attempt,ok},'Retry '+(attempt+1)];if(attempt===2)yield [4,{attempt,ok},'DLQ']}}};
samples.invalidate={title:'Cache invalidation',label:'قیمت تازه',value:5,lines:['const cache = new Map([["price", 1]]);','let dbPrice = 1;','dbPrice = input;','cache.delete("price");','cache.set("price", dbPrice);','console.log(cache.get("price"));'],*run(input){const cache=new Map([['price',1]]);yield [0,{cache:Object.fromEntries(cache)}];let dbPrice=1;yield [1,{dbPrice}];dbPrice=input;yield [2,{dbPrice,cache:Object.fromEntries(cache)}];cache.delete('price');yield [3,{dbPrice,cache:Object.fromEntries(cache)}];cache.set('price',dbPrice);yield [4,{dbPrice,cache:Object.fromEntries(cache)}];yield [5,{dbPrice,cache:Object.fromEntries(cache)},String(cache.get('price'))]}};
samples.transaction={title:'Atomic commit / rollback (model)',label:'موجودی (۰ تا ۹)',value:3,lines:['const state = {stock: input, orders: 0};','const draft = {...state};','draft.stock -= 1;','draft.orders += 1;','if (draft.stock >= 0) Object.assign(state, draft);','console.log(state);'],*run(input){const state={stock:input,orders:0};yield [0,{state:{...state}}];const draft={...state};yield [1,{draft:{...draft}}];draft.stock-=1;yield [2,{draft:{...draft}}];draft.orders+=1;yield [3,{draft:{...draft}}];if(draft.stock>=0)Object.assign(state,draft);yield [4,{state:{...state},committed:draft.stock>=0}];yield [5,{state:{...state}},JSON.stringify(state)]}};
const demoMap={source:['source','source','source'],terms:['variables','condition','loop','structures'],oop:['object','exception'],http:['http','http','http'],api:['http'],sql:[null,null,'transaction'],cache:['cache','cache','cache','invalidate'],queue:['queue','queue','queue'],retry:['retry','retry'],scale:[null,'routing','routing'],capstone:['http','cache','queue']};
let currentSample=null,codeIterator=null,codeTimer=null,codeDone=false;
function pauseCode(){clearInterval(codeTimer);codeTimer=null;$('code-run').textContent='اجرا'}
function resetCode(){pauseCode();codeDone=false;codeIterator=null;$('code-vars').replaceChildren();$('code-output').textContent='';$('code-state').textContent='آماده اجرا';$('code-step').disabled=false;document.querySelectorAll('.code-line.active').forEach(x=>x.classList.remove('active'))}
function codeInput(){const n=Number($('code-input').value);return Number.isFinite(n)?Math.min(9,Math.max(0,Math.trunc(n))):0}
function advanceCode(){
 if(!currentSample||codeDone)return false;
 if(!codeIterator)codeIterator=currentSample.run(codeInput());
 const step=codeIterator.next();
 if(step.done){pauseCode();codeDone=true;$('code-state').textContent='✓ اجرای کد کامل شد';$('code-step').disabled=true;return false}
 const [line,vars,out]=step.value;
 document.querySelectorAll('.code-line').forEach((row,i)=>row.classList.toggle('active',i===line));
 const container=$('code-vars');container.replaceChildren();Object.entries(vars).forEach(([name,value])=>{const cell=el('div','','variable');cell.append(el('span',name),el('strong',JSON.stringify(value)));container.append(cell)});
 if(out!==undefined)$('code-output').textContent+=out+'\n';
 $('code-state').textContent='خط '+fa(line+1)+' در حال اجرا';return true
}
function mountLabs(l,s){
 resetCode();cancelTraffic();const key=demoMap[l.id]?.[s];currentSample=key?samples[key]:null;
 const trafficOn=(l.id==='identity'&&s===1)||(l.id==='scale'&&s>=1&&s<=2);
 $('code-lab').hidden=!currentSample;$('traffic-lab').hidden=!trafficOn;$('interactive-labs').hidden=!currentSample&&!trafficOn;$('jump-lab').hidden=!currentSample&&!trafficOn;
 if(trafficOn)resetTraffic();
 if(currentSample){$('code-title').textContent=currentSample.title;$('code-input-label').textContent=currentSample.label;$('code-input').value=currentSample.value;const code=$('code-lines');code.replaceChildren();currentSample.lines.forEach((line,i)=>{const row=el('div','','code-line');row.append(el('span',String(i+1),'line-number'),el('code',line));code.append(row)})}
}
$('jump-lab').onclick=()=>$('interactive-labs').scrollIntoView({block:'start',behavior:reduce.matches?'instant':'smooth'});
$('code-input').oninput=resetCode;$('code-reset').onclick=resetCode;$('code-step').onclick=()=>{pauseCode();advanceCode()};
$('code-run').onclick=()=>{if(codeTimer!==null){pauseCode();return}if(codeDone)resetCode();if(!advanceCode())return;$('code-run').textContent='توقف';codeTimer=setInterval(advanceCode,reduce.matches?100:540)};

boot();
