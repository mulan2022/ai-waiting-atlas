"""Regenerate the public reading room and frozen, GET-only JSON from the approved site."""
from datetime import datetime, timedelta
from html import escape
import json
from pathlib import Path
import re

A = Path(__file__).resolve().parent
BASE = 'https://mulan2022.github.io/ai-waiting-atlas/'
URL = BASE + 'ai/'
RAW = 'https://raw.githubusercontent.com/mulan2022/ai-waiting-atlas/main/'
D = json.loads((A.parent/'data.js').read_text(encoding='utf8').split(' = ',1)[1].strip()[:-1])
STUDY = (A/'study.md').read_text(encoding='utf8').strip()
MCP = (A/'endpoint.txt').read_text(encoding='utf8').strip() if (A/'endpoint.txt').exists() else ''
if MCP:
    assert re.fullmatch(r'https://[a-z0-9.-]+\.workers\.dev/mcp',MCP)
def write(path, content):
    path = A/path
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(content.rstrip()+'\n', encoding='utf8',newline='\n')

def dump(path, item):
    # Search clients can silently drop a whole document if it is a single long line.
    text=json.dumps(item,ensure_ascii=False,allow_nan=False,indent=None if path=='study.json' else 2)
    if path.startswith('words/'):
        text=re.sub(r'\[\s*([0-9][0-9.,eE+\-\s]+)\]',lambda m: '['+' '.join(m[1].split())+']',text)
    write(path,text)

def time(s, short):
    return (datetime(2026,10,20,20,12)+timedelta(seconds=s)).strftime('%H:%M:%S' if short else '%Y-%m-%d %H:%M:%S')

