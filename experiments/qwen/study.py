"""Forward pass and vocabulary projection for replay."""
from fit import *

def logits(h,head):
    # Keep intermediate products out of fp32 weight storage.
    return torch.cat([h.float()@w.float().T for w in head.split(16384)],-1)

def forward(m,batch,cache=None,replace=None,save_cache=False,**kw):
    lengths=torch.tensor([len(ids)-1 for ids in batch],device=dev)
    bs=len(batch)
    longest=max(map(len,batch))
    ids=torch.tensor([seq+[248044]*(longest-len(seq)) for seq in batch],device=dev)
    idx=torch.arange(bs,device=dev)
    acts={}
    def hook(l):
        def post(mod,args,x):
            if replace is not None and l in replace:
                x[idx,lengths]=replace[l].to(x)
            acts[l]=x[idx,lengths].clone()
        return post
    handles=[m.layers[l].register_forward_hook(hook(l)) for l in layers]
    try:
        a=m(input_ids=ids,use_cache=save_cache or cache is not None,past_key_values=cache,**kw)
    finally:
        for h in handles:h.remove()
    return torch.stack([acts[l] for l in layers]),a.last_hidden_state[idx,lengths],a.past_key_values
