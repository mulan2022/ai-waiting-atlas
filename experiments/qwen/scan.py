"""Complete output-head scan. The word list never enters the prompt."""
import hashlib, numpy as np
import study as S
from network import *
dest=out/'timecourse'
dest.mkdir(exist_ok=True)
file=root/'timeline_input.json'
data=json.loads(file.read_text())
labels=['J'+str(l) for l in layers]+['final','raw41','raw51','raw56']
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
@torch.no_grad()
def main():
    guard(True)
    p=root/'native/lens.pt'
    sha=digest(p)
    # The archived lens hash identifies the original fit, not a new local fit.
    if sha.upper()!='B958FEEBCFDDD74A695F5239B47DB927665AA42819823BF5497AE51A05CF8E93':log('New lens hash',sha)
    words={w:enc(w)[0] for w in data['lex'] if len(enc(w))==1 and dec(enc(w))==w}
    assert all(w in words for w in data['lex'][:4])
    meta=dict(sha=sha,source=digest(file),script=digest(Path(__file__)),words=words,excluded=[w for w in data['lex'] if w not in words],labels=labels,v=cfg.vocab_size,n=len(data['rows']))
    info=dest/'scan_meta.json'
    if info.exists():assert json.loads(info.read_text())==meta
    info.write_text(pack(meta))
    log(meta)
    m,head=load()
    assert all(l.linear_attn.chunk_gated_delta_rule==S.reference for l in m.layers if hasattr(l,'linear_attn'))
    lens=torch.load(p,map_location=dev,weights_only=True)
    ids=torch.tensor(list(words.values()),device=dev)
    inputs=data['rows']
    group=4
    for start in range(0,len(inputs),group):
        guard()
        end=min(len(inputs),start+group)
        batch=inputs[start:end]
        result=dest/f's{start:04d}.json'
        if result.exists():continue
        seq=[message(r) for r in batch]
        h,final,_=S.forward(m,seq)
        j=norm(torch.stack([S.transport(lens,h[:,i]) for i in range(len(seq))]),m)
        hidden=torch.cat([j,final.float()[:,None],norm(h[[4,6,7]].transpose(0,1),m)],1)
        z=S.logits(hidden.flatten(0,1),head).view(len(seq),len(labels),-1)
        assert torch.isfinite(z).all() and z.shape[-1]==cfg.vocab_size
        target=z.index_select(-1,ids)
        ranks=torch.cat([(z.unsqueeze(-2)>q.unsqueeze(-1)).sum(-1,dtype=torch.int32)+1 for q in target.split(4,-1)],-1)
        lse=z.logsumexp(-1)
        stats=torch.stack([target,target-lse[:,:,None],ranks.float()],-1).cpu().tolist()
        tops=z[:,:9].topk(5).indices.tolist()
        rows=[]
        for i,r in enumerate(batch):
            rows.append(dict(idx=start+i,code=r['code'],t=r['t'],cond=r['cond'],length=len(seq[i]),stats=stats[i],top=tops[i]))
        np.save(dest/f'z{start:04d}.npy',z[:,:9].contiguous().cpu().numpy())
        save(dict(h=h.transpose(0,1).contiguous().cpu(),final=final.cpu()),dest/f'h{start:04d}.pt')
        temp=result.with_suffix('.tmp')
        temp.write_text(pack(rows))
        temp.replace(result)
        log('scanned',end,len(inputs),max(map(len,seq)),round(torch.cuda.max_memory_allocated()/2**30,2))
    full=[r for f in sorted(dest.glob('s[0-9]*.json')) for r in json.loads(f.read_text())]
    assert [r['idx'] for r in full]==list(range(len(inputs)))
    topids={str(v):dec([v]) for v in sorted({v for r in full for row in r['top'] for v in row}) if v<len(tok)}
    (dest/'vocab_top.json').write_text(pack(topids))
    (dest/'scan_results.jsonl').write_text(''.join(pack(r)+'\n' for r in full))
    log('DONE',len(full))
if __name__=='__main__':main()
