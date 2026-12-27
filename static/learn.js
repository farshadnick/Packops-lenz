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
 const ax=a.x,ay=a.y-a.h/2,bx=b.x,by=b.y-b.h/2;
 const s=reverse?{x:bx,y:by,w:b.w}: {x:ax,y:ay,w:a.w};
 const t=reverse?{x:ax,y:ay,w:a.w}:{x:bx,y:by,w:b.w};
 const dir=t.x>=s.x?1:-1;const x1=s.x+dir*(s.w/2+3),x2=t.x-dir*(t.w/2+7);
 const d=`M ${x1} ${s.y} C ${(x1+x2)/2} ${s.y}, ${(x1+x2)/2} ${t.y}, ${x2} ${t.y}`;
 sv('path',{d,class:'connection','marker-end':'url(#arrowhead)'},g);
 if(active&&!reduce.matches){const c=sv('circle',{r:5,fill:'#e7bd65',stroke:'#fff','stroke-width':.8},g);sv('animateMotion',{path:d,dur:'1.2s',repeatCount:2,fill:'freeze'},c);sv('animate',{attributeName:'opacity',values:'0;1;1;0',keyTimes:'0;.12;.8;1',dur:'1.2s',repeatCount:2,fill:'freeze'},c)}
}
function draw(step){
 const svg=$('scene-svg');svg.replaceChildren();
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
 $('scene-caption').textContent=step.caption;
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
 draw(step);outline();history.replaceState(null,'','#'+l.id+'/step-'+(si+1));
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
boot();
