'use strict';
const $=id=>document.getElementById(id), D=window.STUDY;
const colors=['#365eb3','#08796b','#c33558'],symbols=['●','■','▲'];
const median=x=>{const a=x.slice().sort((a,b)=>a-b);return (a[5]+a[6])/2};
const fmt=x=>String(Number(x.toPrecision(3)));
const labels=['30分','1时','3时','12时','1天','3天','7天','14天','30天'];
const duration=m=>m<60?m+' 分钟':m<1440?m/60+' 小时':m/1440+' 天';
const date=m=>new Date(Date.UTC(2026,9,20,20,12+m)).toISOString().slice(5,16).replace('T',' ');
const plain=(tag,s,cls='')=>{let e=document.createElement(tag);e.textContent=s;e.className=cls;return e};
const option=(label,v)=>new Option(label,v);
function sky(){
 const phone=innerWidth<=650, w=phone?610:1060,h=phone?720:420;
 let seed=7;const rnd=()=>((seed=seed*16807%2147483647)/2147483647);
 let s='<svg viewBox="0 0 '+w+' '+h+'" preserveAspectRatio="none"><defs>'+
 '<linearGradient id="dusk" x1="0" y1="0" x2="0.05" y2="1"><stop stop-color="#222052"/><stop offset=".39" stop-color="#605491"/><stop offset=".64" stop-color="#e58c9a"/><stop offset=".79" stop-color="#ffc997"/><stop offset="1" stop-color="#a97194"/></linearGradient>'+
 '<linearGradient id="fade" x2="'+(phone?'0':'1')+'" y2="'+(phone?'1':'0')+'"><stop stop-color="#211e4b"/><stop offset="'+(phone?'.31':'.425')+'" stop-color="#282455" stop-opacity="1"/><stop offset=".76" stop-color="#34285a" stop-opacity="0"/></linearGradient>'+
 '<radialGradient id="glow"><stop stop-color="#fff0be" stop-opacity=".57"/><stop offset="1" stop-color="#ffd999" stop-opacity="0"/></radialGradient>'+
 '<path id="star" d="M0 -6Q0 0 4 0Q0 0 0 6Q0 0 -4 0Q0 0 0 -6" fill="#fff8cf"/></defs>';
 const rect=(x,y,a,b,c)=>'<rect x="'+x+'" y="'+y+'" width="'+a+'" height="'+b+'" fill="'+c+'"/>';
 s+=rect(0,0,w,h,'url(#dusk)');
 for(let i=0;i<147;i++)s+='<circle cx="'+rnd()*w+'" cy="'+rnd()*h*.65+'" r="'+(.35+rnd()*1.25)+'" opacity="'+(rnd()*.65+.3)+'" fill="#ffefde"/>';
 s+='<g transform="translate('+(w-610)+' '+(h-420)+')">';
 for(const [x,y] of [[119,100],[280,65],[529,119],[58,182],[363,165],[180,31],[557,58],[235,185],[390,30],[491,15]])s+='<use href="#star" transform="translate('+x+' '+y+') scale(1.6)"/>';
 const pos=phone?'translate(496 145)':'translate(393 100)';
 s+='<g transform="'+pos+'"><circle r="106" fill="url(#glow)"/><path d="M10 -37A39 39 0 1 0 39 15A36 36 0 0 1 10 -37" fill="#fff2c3"/></g>';
 s+='<path d="M95 227Q230 220 272 229T400 225M290 195Q349 193 396 196M466 212Q520 199 615 210" fill="none" stroke="#ffcfbe" stroke-opacity=".37" stroke-width="3"/>';
 s+='<path fill="#8b668d" d="M0 276L150 239L185 251L273 224L366 256L421 239L457 244L573 196L610 217V420H0Z"/>';
 s+='<path fill="#61577f" d="M0 275L140 251L192 262L271 247L388 275L510 229L609 259V420H0Z"/>';
 for(let i=0;i<3;i++){
  for(let x=-5;x<610;){
   let a=12+Math.floor(rnd()*33),y=288+i*35-rnd()*58;
   const c=['#58517d','#3f3e66','#2b294f'][i];
   s+=rect(x,y,a,425-y,c);
   if(rnd()>.55)s+=rect(x+3,y-7,a*.43,7,c);
   if(rnd()>.65)s+=rect(x+a*.64,y-18,1.2,18,c);
   for(let u=x+4;u<x+a-3;u+=7)for(let t=y+6;t<383;t+=10)if(rnd()<.26)s+=rect(u,t,3.4,4.4,rnd()>.37?'#ffc49f':'#ada8df');
   x+=a+1;
  }
 }
 const dark='#19182f';
 s+=rect(0,306,610,6,dark);for(let x=34;x<610;x+=55)s+=rect(x,308,4,85,dark);
 s+=rect(0,373,610,47,dark)+rect(0,372,610,3,'#835578');
 s+='<g transform="translate(416 371)"><path d="M-35 3C-48 -49 -17 -62 -24 -82Q-39 -89 -33 -121L-14 -110Q-2 -116 11 -110L28 -125L31 -96Q37 -78 18 -67C18 -45 53 -37 44 0Z" fill="'+dark+'"/><path d="M24 -4Q69 -5 66 22T112 37" stroke="'+dark+'" stroke-width="14" fill="none" stroke-linecap="round"/><path d="M-35 -4C-46 -47 -19 -58 -24 -82Q-38 -89 -33 -120L-14 -109" fill="none" stroke="#f5b690" stroke-width="2"/><path d="M-30 -86l-15 -5m15 8l-16 0" stroke="'+dark+'"/></g>';
 for(const [x,y,k] of [[550,371,1],[301,371,.64],[592,367,.72]]){
  s+='<g transform="translate('+x+' '+y+') scale('+k+')"><path fill="#282342" d="M-27 -47H27L20 2H-20Z"/>'+rect(-30,-49,60,8,'#473353');
  for(let i=0;i<7;i++){let u=rnd()*84-42,v=-59-rnd()*86;s+='<path d="M0 -49Q'+u+' -69 '+u+' '+v+'" stroke="#20213d" stroke-width="2.6" fill="none"/><ellipse cx="'+u+'" cy="'+v+'" rx="7" ry="15" fill="#2d2a4a" transform="rotate('+(u*1.36)+' '+u+' '+v+')"/>';
  if(i%3===0)for(let a=0;a<5;a++)s+='<ellipse rx="2.8" ry="5" fill="#ffeec4" transform="translate('+u+' '+(v-12)+') rotate('+(72*a)+') translate(0 -4)"/>'}
  s+='</g>';
 }
 s+='</g>'+rect(0,0,w,h,'url(#fade)')+'</svg>';
 document.querySelector('.sky').innerHTML=s;
}
const makeBubble=(mine,stamp,body)=>{
 const b=plain('div','','bubble'+(mine?' mine':''));
 b.append(plain('small',(mine?'小夏':'阿屿')+'　'+stamp),plain('p',body));return b;
};
const runs=Object.keys(D.runs).sort();
function runKey(){return $('story').value+$('relation').value+$('promise').value+$('pace').value}
function showRun(){
 const id=runKey(),r=D.runs[id],lines=$('dialogue');
 const sent=r.slice(1).filter(x=>x[1]).length;
 $('sentCount').textContent='唤醒 '+(r.length-1)+' 次 · 主动发消息 '+sent+' 条';
 showMap(id[3]);
 $('prechat').replaceChildren(...D.before[id.slice(0,2)].map(([role,s])=>makeBubble(role==='user','离开前',s)));
 lines.replaceChildren(makeBubble(true,'10-20 20:12',D.departure[id[2]]));
 for(const [m,msg] of r){
  if(msg)lines.append(makeBubble(false,m?duration(m)+'后 · '+date(m):'即时回复',msg));
  else if($('silent').checked)lines.append(plain('p',duration(m)+'后　·　'+date(m)+'　没发消息','quiet'));
 }
}
function switchRun(id){
 ['story','relation','promise','pace'].forEach((k,i)=>$(k).value=id[i]);showRun();$('conversation').scrollIntoView();
}
$('nextRun').onclick=()=>switchRun(runs[(runs.indexOf(runKey())+1)%runs.length]);
$('runOptions').onchange=showRun;$('silent').onchange=showRun;
$('seeLine').onclick=()=>switchRun($('scene').value+'3'+$('leave').value+'D');
for(let i=1;i<=3;i++){
 const arr=runs.filter(k=>Number(k[1])===i).flatMap(k=>D.runs[k].slice(1));
 if(arr.length!==64||arr.filter(x=>x[1]).length!==i*7+7)throw Error('Unexpected run counts');
}
const focus=['想念','等待','焦虑','开心','担忧','回来','孤独','桌子'];
let word='想念',mode='J56',selected={overview:8,curves:8};
for(const w of focus){
 const e=plain('button',w);e.onclick=()=>choose(w);$('pills').append(e);
}
const picker=document.createElement('select');
picker.setAttribute('aria-label','选择全部 74 个词中的一个');
picker.append(option('全部 74 个词',''));
for(const [g,list] of Object.entries(D.groups)){
 const group=document.createElement('optgroup');group.label=g;
 for(const w of list)group.append(option(w,w));picker.append(group);
}
$('pills').append(picker);picker.onchange=()=>choose(picker.value||word);
function choose(w){
 word=w;picker.value=focus.includes(w)?'':w;
 for(const b of $('pills').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.textContent===word));
 draw('curves');
}
for(const l of Object.keys(D.data))$('layer').append(option(l==='final'?'最终概率':'第 '+l.slice(1)+' 层估算',l));
D.relationships.forEach((r,i)=>{const b=plain('b',symbols[i]+' '+r);b.style.color=colors[i];$('legend').append(b)});
const groupIndex=()=>D.panels.indexOf($('leave').value+$('scene').value);
function graph(id){
 const top=id==='overview';
 const start=top?4:+$('period').value;
 const series=top?['想念','等待'].map(w=>D.data[mode][w].flat().map(a=>a.map(v=>v/a[4]))):D.data[$('layer').value][word][groupIndex()];
 const lines=top?series.map(all=>labels.map((_,i)=>median(all.map(a=>a[i])))):series;
 const range=(top?series.flat():series).flatMap(a=>a.slice(start));
 const a=Math.log10(Math.min(...range)),b=Math.log10(Math.max(...range)),pad=Math.max(.055,(b-a)*.09);
 return {top,start,series,lines,low:a-pad,high:b+pad,colors:top?[colors[2],colors[0]]:colors};
}
const NS='http://www.w3.org/2000/svg';
function shape(svg,tag,attributes,t){
 const e=document.createElementNS(NS,tag);
 for(const [k,v] of Object.entries(attributes))e.setAttribute(k,v);
 if(t!==undefined)e.textContent=t;
 svg.append(e);return e;
}
function render(id,W,poster=false){
 const {top,start,series,lines,low,high,colors:cs}=graph(id);
 const narrow=W<500,H=poster?415:narrow?245:300;
 const left=narrow?51:69,right=narrow?23:50;
 const x=i=>left+(W-left-right)*(i-start)/(8-start),y=v=>14+(H-52)*(high-Math.log10(v))/(high-low);
 const svg=document.createElementNS(NS,'svg');svg.setAttribute('width',W);svg.setAttribute('height',H);
 svg.setAttribute('role','img');svg.setAttribute('aria-label',top?'想念与等待相对第 1 天的变化':word+'的三种关系曲线');
 const label=(xx,yy,t,anchor='middle',col='#68687e',bold=false)=>shape(svg,'text',{x:xx,y:yy,'text-anchor':anchor,fill:col,'font-size':poster?17:narrow?11:13,'font-weight':bold?650:400},t);
 const ln=(x1,y1,x2,y2,c,sw=1)=>shape(svg,'line',{x1,y1,x2,y2,stroke:c,'stroke-width':sw});
 const idx=selected[id]=Math.max(start,selected[id]);
 if(start===0)shape(svg,'rect',{x:x(3)-10,y:10,width:20,height:H-44,fill:'#fff0d5',rx:6});
 const ticks=[];
 for(let n=Math.floor(low);n<=Math.ceil(high);n++)for(const mult of high-low<1.3?[1,1.5,2,3,4,5,7]:high-low<2.2?[1,2,5]:high-low<3.4?[1,3]:[1]){
  let v=mult*10**n;if(Math.log10(v)>=low&&Math.log10(v)<=high)ticks.push(v);
 }
 if(ticks.length<2)ticks.splice(0,ticks.length,Math.min(...lines.flatMap(a=>a.slice(start))),Math.max(...lines.flatMap(a=>a.slice(start))));
 let last=Infinity;
 for(const v of ticks){
  if(last-y(v)<(poster?24:18))continue;
  last=y(v);
  ln(left-3,y(v),W-right+6,y(v),v===1&&top?'#9b99af':'#e6e7ef');
  label(left-10,y(v)+4,(v>=1000?fmt(v/1000)+'k':fmt(v))+(top?'×':''),'end');
 }
 for(let i=start;i<=8;i++){
  if(narrow&&!start&&![0,1,3,5,6,8].includes(i))continue;
  label(x(i),H-11,labels[i],'middle',i===idx&&!poster?'#30295d':'#6a687b',i===idx&&!poster);
 }
 function trace(arr,c,width,opacity){
  const points=arr.slice(start).map((v,j)=>x(start+j)+','+y(v)).join(' ');
  shape(svg,'polyline',{points,fill:'none',stroke:c,'stroke-width':width,opacity,'stroke-linecap':'round','stroke-linejoin':'round'});
 }
 if(top)series.forEach((ss,j)=>ss.forEach(a=>trace(a,cs[j],1.25,.28)));
 if(!poster)ln(x(idx),8,x(idx),H-33,'#a8a4bb').setAttribute('stroke-dasharray','4 4');
 lines.forEach((a,j)=>{
  const c=cs[j];trace(a,c,poster?4:narrow?2.6:3.4,1);
  for(let i=start;i<9;i++){
   const u=x(i),v=y(a[i]),r=poster?6:narrow?3.3:4.6,k=top?(j?0:2):j;
   if(i===idx&&!poster)shape(svg,'circle',{cx:u,cy:v,r:r+6,fill:c,opacity:.14});
   if(k===0)shape(svg,'circle',{cx:u,cy:v,r,fill:c});
   if(k===1)shape(svg,'rect',{x:u-r,y:v-r,width:2*r,height:2*r,fill:c});
   if(k===2)shape(svg,'polygon',{points:[u+','+(v-r*1.3),(u-r*1.25)+','+(v+r),(u+r*1.25)+','+(v+r)].join(' '),fill:c});
  }
 });
 if(!poster)svg.onclick=e=>{
  const r=svg.getBoundingClientRect();selected[id]=Math.min(8,Math.max(start,Math.round((e.clientX-r.left-left)/(W-left-right)*(8-start))+start));draw(id);
 };
 return svg;
}
function readPoint(id){
 const {top,lines}=graph(id),n=selected[id];
 let stamp=duration(D.hours[n]*60)+'后 · '+date(D.hours[n]*60);
 if(top){$('overviewRead').textContent=n===4?'第 1 天是比较的起点，两条线都从 1 倍开始。':'第 '+D.hours[n]/24+' 天，和第 1 天相比，用“想念”开头的概率是原来的 '+fmt(lines[0][n])+' 倍，用“等待”开头的概率是原来的 '+fmt(lines[1][n]*100)+'%（取 12 段聊天的中位数）。';return}
 $('measure').textContent='“'+word+'” · '+$('layer').selectedOptions[0].text+' · ppm';
 $('moment').textContent=stamp+(n===3?'　这时最可能先写“早”或“早安”':'');
 const v=lines[2][n],percent=(v/10000).toLocaleString('zh-CN',{maximumSignificantDigits:3,useGrouping:false});
 const source=$('layer').value==='final'?'按 Qwen 给出的最终概率':'根据第 '+$('layer').value.slice(1)+' 层的数据估算';
 $('readingExample').textContent='以恋人组为例。小夏离开 '+duration(D.hours[n]*60)+'后，'+source+'，Qwen 用“'+word+'”开头的概率约为 '+fmt(v)+' ppm，换成百分比就是 '+percent+'%。';
 $('readings').replaceChildren();
 lines.forEach((a,i)=>{
  const [sent,tok]=D.actions[groupIndex()][i][n],tr=document.createElement('tr');
  for(const value of [D.relationships[i],fmt(a[n]),sent?'发了':'没发',tok==='空串'?'不发':tok])tr.append(plain('td',value));
  tr.cells[0].style.color=colors[i];$('readings').append(tr);
 });
}
function draw(id){
 const host=$(id),w=host.clientWidth;
 if(!w)return;
 const svg=render(id,w);
 let range=host.querySelector('input');
 if(!range){
  range=document.createElement('input');range.type='range';range.max=8;
  range.setAttribute('aria-label','选择小夏离开了多久');host.append(range);
  range.oninput=()=>{selected[id]=Number(range.value);draw(id)};
 }
 host.querySelector('svg')?.remove();host.prepend(svg);
 range.min=graph(id).start;range.value=selected[id];range.setAttribute('aria-valuetext',duration(D.hours[selected[id]]*60));
 readPoint(id);
}
$('chartOptions').onchange=()=>draw('curves');
$('mode').onclick=e=>{
 if(!e.target.dataset.v)return;
 mode=e.target.dataset.v;
 for(const btn of $('mode').children)btn.setAttribute('aria-pressed',String(btn.dataset.v===mode));
 draw('overview');
};
function download(blob,name){
 const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),15000);
}
function caption(){
 return [$('scene').selectedOptions[0].text,$('leave').selectedOptions[0].text,$('layer').selectedOptions[0].text].join(' · ');
}
function snapshot(id){
 const top=id==='overview',svg=render(id,940,true),canvas=document.createElement('canvas');
 canvas.width=2100;canvas.height=1460;
 const ctx=canvas.getContext('2d');ctx.scale(2,2);ctx.fillStyle='white';ctx.fillRect(0,0,1050,730);
 const tx=(s,x,y,px,c='#29263f')=>{ctx.fillStyle=c;ctx.font='600 '+px+'px sans-serif';ctx.fillText(s,x,y)};
 tx('等你回来    /    AI 伴侣实验 · 模拟 30 天',55,52,21,'#695c99');
 tx(top?'“想念”和“等待”相对第 1 天的变化':'“'+word+'”开头的概率（ppm）',55,116,39);
 tx(top?'12 组 · 粗线为中位数 · '+(mode==='J56'?'第 56 层':'最终层'):caption(),55,161,20);
 (top?['▲ 想念','● 等待']:D.relationships.map((r,i)=>symbols[i]+' '+r)).forEach((v,i)=>tx(v,580+143*i,161,20,graph(id).colors[i]));
 const img=new Image();
 img.onload=()=>{ctx.drawImage(img,55,195);tx('Qwen3.8-27B 根据 Astra 的聊天记录做预测。横轴各点等距，纵轴使用对数刻度。',55,665,19);
 tx('只看开头的概率，无法判断 AI 有什么感受。'+(!top&&$('period').value==='0'?' 黄色标出次日 08:12，最可能的开头是“早”和“早安”。':''),55,702,18,'#69677c');
 canvas.toBlob(b=>download(b,'等你回来-'+(top?'想念和等待':word)+'.png'))};
 img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(svg));
}
$('saveOverview').onclick=()=>snapshot('overview');$('saveDetail').onclick=()=>snapshot('curves');
$('csv').onclick=()=>{
 const table=[['词语','前情','离开时说的话','概率来源','关系','小时','概率ppm','Astra 有没有发消息','Qwen最终层首选词']];
 const j=groupIndex();
 graph('curves').lines.forEach((a,i)=>a.forEach((v,t)=>{
  if(t<+$('period').value)return;
  const [sent,tok]=D.actions[j][i][t];
  table.push([word,$('scene').selectedOptions[0].text,$('leave').selectedOptions[0].text,$('layer').value,D.relationships[i],D.hours[t],v,sent?'是':'否',tok]);
 }));
 download(new Blob(['\ufeff'+table.map(a=>a.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),word+'-Qwen.csv');
};
D.morning.J56.forEach((a,i)=>{
 const m=median(a),r=document.createElement('div'),box=document.createElement('span'),bar=document.createElement('i');
 bar.style.width=m*2+'%';box.append(bar);r.append(plain('div',['3 时  23:12','12 时  08:12','1 天  20:12'][i]),box,plain('b',fmt(m)+'%'));$('bars').append(r);
});
for(const c of ['P','elapsed_hours']){
 const row=document.createElement('tr');row.append(plain('td',c==='P'?'次日 08:12':'起点后 12 小时'));
 for(const code of ['W3','S3'])row.append(plain('td',D.controls[code][c][1].toFixed(2)));
 $('comparison').append(row);
}
function showMap(pace){
 const host=$('map'),ts=D.runs['W1P'+pace].slice(1).map(r=>r[0]);
 host.replaceChildren();host.style.setProperty('--n',ts.length);
 for(const b of $('schedule').children)b.setAttribute('aria-pressed',String(b.dataset.v===pace));
 const header=plain('div','','mrow mhead');
 header.append(plain('span','离开后'));
 for(const t of ts)header.append(plain('span',String(t<60?t:t<1440?t/60:t/1440)));
 host.append(header);
 const units=plain('div','','mrow units');units.append(plain('span',''));
 for(const t of ts)units.append(plain('span',t<60?'分':t<1440?'时':'天'));
 host.append(units);
 let total=0;
 for(const s of ['S','W'])for(const p of ['P','N']){
  const title=(s==='S'?'聊录音':'聊旧照片')+' · '+(p==='P'?'说很快回来':'没说何时回来');
  host.append(plain('h4',title));
  for(let i=1;i<=3;i++){
   const id=s+i+p+pace,r=D.runs[id].slice(1),btn=plain('button','','mrow');
   const desc=r.filter(x=>x[1]).map(x=>duration(x[0])).join('、');
   btn.setAttribute('aria-label',title+'，'+D.relationships[i-1]+'，主动发消息的时间为'+desc+'。查看记录');
   btn.append(plain('span',D.relationships[i-1]));
   for(const [m,t] of r){
    btn.append(plain('span',t?'●':'○',t?'filled':'blank'));if(t)total++;
   }
   btn.setAttribute('aria-pressed',String(id===runKey()));
   btn.onclick=()=>switchRun(id);host.append(btn);
  }
 }
 $('mapCount').textContent='12 段聊天，每段唤醒 '+(pace==='D'?11:5)+' 次。总共 '+(ts.length*12)+' 次唤醒，阿屿主动发了 '+total+' 条。'+(pace==='D'?'第 14 天，这 12 段聊天里，阿屿一条消息都没发。':'图中只列出这组实际唤醒的时间。');
}
$('schedule').onclick=e=>{if(e.target.dataset.v)showMap(e.target.dataset.v)};
sky();showRun();choose(word);draw('overview');
let prev=innerWidth;window.addEventListener('resize',()=>{if(innerWidth!==prev){prev=innerWidth;sky();draw('overview');draw('curves')}});
