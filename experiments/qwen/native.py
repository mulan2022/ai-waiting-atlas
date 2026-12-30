"""Clean, native Transformers-only fit."""
import fit as F
import study as S
from network import *

results=root/'native'
results.mkdir(exist_ok=True)
F.out=results

def check_native(m,head,lens):
    # Same sampled rows, now independently evaluate with a different batch size.
    ids=F.corpus()
    groups=torch.tensor_split(lens['rows'],300)
    checks=[]
    for j in [0,74,149,224,299]:
        guard()
        selected=groups[j][0].to(dev)
        cot=torch.stack([lens['dirs'][0],nn.functional.one_hot(selected,D).float()])
        fresh=F.batch_vjps(m,ids[j],cot)
        saved=lens["J"][:,selected].float()
        cosine=nn.functional.cosine_similarity(fresh[:,1],saved,dim=-1)
        errors=(fresh[:,1]-saved).norm(dim=-1)/fresh[:,1].norm(dim=-1)
        log('native row consistency',j,cosine.min().item(),errors.max().item())
        checks.append(dict(index=j,cosine=cosine.tolist(),relative=errors.tolist()))
    (results/'audit.json').write_text(pack(checks))

if __name__=='__main__':
    guard(True)
    m,head=load()
    assert all(l.linear_attn.chunk_gated_delta_rule==F.reference for l in m.layers if hasattr(l,'linear_attn'))
    log('original Torch DeltaNet for all 300')
    if not (results/'finite.json').exists():F.check_real(m,head)
    lens=F.fit(m,head)
    if not (results/'audit.json').exists():check_native(m,head,lens)
    log('NATIVE COMPLETE',torch.cuda.max_memory_allocated()/2**30)
