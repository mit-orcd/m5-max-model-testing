"""Continue scored correctness suites with mapped weights and bounded GPU allocations.

The full-offload Coder-Next server became uninterruptible in the kernel. The alternate
port and smaller batches allow independent Vulkan contexts to continue serving.
"""
from pathlib import Path
root=Path(__file__).resolve().parent
source=(root/'sweep.py').read_text()
source=source.replace('port=18089','port=18095')
source=source.replace("b=newbin if m['ppl'] else oldbin","b=newbin")
source=source.replace("'-ngl',str(m['gpu_layers']),'-c',str(16384*slots)",
                      "'-ngl',str(min(6,m['gpu_layers'])),'-b','256','-ub','128','-c',str(16384*slots)")
source=source.replace("'--load-mode','none'", "'--load-mode','mmap'")
source=source.replace("'sampled-checkpoint-'","'recovery-checkpoint-'")
source=source.replace('except subprocess.TimeoutExpired:proc.kill();proc.wait()',
                      'except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)')
exec(compile(source,str(root/'sweep.py'),'exec'))
