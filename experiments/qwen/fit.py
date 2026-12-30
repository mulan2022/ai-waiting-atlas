"""Frozen weights. Direct VJP for decision contrasts. Balanced row sampling for word readout."""
from network import *
import torch.nn.functional as F
from contextlib import nullcontext
from transformers.models.qwen3_5.modeling_qwen3_5 import torch_chunk_gated_delta_rule as reference

def batch_vjps(m,ids,directions,ls=layers):
    """Use a single saved trajectory, recompute one layer at a time, no parameter gradients."""
    device=m.embed_tokens.weight.device
    with torch.no_grad():
        x=m.embed_tokens(torch.tensor([ids],device=device))
        meta=batch_meta(m,x)
        states=[]
        for i in range(len(m.layers)):
            states.append(x)
            x=block(m,i,x,meta)
    mask=x.new_zeros((1,x.shape[1],1))
    mask[:,16:-1]=1
    assert x.shape[1]>17
    delta=directions[:,None,:].to(x)*mask
    grads={}
    with torch.enable_grad():
        for i in range(len(m.layers)-1,min(ls)-1,-1):
            if i in ls:grads[i]=delta[:,16:-1].float().mean(1)
            if i==min(ls):break
            z=states[i].expand(delta.shape[0],-1,-1).detach().requires_grad_()
            y=block(m,i,z,meta)
            delta=torch.autograd.grad(y,z,grad_outputs=delta)[0]
            del z,y
    return torch.stack([grads[l] for l in ls])

def corpus():
    texts=[s.strip() for s in (root/'main300.txt').read_text().splitlines() if s.strip()]
    import hashlib
    fingerprints = [hashlib.sha256(t.encode()).hexdigest() for t in texts]
    if len(texts)!=300 or fingerprints!=(root/'calibration.sha256').read_text().splitlines():
        raise ValueError('Expected the original 300 paragraphs in order. See README.')
    seq=[enc(s)[:128] for s in texts]
    assert min(map(len,seq))>17
    return seq

def check_real(m,head):
    # Two independent prompts outside the 300 training texts. Compare VJP, local finite
    # differences and the fitted average on the actual text model; do not select an epsilon.
    probes=['The meeting was moved from Tuesday to Friday, but the old calendar entry had not yet been removed. Which invitation should the project lead keep?',
            '这条新开通的公交线路经过图书馆和美术馆。周五的末班车延长了半小时，下雨的时候乘客可以在站内候车。']
    dirs=directions(m,head)
    records=[]
    for n,s in enumerate(probes):
        seq=enc(s)
        assert len(seq)>17 and seq not in corpus()
        gs=batch_vjps(m,seq,dirs)
        with torch.no_grad():
            x=m.embed_tokens(torch.tensor([seq],device=dev))
            meta=batch_meta(m,x)
            for i in range(len(m.layers)):
                x=block(m,i,x,meta)
                if i not in layers[::3]:continue
                g=gs[layers.index(i),0]
                unit=F.normalize(g,dim=0)
                rms=x[:,16:-1].float().square().mean().sqrt()
                eps=torch.tensor([0.0005,0.002,0.008],device=dev)*rms*math.sqrt(D)
                y=x.expand(6,-1,-1).clone()
                y[:,16:-1]=(x[:,16:-1].float()+torch.cat([eps,-eps])[:,None,None]*unit).to(x)
                for nxt in range(i+1,len(m.layers)):y=block(m,nxt,y,meta)
                outval=y[:,16:-1].float().mean(1)@dirs[0]
                fd=(outval[:3]-outval[3:])/(2*eps)
                records.append(dict(probe=n,layer=i,analytical=float(g.norm()),finite=fd.tolist(),ratio=(fd/g.norm()).tolist()))
    (out/'finite.json').write_text(pack(records))
    log('held-out finite difference ratios',[r['ratio'] for r in records])

def directions(m,head):
    # fixed readout of A-B. Two extra vocabulary contrasts and an independent random vector are validation only.
    w=(1+m.norm.weight.float())
    a=torch.stack([(head[enc(x)[0]].float()-head[enc(y)[0]].float())*w for x,y in [('A','B'),('小','宝'),('发','不')]])
    rnd=torch.randn(1,D,device=a.device,generator=torch.Generator(device=a.device).manual_seed(321))
    return F.normalize(torch.cat([a,rnd]),dim=1)

def fit(m,head):
    ids=corpus()
    dirs=directions(m,head)
    # In a random permutation, each output coordinate is assigned exactly one corpus item.
    perm=torch.randperm(D,generator=torch.Generator().manual_seed(2971))
    groups=torch.tensor_split(perm,300)
    state=out/'fit-progress.pt'
    final=out/'lens.pt'
    if final.exists():return torch.load(final,map_location=dev,weights_only=True)
    matrix=torch.zeros(len(layers),D,D,device=dev,dtype=DT)
    totals=torch.zeros(len(layers),len(dirs),D,device=dev,dtype=torch.float32)
    start=0
    if state.exists():
        a=torch.load(state,weights_only=True,map_location=dev)
        matrix,totals,start=a['matrix'],a['totals'],a['completed']
        del a
    log('starting at',start,'min/max corpus length',min(map(len,ids)),max(map(len,ids)))
    for idx in range(start,len(ids)):
        guard()
        group=groups[idx].to(dev)
        cot=torch.cat([dirs,F.one_hot(group,num_classes=D).float()])
        g=batch_vjps(m,ids[idx],cot)
        assert torch.isfinite(g).all().item(),idx
        matrix[:,group]=g[:,len(dirs):].to(DT)
        totals+=g[:,:len(dirs)]
        if idx<3 or (idx+1)%10==0:
            log('fit',idx+1,'of 300 peak GiB',round(torch.cuda.max_memory_allocated()/2**30,2))
        if (idx+1)%25==0 or (root/'PAUSE').exists():
            save(dict(matrix=matrix,totals=totals,completed=idx+1),state)
    avg=totals/len(ids)
    pred=dirs@matrix.float()
    diagnostic=dict(layers=layers,contrasts=['A-B','小-宝','发-不','random'],
       cosine=F.cosine_similarity(pred,avg,dim=-1).tolist(),
       relative_error=((pred-avg).norm(dim=-1)/avg.norm(dim=-1)).tolist())
    (out/'validation.json').write_text(pack(diagnostic))
    log('raw estimated matrix vs 300-direct, cosines',diagnostic['cosine'])
    # Exact rank-one adjustment: fix A-B only. Validation contrasts not used for fitting.
    result=dict(J=matrix,delta=avg[:,0]-pred[:,0],dirs=dirs,avg=avg,layers=layers,n_prompts=300,rows=perm)
    save(result,final)
    return result

def transport(lens,h,idx=None):
    J=lens["J"]
    delta=lens["delta"]
    if idx is not None:J,delta=J[idx],delta[idx]
    u=lens["dirs"][0]
    return (J.float()@h.float().unsqueeze(-1)).squeeze(-1)+(delta*h.float()).sum(-1,keepdim=True)*u
