"""Reduce cache and duplicate weight allocations on the shared-memory AMD host."""
from pathlib import Path
root=Path(__file__).resolve().parent
recovery=(root/'memory_recovery.py').read_text()
recovery=recovery.replace("exec(compile(source,str(root/'sweep.py'),'exec'))", """
source=source.replace("'--load-mode','mmap'", "'--load-mode','mmap','--no-repack','--cache-ram','0'")
source=source.replace("'recovery-checkpoint-'", "'lean-checkpoint-'")
source=source.replace('for m in models:', "for m in sorted(models,key=lambda m:(m['target'] not in ('gptoss120','gptoss','glm-flash','laguna','nemotron3'),m['target']=='qwen38flash')):")
exec(compile(source,str(root/'sweep.py'),'exec'))
""")
exec(compile(recovery,str(root/'memory_recovery.py'),'exec'))
