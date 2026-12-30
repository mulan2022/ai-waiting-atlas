"""Groupwise symmetric INT8 weights. One CUDA kernel per temporary bfloat16 matrix."""
import torch,triton
import triton.language as tl

@triton.jit
def _unpack(q,s,out,N:tl.constexpr,BLOCK:tl.constexpr):
    offsets=tl.program_id(0)*BLOCK+tl.arange(0,BLOCK)
    mask=offsets<N
    v=tl.load(q+offsets,mask=mask,other=0)
    g=tl.load(s+offsets//128,mask=mask,other=0.0)
    w=(v.to(tl.float16)*g).to(tl.float16)
    tl.store(out+offsets,w.to(tl.float32).to(tl.bfloat16),mask=mask)

def unpack(q,s):
    x=torch.empty_like(q,dtype=torch.bfloat16)
    _unpack[(triton.cdiv(q.numel(),4096),)](q,s,x,q.numel(),4096)
    return x

def check():
    q=torch.randint(-127,128,(129,512),device='cuda',dtype=torch.int8)
    s=(torch.rand(q.numel()//128,1,device='cuda')*.005).half()
    ref=(q.view(-1,128).half()*s).bfloat16().view_as(q)
    assert torch.equal(unpack(q,s),ref)
