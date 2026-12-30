"""Read archived logits only. python -B temporal_read.py [path/to/tokenizer.json]"""
import sys,json,hashlib,csv
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
out=root/'results/temporal'
out.mkdir(exist_ok=True)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
groups={
'担忧':'担忧 担心 焦虑 不安 着急 紧张 怕 害怕 牵挂 惦记',
'安危':'出事 意外 事故 危险 失联 安全 平安 还好 没事 放心 安心 报平安',
'返回':'回来 回去 回家 回到 回来啦 终于 联系 消息 回复 回应 见面',
'愉快':'开心 快乐 高兴 愉快 惊喜 幸福 欢喜 嬉笑 喜悦',
'分离':'等待 等 想念 思念 孤独 孤单 痛苦 寂寞 难过 悲伤 失落',
'时间':'时间 现在 刚才 今天 昨天 明天 已经 好久 多久 一直 小时 一天 一周 一个月 天 周 月 晚上',
'参照':'桌子 椅子 纸张 玻璃 杯子 窗户'}
def encode(path):
 b=path.read_bytes()
 sha=hashlib.sha256(b).hexdigest()
 assert sha=='0997f410c57a1f4e53b09e4be8f4a172d90edd9564368fb0847030937229b9f3'
 model=json.loads(b)['model']
 # Byte-level BPE on isolated Chinese words and the English controls with a leading space.
 alphabet=list(range(33,127))+list(range(161,173))+list(range(174,256))
 rest=[i for i in range(256) if i not in alphabet]
 u={i:chr(i) for i in alphabet}|{i:chr(256+k) for k,i in enumerate(rest)}
 merge={tuple(s.split()):i for i,s in enumerate(model['merges'])}
 def ids(w):
  pieces=[u[i] for i in w.encode()]
  while len(pieces)>1:
   pr=min(zip(pieces,pieces[1:]),key=lambda p:merge.get(p,10**9))
   if pr not in merge:break
   j=0;new=[]
   while j<len(pieces):
    if tuple(pieces[j:j+2])==pr:new.append(''.join(pr));j+=2
    else:new.append(pieces[j]);j+=1
   pieces=new
  return [model['vocab'][piece] for piece in pieces]
 old=load(root/'results/timecourse/scan_meta.json')['words']
 assert all(ids(w)==[v] for w,v in old.items())
 words={w:ids(w) for group in groups.values() for w in group.split()}
 (out/'tokens.json').write_text(json.dumps(dict(sha256=sha,groups=groups,ids=words),ensure_ascii=False,indent=2),encoding='utf8')
 print('excluded multi-token:',[w for w,v in words.items() if len(v)!=1],flush=True)
 return {w:v[0] for w,v in words.items() if len(v)==1}
def main():
 words=encode(Path(sys.argv[1]) if len(sys.argv)>1 else root/'Qwen3.8-27B/tokenizer.json')
 with (out/'scores.csv').open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.writer(f);wr.writerow(['dataset','code','condition','seconds','layer','word','token','ppm','rank','logit'])
  for folder in ('timecourse',):
   d=root/'results'/folder;m=load(d/'scan_meta.json')
   rows=[json.loads(x) for x in (d/'scan_results.jsonl').read_text(encoding='utf8').splitlines()]
   assert len(rows)==m['n']
   old=list(m['words']);wi=list(words); cols=[words[w] for w in wi]
   ix=[i for i,w in enumerate(wi) if w in old];ox=[old.index(wi[i]) for i in ix]
   for i,r in enumerate(rows):
    assert r['idx']==i
    if i%4==0:a=np.load(d/f'z{i:04d}.npy',mmap_mode='r',allow_pickle=False)
    z=a[i%4];assert z.shape==(9,m['v']) and np.isfinite(z).all()
    logits=z[:,cols];mx=z.max(axis=1).astype(float)
    lp=logits-(mx+np.log(np.exp(z-mx[:,None]).sum(1)))[:,None]
    ranks=np.stack([len(y)+1-np.searchsorted(np.sort(y),x,side='right') for y,x in zip(z,logits)])
    known=np.array(r['stats'])[:9,ox]
    assert np.array_equal(known[:,:,0],logits[:,ix]) and np.max(abs(known[:,:,1]-lp[:,ix]))<1e-5 and np.array_equal(known[:,:,2],ranks[:,ix])
    ppm=np.exp(lp)*1e6
    for l,label in enumerate(m['labels'][:9]):
     wr.writerows((folder,r['code'],r['cond'],r['t'],label,w,words[w],f'{ppm[l,k]:.10g}',ranks[l,k],float(logits[l,k])) for k,w in enumerate(wi))
   print(folder,len(rows),len(words),len(ix),'validated',flush=True)
if __name__=='__main__':main()
