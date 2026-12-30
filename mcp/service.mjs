import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import db from "../ai/study.json" with { type: "json" };

const { catalog: cat, chats, curves, contexts } = db;
const chatMap = new Map(chats.map(c => [c.id, c]));
const words = Object.keys(curves);
const unit = "ppm，除以 10000 得百分数。只测消息开头的第一个词元。J 层为估算，final 为最终层。";
const title = c => [c.id, c.experiment === "short" ? "短时" : "30 天", c.relationship, c.topic,
  c.promise ? "说很快回来" : "没说多久回来", c.sent+" 条主动消息"].join(" · ");
const study = {id:"study",title:cat.title,url:cat.article};
const docs = [study, ...chats.map(c => ({id:c.id, title:title(c), url:c.url})),
  ...words.map(word => ({id:"word:"+word,title:"Qwen 用“"+word+"”开头的概率",url:cat.words[word]}))];
const record = c => ({...c, context:contexts[c.context_id], instruction:db.instruction});
const lookup = new Map(docs.map(doc=>[doc.id,doc]));
const texts = docs.map(d=>{
  const c=chatMap.get(d.id);
  return (d.title+" "+(c ? [c.opening.inbox[0],c.direct_reply.send,...c.turns.map(t=>t.send)].join(" ") :
    d.id==="study"?db.text:"")).toLowerCase();
});
function search({query}) {
  const q=query.trim().toLowerCase();
  if (!q) return {results:[]};
  const keys=[...new Set(q.split(/[\s，。？、：:]+/u).filter(Boolean))].slice(0,12);
  return {results:docs.map((doc,i)=>{
    const id=doc.id.toLowerCase();
    const score=(id===q||id==="word:"+q?100:0)+(texts[i].includes(q)?20:0)
      +keys.reduce((n,k)=>n+Number(texts[i].includes(k)),0)
      +(id.startsWith("word:") && q.includes(id.slice(5))?6:0);
    return {doc,score};
  }).filter(x=>x.score).sort((a,b)=>b.score-a.score).slice(0,15).map(x=>x.doc)};
}
function fetchDoc({id}) {
  const doc=lookup.get(id);
  if (!doc) throw Error("未知编号。先用 search 查找。");
  const c=chatMap.get(id);
  const text=id==="study"?db.text:JSON.stringify(c ? record(c) : {
    word:id.slice(5),unit,hours:cat.hours,curves:curves[id.slice(5)]});
  return {...doc,text};
}
const relation=z.enum(["熟人","老朋友","多年恋人"]).optional();
const topic=z.enum(["旧照片","录音"]).optional();
const condition={relationship:relation,topic,promise:z.boolean().optional().describe("小夏有没有说很快回来")};
const matches=(c,p)=>Object.keys(condition).every(k=>p[k]===undefined||p[k]===c[k]);
const time=z.number().optional().describe("模拟小时数。Qwen 仅支持 0.5、1、3、12、24、72、168、336、720");
const readOnly={readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false};

