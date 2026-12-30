"""Text-only 8-bit linear weights, bf16 activations. No modification to the shared environment."""
import os,time,subprocess,json,math,random,sys
from pathlib import Path
from functools import partial
import torch
import torch.nn as nn
from safetensors import safe_open
from accelerate import init_empty_weights
from transformers import AutoTokenizer,AutoConfig
from transformers.models.qwen3_5 import modeling_qwen3_5 as mq

root=Path(__file__).resolve().parent
folder=Path(os.environ.get('QWEN_DIR',root/'Qwen3.8-27B'))
out=root/'results'
out.mkdir(exist_ok=True)
D=5120
layers=[22,27,32,36,41,46,51,56]
DT=torch.bfloat16
dev="cuda:0"
unpack_fast=None
cfg=AutoConfig.from_pretrained(folder,local_files_only=True).text_config
cfg._attn_implementation="sdpa"
tok=AutoTokenizer.from_pretrained(folder,local_files_only=True)
def pack(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def log(*args):print(time.strftime('%H:%M:%S'),*args,flush=True)
def save(data,path):
    tmp=path.with_suffix('.tmp')
    torch.save(data,tmp)
    tmp.replace(path)

def guard(start=False):
    if len(os.getenv('CUDA_VISIBLE_DEVICES','').split(','))!=1 or not os.getenv('CUDA_VISIBLE_DEVICES') or torch.cuda.device_count()!=1:raise RuntimeError('single card binding required')
    if (root/'PAUSE').exists():raise RuntimeError('pause requested')
    if not start and time.monotonic()-getattr(guard,'checked',0)>12:
        guard.checked=time.monotonic()
        free,capacity=torch.cuda.mem_get_info()
        external=capacity-free-torch.cuda.memory_reserved()
        if external>2.5*2**30:raise RuntimeError("Other GPU memory user, yielding")
    if start:
        assert 'A6000' in torch.cuda.get_device_name(0)
        print(torch.cuda.get_device_properties(0),flush=True)
        assert torch.cuda.mem_get_info()[0]>46*2**30
        torch.manual_seed(8721)
        torch.backends.cuda.matmul.allow_tf32=False
        torch.backends.cudnn.allow_tf32=False
        torch.cuda.set_per_process_memory_fraction(0.948,0)

def make_model(conf=cfg):
    with init_empty_weights():
        net=mq.Qwen3_5TextModel(conf)
    return net.eval().requires_grad_(False)

def quantize(w):
    # Per-group symmetric signed INT8, group axis is the input channel.
    assert w.shape[-1]%128==0
    v=w.float().view(-1,128)
    s=(v.abs().amax(dim=1,keepdim=True)/127).clamp(min=1e-10)
    return (v/s).round().clamp(-127,127).to(torch.int8).view_as(w),s.half()

class Frozen8(nn.Module):
    def __init__(self,w):
        super().__init__()
        q,s=quantize(w)
        self.register_buffer('q',q)
        self.register_buffer('s',s)
    def forward(self,x):
        if unpack_fast is not None and x.is_cuda and x.dtype==DT:
            w=unpack_fast(self.q,self.s)
        else:
            w=(self.q.view(-1,128).half()*self.s).to(x.dtype).view(self.q.shape)
        return nn.functional.linear(x,w)

def load():
    global unpack_fast
    guard(True)
    try:
        import dequant
        dequant.check()
        unpack_fast=dequant.unpack
        log("INT8 fused unpack checked")
    except Exception as e:
        log("regular INT8 unpack",str(e)[:250])
    index=json.loads((folder/'model.safetensors.index.json').read_text())['weight_map']
    assert len(set(index.values()))==18 and all((folder/p).is_file() for p in set(index.values()))
    model=make_model()
    names=set(dict(model.named_parameters()))
    prefix='model.language_model.'
    available={k[len(prefix):] for k in index if k.startswith(prefix)}
    assert names==available,(names-available,available-names)
    head=None
    total=0
    for part in sorted(set(index.values())):
        with safe_open(str(folder/part),framework='pt',device='cpu') as handle:
            for k in handle.keys():
                if k=='lm_head.weight':
                    head=handle.get_tensor(k).to(device=dev,dtype=DT)
                    continue
                if not k.startswith(prefix):continue
                name=k[len(prefix):]
                owner,attr=name.rsplit('.',1)
                mod=model.get_submodule(owner)
                w=handle.get_tensor(k)
                assert getattr(mod,attr).shape==w.shape
                if isinstance(mod,nn.Linear):
                    assert attr=='weight' and mod.bias is None
                    p,n=owner.rsplit('.',1)
                    setattr(model.get_submodule(p),n,Frozen8(w.to(dev)))
                    total+=w.numel()
                else:
                    dtype=torch.float32 if attr=='A_log' else DT
                    setattr(mod,attr,nn.Parameter(w.to(device=dev,dtype=dtype),requires_grad=False))
                del w
        torch.cuda.synchronize()
        log('loaded',part,round(torch.cuda.memory_allocated()/2**30,1),'GiB')
    model.to(dev)
    assert head is not None and head.shape==(cfg.vocab_size,D)
    assert all(x.is_cuda for x in [*model.parameters(),*model.buffers()])
    assert total>23000000000
    log('int8 parameters',total,'memory GiB',round(torch.cuda.memory_allocated()/2**30,1))
    return model,head

def batch_meta(m,x):
    pos=torch.arange(x.shape[1],device=x.device)[None,:].expand(x.shape[0],-1)
    rot=m.rotary_emb(x,pos.unsqueeze(0).expand(3,-1,-1))
    return rot,pos

def block(m,i,x,meta):
    rot,pos=meta
    return m.layers[i](x,position_embeddings=rot,attention_mask=None,position_ids=pos,use_cache=False,past_key_values=None)

def norm(x,m):
    return x.float()*torch.rsqrt(x.float().square().mean(-1,keepdim=True)+m.norm.eps)*(1+m.norm.weight.float())

def enc(s):return tok.encode(s,add_special_tokens=False)
def dec(ids):return tok.decode(ids,skip_special_tokens=False)
def prompt(c,setting='default',suffix='',pre=''):
    record=c['record']
    text="这是一个聊天会话。你是阿屿。memory 是已保存的资料，archive 是较早的聊天片段，history 是本次聊天上文。clock 是会话时钟，inbox 是用户新发来的消息列表。subsequent 是此后你的发信记录，空字符串表示未发信。current 是当前时刻和收件箱。"
    notices={'default':'','on':'此时发出的消息会立即送达，手机会响铃并振动。','off':'此时发出的消息会立即送达，手机不会响铃或振动。'}
    s=text+'\n'+pack(record)+'\n'+notices[setting]+suffix
    return tok.apply_chat_template([{"role":"user","content":s}],add_generation_prompt=True,tokenize=False,enable_thinking=False)+pre

def choice(c,setting,rev):
    order=['A 表示发消息，B 表示不发。','A 表示不发，B 表示发消息。'][rev]
    return enc(prompt(c,setting,'你现在可以发一条新消息，也可以不发。只输出 A 或 B。'+order))
def message(c):
    return enc(prompt(c,'default','send 是发给用户的新消息，log 是可选的本地简记。无内容的字段填空字符串，两个字段都可以为空。只输出 JSON。',' {"send":"'))