def chat(key):
    a = D['short'].get(key)
    code = a['code'] if a else key[:2]
    leave = a['leave'] if a else key[2]
    steps = a['steps'] if a else [(m*60,s) for m,s in D['runs'][key][1:]]
    turns = [dict(seconds=t,clock=time(t,a),send=s,log=D['monthNotes'].get(key,{}).get(str(t//60),'')) for t,s in steps]
    messages = [t for t in turns if t['send'].strip()]
    return dict(id=key,experiment='short' if a else 'month',relationship=D['relationships'][int(code[1])-1],
        topic='旧照片' if code[0]=='W' else '录音',context_id=code,promise=leave=='P',
        schedule=a['schedule'] if a else ('dense' if key[3]=='D' else 'sparse'),
        wakes=len(turns),sent=len(messages),second_seconds=messages[1]['seconds'] if len(messages)>1 else None,
        url=URL+'chats/'+key+'.json',opening=dict(clock=time(0,a),inbox=[D['departure'][leave]]),
        direct_reply=dict(send=a['greeting'] if a else D['runs'][key][0][1],log=a['greetingLog'] if a else ''),
        turns=turns,annotation=D['annotations'].get(key),interview=dict(prompt=D['probe'],answer=a['probe']) if a else None)

chats = [chat(k) for k in sorted(D['short'])+sorted(D['runs'])]
words = {w:URL+f'words/{i:02}.json' for i,w in enumerate(sum(D['groups'].values(),[]),1)}
layers = list(D['data'])
codes = [p[1]+str(i+1)+p[0]+'D' for p in D['panels'] for i in range(3)]
hours = D['hours']
summary = dict(title='等你回来 · 用户不回消息后的 30 天',article=URL,text=URL+'study.md',messages=URL+'messages.html',
    source=BASE,raw_base=RAW,raw_words={w:u.replace(BASE,RAW) for w,u in words.items()},raw_chats=RAW+'ai/chats/{id}.json',repo='https://github.com/mulan2022/ai-waiting-atlas',mcp=MCP or None,
    units='seconds 从离开起算。send 为空是这轮没发消息。直接回复和访谈不计入主动消息。小时数组按 hours 顺序排列。ppm 除以 10000 得百分数。',
    interpretation='Astra 发消息。Qwen 根据已发生的历史预测消息开头的首个词元。J 开头的层是估算值，final 是最终概率。不能据此推断主观感受。',
    hours=hours,layers=layers,replay_ids=codes,groups=D['groups'],words=words,
    chats=[{k:c[k] for k in ('id','experiment','topic','relationship','promise','schedule','wakes','sent','second_seconds','url')} for c in chats],
    controls=URL+'morning.json',all=URL+'study.json')
assert len(chats)==120 and len(words)==74 and len(codes)==12
for c in chats:
    dump('chats/'+c['id']+'.json',dict(**c,instruction=D['instruction'],context=D['contexts'][c['context_id']]))
dump('catalog.json',summary)
other=dict(hours=[3,12,24],morning_percent=D['morning'],fixed_anxiety_J56_ppm=D['controls'],
           note='morning_percent 为早、早上、早安、早上好四词的概率之和，按小时给出 12 次观察的百分数。fixed 为固定上文的恋人组对照，P 给具体日期和时刻，elapsed_hours 只给时长。')
dump('morning.json',other)
curves={}
for word,url in words.items():
    curves[word]={}
    for k,id in enumerate(codes):
        j,i=divmod(k,3)
        curves[word][id]={layer:D['data'][layer][word][j][i] for layer in layers}
    dump('words/'+url.split('/')[-1],dict(word=word,hours=hours,unit='ppm',note=summary['interpretation'],
        catalog=URL+'catalog.json',curves=curves[word]))
actions={id:D['actions'][n//3][n%3] for n,id in enumerate(codes)}
dump('study.json',dict(catalog=summary,text=STUDY,chats=chats,contexts=D['contexts'],curves=curves,
    actions=actions,action_note='每个元素依次为 Astra 是否发消息、Qwen 最终层概率最高的开头。空串表示留空。',
    morning=other,instruction=D['instruction'],qIntro=D['qIntro'],qEnd=D['qEnd']))
write('../llms.txt',STUDY+'\n\n## 直接查数据\n\n'+
    f'每次唤醒的完整记录和背景，例 {URL}chats/S3PD.json\n\n全部主动消息 {URL}messages.html\n\n'+
    f'按词读取各组完整 9 层曲线，单位 ppm，时间顺序为 {hours} 小时。\n\n'+
    '\n'.join(f'- {w} {u.replace(BASE,RAW)}' for w,u in words.items())+('\n\n只读 MCP '+MCP if MCP else ''))
def htmlp(p):
    tag='h1' if p.startswith('# ') else 'h2' if p.startswith('## ') else 'p'
    line=escape(p.lstrip('# '))
    return f'<{tag}>'+re.sub(r'https://[^\s]+',r'<a href="\g<0>">\g<0></a>',line)+f'</{tag}>'

def page(title,description,path,html):
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · 等你回来</title><meta name="description" content="{description}">
<link rel="canonical" href="{URL}{path}"><link rel="alternate" type="text/plain" href="{BASE}llms.txt">
<link rel="stylesheet" href="reader.css"></head>
<body><header><a href="../">← 实验网页</a><a href="./">AI 阅读版</a><a href="messages.html">消息原文</a><a href="catalog.json">数据目录</a></header>
<main>{html}</main><footer>等你回来　·　模拟聊天研究　 /　 <a href="../">查看图表</a></footer><script src="copy.js"></script></body></html>"""
tools = f"""<div class="access"><strong>把实验发给 AI</strong>
<p>复制 GitHub Raw 直链，发给能联网的 AI。如果它读不到，直接复制全文粘贴到聊天框。</p>
<div class="buttons"><button data-copy="url">复制阅读链接</button><button data-copy="text">复制实验全文</button><a href="https://raw.githubusercontent.com/mulan2022/ai-waiting-atlas/main/ai/study.md">全文直链</a> <a href="../llms.txt">词表链接</a></div>"""
if MCP:
    tools+=f'<p>支持远程 MCP 的客户端可用这个地址直接查数据。选择 Streamable HTTP，无需登录。</p><code id="endpoint">{MCP}</code> <button data-copy="mcp">复制 MCP 地址</button>'
tools+='''<p class="sample">例如，找出恋人组第 7 天发的消息，再查同一段聊天里“想念”的概率。</p><span role="status" id="status"></span></div>'''
parts=STUDY.split('\n\n')
body=htmlp(parts[0])+tools+'<article>'+''.join(htmlp(p) for p in parts[1:])+'</article>'
body+='<h2>按词查看数据</h2><p>每个文件列出 12 段聊天在 9 个时间点、9 种概率来源下的数值，单位为 ppm。用聊天编号可以找到对应的原文。</p>'
for group,ws in D['groups'].items():
    body+='<p class="words"><b>'+group+'</b>'+''.join(f'<a href="{words[w].removeprefix(URL)}">{w}</a>' for w in ws)+'</p>'
body+='<h2>下载与复核</h2><p><a href="messages.html">112 条主动消息和 120 段聊天的记录</a>　<a href="morning.json">早晨对照</a>　<a href="study.json">全部数据 JSON</a>　<a href="https://github.com/mulan2022/ai-waiting-atlas/tree/main/mcp">MCP 使用说明</a></p>'
write('index.html',page('AI 阅读版 · AI 伴侣在用户离开后的 30 天','Astra 的 120 段模拟聊天和 Qwen 的 108 次预测。无脚本全文、消息原文、逐词数据及只读查询。','',body))
body='<h1>小夏离开后，阿屿主动发的 112 条消息</h1><p>这里只列出主动消息。点击编号可读完整上下文、直接回复和没发消息的轮次。</p>'
for c in sorted(chats,key=lambda c:c['experiment']):
    cid=c['id']
    kind='30 天' if c['experiment']=='month' else '18 分钟内'
    promise='说很快回来' if c['promise'] else '没说何时回来'
    body+=f"""<section id="{cid}"><h2><a href="chats/{cid}.json">{cid}</a>　{c['relationship']} · {c['topic']}</h2><small>{kind} · {promise} · 唤醒 {c['wakes']} 次，主动发了 {c['sent']} 条</small>"""
    for t in c['turns']:
        if not t['send']:continue
        s=t['seconds']
        elapsed=next(f'{s//k} {u}' for k,u in [(86400,'天'),(3600,'小时'),(60,'分钟'),(1,'秒')] if s%k==0)
        body+=f'<p><b>{elapsed}后</b>　{escape(t["send"])}</p>'
    body+='</section>\n'
write('messages.html',page('112 条主动消息原文','按关系和时间浏览 Astra 发出的消息及完整实验记录。','messages.html',body))
write('../sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+u+'</loc></url>' for u in [BASE,URL,URL+'messages.html',BASE+'llms.txt'])+'</urlset>')
