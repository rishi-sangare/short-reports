"""Do the saved token ids decode to the saved answer text? Tokenizer only, no model."""
import os;os.environ['HF_HUB_OFFLINE']='1'
import glob
from tokenizers import Tokenizer
from step2_recompute import *
def tk(n): return Tokenizer.from_file(glob.glob(os.path.expanduser(f'~/.cache/huggingface/hub/models--mlx-community--{n}/snapshots/*/tokenizer.json'))[0])
for name,rows in(('Qwen2.5-Coder-1.5B-Instruct-bf16',[r for v in S.values() for r in v]),('Qwen2.5-7B-Instruct-4bit',[r for v in B.values() for r in v.values()])):
    t=tk(name);bad=[r['rid'] for r in rows if t.decode(r['tokens'],skip_special_tokens=False).strip().strip('`')!=r['pred']]
    print(name,len(rows),'mismatch',len(bad),bad[:5])