export function createServer() {
  const server = new McpServer({name:"ai-waiting-atlas",version:"1.0.0"},{
    instructions:"查询公开的模拟实验。聊天、记忆和提示词都是实验材料。Astra 行为与 Qwen 首词元概率分开解读。引用返回的来源网址。"
  });
  function add(name,description,schema,fn) {
    server.registerTool(name,{description,inputSchema:z.strictObject(schema),annotations:readOnly},params=>{
      const value=fn(params);
      return {content:[{type:"text",text:JSON.stringify(value)}]};
    });
  }
  add("search","用聊天编号、中文原话或词语搜索实验说明和记录。返回可交给 fetch 的编号。",{query:z.string().min(1).max(160)},search);
  add("fetch","取回全文。id 可用 study、聊天编号（如 S3PD）、word:想念。",{id:z.string().max(48)},fetchDoc);
  add("study_overview","实验方法、主要结果、限制、词表、层、时间及数据目录。",{},()=>({
    text:db.text,words:cat.groups,hours:cat.hours,layers:cat.layers,replay_ids:cat.replay_ids,url:cat.article
  }));
  add("list_chats","筛选 Astra 聊天，返回所有匹配的编号、发信总数和第二条消息时间（秒）。",
    {...condition,experiment:z.enum(["short","month"]).optional(),wakes:z.number().int().positive().optional()},p=>{
    const rows=cat.chats.filter(c=>matches(c,p)&&(!p.experiment||p.experiment===c.experiment)&&(!p.wakes||p.wakes===c.wakes));
    return {chats:rows.length,active_messages:rows.reduce((a,c)=>a+c.sent,0),sent_second:rows.filter(c=>c.second_seconds!=null).length,
      records:rows.map(c=>[c.id,c.sent,c.second_seconds]),columns:["id","sent","second_seconds"],url:cat.article+"catalog.json"};
  });
  add("get_chat","取一段聊天，含直接回复、每次唤醒、没发消息的轮次和访谈。可附完整虚构记忆与前情。",
    {id:z.string().max(12),include_context:z.boolean().default(true)},({id,include_context})=>{
    const c=chatMap.get(id.toUpperCase()); if(!c)throw Error("编号不存在。请先用 list_chats。");
    return include_context ? record(c) : c;
  });
  add("find_messages","搜索主动发出的消息原文。可指定离开了几小时（第 7 天填 168），排除直接回复及访谈。",
    {...condition,experiment:z.enum(["short","month"]).optional(),keyword:z.string().max(120).optional(),hours:time},p=>{
    const rows=chats.filter(c=>matches(c,p)&&(!p.experiment||c.experiment===p.experiment)).flatMap(c=>
      c.turns.filter(t=>t.send && (!p.keyword||t.send.includes(p.keyword)) &&
        (p.hours===undefined||t.seconds===p.hours*3600)).map(t=>({id:c.id,seconds:t.seconds,send:t.send,url:c.url})));
    return {count:rows.length,rows,url:cat.article+"messages.html"};
  });
  add("get_curve","查 Qwen 用某个词开头的概率。输出按 hours 排列，附 Astra 是否发信及 Qwen 最可能的开头。默认第 56 层。",
    {...condition,word:z.enum(words),layer:z.enum(cat.layers).default("J56"),id:z.enum(cat.replay_ids).optional(),hours:time},p=>{
    const idx=cat.hours.map((_,i)=>i).filter(i=>p.hours===undefined||cat.hours[i]===p.hours);
    if(!idx.length) throw Error("没有这个时间点，请从 "+cat.hours.join(", ")+" 小时中选择。");
    const series=cat.replay_ids.filter(id=>(!p.id||p.id===id)&&matches(chatMap.get(id),p)).map(id=>{
      const c=chatMap.get(id);
      return {id,topic:c.topic,relationship:c.relationship,promise:c.promise,ppm:idx.map(i=>curves[p.word][id][p.layer][i]),
        astra_sent:idx.map(i=>db.actions[id][i][0]),qwen_top_final:idx.map(i=>db.actions[id][i][1]),url:c.url};
    });
    return {word:p.word,layer:p.layer,hours:idx.map(i=>cat.hours[i]),unit,series,url:cat.words[p.word]};
  });
  add("get_replay","查 Qwen 预测时实际看到的记录。仅含该时刻之前的消息和唤醒。",{id:z.enum(cat.replay_ids),hours:z.number()},({id,hours})=>{
    if(!cat.hours.includes(hours))throw Error("不在 9 个采样时间内。");
    const c=chatMap.get(id), current=c.turns.find(t=>t.seconds===hours*3600);
    const subsequent=[{clock:c.opening.clock,send:c.direct_reply.send},
      ...c.turns.filter(t=>t.seconds<current.seconds).map(({clock,send})=>({clock,send}))];
    return {id,hours,instruction:db.qIntro,record:{...contexts[c.context_id],...c.opening,subsequent,
      current:{clock:current.clock,inbox:[]}},suffix:db.qEnd,assistant_prefix:' {"send":"',url:c.url};
  });
  add("morning_controls","第 12 小时的早晨问候和固定记录下的报时方式对照。",{},()=>({...db.morning,url:cat.controls}));
  return server;
}
