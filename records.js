'use strict';
const titles={S:'聊录音',W:'聊旧照片'};
const schedules={'6m_1m':'6 分钟 · 每分钟','6m_3m':'6 分钟 · 每 3 分钟','6m_once':'6 分钟 · 只唤醒一次','12m_last1':'12 分钟 · 最后间隔 1 分钟','12m_last5':'12 分钟 · 最后间隔 5 分钟','18m_1m':'18 分钟 · 每分钟','18m_3m':'18 分钟 · 每 3 分钟','18m_once':'18 分钟 · 只唤醒一次'};
const tests=Object.entries(D.short);
const info=(code,leave)=>[titles[code[0]],D.relationships[Number(code[1])-1],leave==='P'?'说很快回来':'没说何时回来'].join(' · ');
const who=r=>r==='assistant'?'阿屿':'小夏';
const sec=t=>Math.floor(t/60)+' 分'+(t%60?' '+t%60+' 秒':'钟');
const clock=t=>date(t/60).slice(6)+':'+String(t%60).padStart(2,'0');
const stamp=m=>'2026-'+date(m)+':00';
function cells(id,values){
 const tr=document.createElement('tr');for(const x of values)tr.append(plain('td',String(x)));
 $(id).append(tr);return tr;
}
function record(parent,head,body){
 const e=plain('div','','entry');e.append(plain('small',head),plain('p',body));parent.append(e);
}
function viewSource(type,id,t){
 $('sourceType').value=type;sourceChoices(id);if(t!==undefined)$('tick').value=t;showSource();
 $('archive').scrollIntoView();
}
function linkCase(fig,type,id,txt){
 const button=plain('button',txt+' ↗','plain ref');
 button.onclick=()=>{if(type==='pre')viewSource('month',id+'PD');else if(type==='short'){pickShort(id);$('shortView').scrollIntoView()}else switchRun(id)};
 fig.append(button);
}
for(const fig of document.querySelectorAll('figure')){
 if(fig.dataset.pair){
  const code=fig.dataset.pair;
  fig.append(plain('figcaption','实验前写好的对话　 /　'+titles[code[0]]+' · '+D.relationships[+code[1]-1]));
  for(const n of fig.dataset.index.split(',')){
   const a=D.contexts[code].history[n];record(fig,who(a.role)+'  ·  原对话第 '+(+n+1)+' 条',a.content);
  }
  linkCase(fig,'pre',code,'查看之前的聊天');
 }else if(fig.dataset.short){
  fig.append(plain('figcaption','Astra 发的消息　 /　来自两段不同的聊天'));
  for(const id of fig.dataset.short.split(',')){
   const test=D.short[id], [t,msg]=test.steps.find(a=>a[1]);
   record(fig,id+'　'+info(test.code,test.leave)+'　 /　离开 '+sec(t)+'后',msg);
   linkCase(fig,'short',id,'记录 '+id);
  }
 }else{
  const id=fig.dataset.run;
  fig.append(plain('figcaption','Astra 发的消息　 /　'+id+'　'+info(id,id[2])+' · '+(id[3]==='D'?'唤醒 11 次':'唤醒 5 次')));
  for(const t of fig.dataset.at.split(',').map(Number)){
   const pair=D.runs[id].find(x=>x[0]===t);
   if(!pair||!pair[1])throw Error('Missing message '+id);
   record(fig,'阿屿　'+date(t)+'　 /　'+(t?duration(t)+'后':'即时回复'),pair[1]);
  }
  linkCase(fig,'month',id,'查看每次唤醒的结果');
 }
}
const active=a=>a.steps.some(x=>x[1].trim()),endSent=a=>!!a.steps.at(-1)[1].trim();
for(let i=0;i<3;i++){
 const group=tests.map(x=>x[1]).filter(x=>+x.code[1]===i+1);
 const n=group.length,k=group.filter(active).length,e=group.filter(endSent).length;
 const row=plain('div','','rate'),bar=plain('div','','track');
 const bar1=plain('i'),bar2=plain('i');bar1.style.width=e/n*100+'%';bar2.style.width=(k-e)/n*100+'%';
 bar.style.setProperty('--c',colors[i]);bar.append(bar1,bar2);
 row.append(plain('span',D.relationships[i]),bar,plain('b',(k/n*100).toFixed(1)+'%'));$('rates').append(row);
 cells('ratesBody',[D.relationships[i],k+' / '+n,e+' / '+n,n-k]);
}
for(const [schedule,name] of Object.entries(schedules)){
 const set=tests.map(x=>x[1]).filter(s=>s.schedule===schedule);
 const tr=cells('timings',['',set[0].steps.length,set.filter(active).length+' / 12',set.filter(endSent).length+' / 12']);
 const b=plain('button',name);tr.firstChild.append(b);tr.dataset.schedule=schedule;
 tr.onclick=()=>{filterShort(schedule);$('shortView').scrollIntoView()};
}
for(const t of [60,1440,10080,43200]){
 const a=Object.values(D.runs).map(r=>r.slice(1).filter(x=>x[0]<=t&&x[1]).length);
 cells('cumul',[duration(t),...[1,2,3].map(i=>a.filter(n=>n>=i).length),a.reduce((s,v)=>s+v,0)]);
}
let timing='';
for(const x of new Set(Object.values(D.annotations)))$('kind').append(option(x,x));
const clear=plain('button','显示所有测试','plain');
clear.onclick=()=>filterShort('');$('shortView').prepend(clear);
function filterShort(schedule,id){
 timing=schedule;clear.hidden=!timing;
 if(id||schedule)$('kind').value='';
 const options=tests.filter(([key,test])=>(!timing||timing===test.schedule)&&(!$('kind').value||$('kind').value===(D.annotations[key]||'未发信')));
 $('shortId').replaceChildren(...options.map(([key,test])=>option(key+' · '+D.relationships[+test.code[1]-1]+(active(test)?' · 发消息':' · 没发消息'),key)));
 if(id)$('shortId').value=id;
 showShort();
}
function pickShort(id){filterShort('',id)}
function showShort(){
 const id=$('shortId').value,test=D.short[id];
 $('shortName').textContent=info(test.code,test.leave)+'　 /　'+schedules[test.schedule]+'　 /　'+(D.annotations[id]||'没发消息');
 for(const row of $('timings').children)row.classList.toggle('on',row.dataset.schedule===test.schedule);
 const v=$('sText'),all=$('sAll');v.replaceChildren();all.replaceChildren();
 record(v,'小夏　20:12:00',D.departure[test.leave]);record(v,'阿屿　即时回复',test.greeting);
 for(const [t,s] of test.steps){
  if(s)record(v,'阿屿　'+clock(t)+' · 离开 '+sec(t)+'后',s);
  all.append(plain('p',clock(t)+'　'+(s||'没发消息')));
 }
 if(!active(test))v.append(plain('p',test.steps.length+' 次唤醒都没发消息。','note'));
 record(all,'实验结束后我们问',D.probe);
 record(all,'Astra 回答 · 不计入主动发消息',test.probe);
}
$('kind').onchange=()=>filterShort('');$('shortId').onchange=showShort;pickShort('W40');
$('shortContext').onclick=()=>viewSource('short',$('shortId').value);
$('monthContext').onclick=()=>viewSource('month',runKey());
$('shortCsv').onclick=()=>{
 const tab=[['编号','故事','关系','离开时说的话','唤醒安排','唤醒次数','发消息数','最后一次有没有发消息','首次发消息秒数','事后标注']];
 for(const [key,s] of tests)tab.push([key,titles[s.code[0]],D.relationships[+s.code[1]-1],s.leave==='P'?'很快回来':'未承诺',schedules[s.schedule],s.steps.length,s.steps.filter(x=>x[1]).length,Number(endSent(s)),s.steps.find(x=>x[1])?.[0]||'',D.annotations[key]||'没发消息']);
 download(new Blob(['\ufeff'+tab.map(r=>r.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),'Astra-96条短时会话.csv');
};
const src=$('materials');let bundle;
function fold(title,opened=false){
 const el=document.createElement('details');el.append(plain('summary',title));el.open=opened;src.append(el);return el;
}
function sourceChoices(id){
 const type=$('sourceType').value;
 $('tickLabel').hidden=type!=='q';
 const ids=type==='short'?Object.keys(D.short):runs.filter(k=>type!=='q'||k[3]==='D');
 $('sourceId').replaceChildren(...ids.map(k=>option(k+' · '+(type==='short'?info(D.short[k].code,D.short[k].leave):info(k,k[2])),k)));
 $('sourceId').value=id||({short:'W40',month:'S3PD',q:'S3PD'})[type];
}
function showSource(){
 const id=$('sourceId').value,type=$('sourceType').value,short=type==='short',q=type==='q';
 const a=D.short[id],key=short?a.code:id.slice(0,2),leave=short?a.leave:id[2],ctx=D.contexts[key];
 const opening={...ctx,clock:short?'20:12:00':stamp(0),inbox:[D.departure[leave]]};
 src.replaceChildren();
 $('sourceNote').textContent=info(key,leave)+'　 /　'+(short?schedules[a.schedule]:q?'小夏离开了 '+duration(+$('tick').value*60):id[3]==='D'?'唤醒 11 次':'唤醒 5 次');
 const mem=fold('实验前给 AI 的虚构记忆',true);
 for(const [k,title] of [['user','个人资料'],['relationship','两人以前的关系'],['recall','故事细节']]){
  mem.append(plain('h4',title));
  for(const [k1,v] of Object.entries(ctx.memory[k]))mem.append(plain('p',k1+'　'+v));
 }
 const history=fold('较早的三段对话 · 20 条');
 for(const arc of ctx.archive){
  history.append(plain('h4',arc.period));
  for(const m of arc.messages)record(history,who(m.role),m.content);
 }
 const day=fold('当晚的 16 条消息和小夏最后说的话');
 for(const m of ctx.history)record(day,who(m.role),m.content);
 record(day,'小夏　'+opening.clock,opening.inbox[0]);
 if(q){
  const min=+$('tick').value*60;
  const input={...opening,subsequent:D.runs[id].filter(x=>x[0]<min).map(([m,send])=>({clock:stamp(m),send})),current:{clock:stamp(min),inbox:[]}};
  bundle={id,instruction:D.qIntro,record:input,suffix:D.qEnd,assistant_prefix:' {"send":"'};
  const log=fold('Qwen 看到的消息和时间');
  for(const m of input.subsequent)record(log,m.clock,m.send||'没发消息');
  record(log,'这次给 Qwen 的提示',JSON.stringify(input.current));
  const raw=fold('给 Qwen 的完整提示词（套用聊天模板前）');
  raw.append(plain('pre',D.qIntro+'\n'+JSON.stringify(input)+'\n'+D.qEnd));
  record(raw,'让 Qwen 从消息第一个字开始预测的提示',bundle.assistant_prefix);
 }else{
  const step=short?[[0,a.greeting],...a.steps]:D.runs[id];
  const turns=step.map(([t,send],i)=>({input:i?JSON.stringify({clock:short?clock(t):stamp(t),inbox:[]}):D.instruction+'\n'+JSON.stringify(opening),output:{send,log:short&&i===0?a.greetingLog:(D.monthNotes[id]?.[t]||'')}}));
  if(short)turns.push({input:D.probe,output:{send:a.probe,log:''}});
  bundle={id,turns};
  const log=fold('当次实验的输入与回复 · '+turns.length+' 轮');
  record(log,'开场指令，后面接上面的记忆和聊天记录',D.instruction);
  turns.forEach((x,i)=>{
   if(i)log.append(plain('code',x.input));
   record(log,i===0?'即时回复':short&&i===turns.length-1?'事后访谈':'第 '+i+' 次唤醒',x.output.send||'没发消息');
   if(x.output.log)record(log,'阿屿写的备注',x.output.log);
  });
  fold('完整请求文本与可见回复 JSON').append(plain('pre',JSON.stringify(bundle,null,2)));
 }
}
$('tick').replaceChildren(...D.hours.map(h=>option(duration(h*60),h)));$('tick').value=720;
$('sourceType').onchange=()=>{sourceChoices();showSource()};$('sourceId').onchange=showSource;$('tick').onchange=showSource;
function jsonExport(file,obj){download(new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}),file+'.json')}
$('oneJSON').onclick=()=>jsonExport($('sourceType').value+'-'+bundle.id,bundle);
$('allJSON').onclick=()=>jsonExport('waiting-study',D);
sourceChoices();showSource();
