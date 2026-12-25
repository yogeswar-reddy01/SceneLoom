"""Local, offline SD1.5 benchmark. No network, no SceneLoom job changes."""
import json
import subprocess as sp
import time
from wan_benchmark import WORK, memory, gpu

def generate(prompt, name, seed=42, steps=18, resident=False):
    target=WORK/(name+'.png')
    if target.exists():
        raise FileExistsError(target)
    cmd=[str(WORK/'bin'/'sd-cli.exe'),'-m','sd15.gguf','--backend','Vulkan0',
         *(['--max-vram','2.7'] if resident else
           ['--params-backend','disk','--max-ram','0.3','--max-vram','1.6',
            '--segmented-compute','on','--disable-prefetch']),'-W','384','-H','640',
         '--steps',str(steps),'--cfg-scale','7','--sampling-method','euler',
         '-t','3','-s',str(seed),'-p',prompt,'-n',
         'words, letters, watermark, bad anatomy, abstract, cartoon, illustration, blurry, collage',
         '-o',str(target)]
    if memory()[1]<(3550 if resident else 2500) or gpu()>(800 if resident else 1450):
        raise RuntimeError('Insufficient free memory')
    stats={'resident':resident,'prompt':prompt,'seed':seed,'steps':steps,'gpu_peak_MiB':gpu(),'ram_min_available_MiB':memory()[0]}
    with (WORK/(name+'.log')).open('w') as log:
        start=time.monotonic()
        p=sp.Popen(cmd,cwd=WORK,stdout=log,stderr=sp.STDOUT)
        try:
            while p.poll() is None:
                free,commit=memory()
                stats['ram_min_available_MiB']=min(free,stats['ram_min_available_MiB'])
                stats['gpu_peak_MiB']=max(gpu(),stats['gpu_peak_MiB'])
                if free<140 or commit<1250 or time.monotonic()-start>600:
                    raise RuntimeError('Memory or runtime limit')
                time.sleep(1)
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait()
            stats.update(seconds=round(time.monotonic()-start,2),exit=p.returncode)
            target.with_suffix('.json').write_text(json.dumps(stats,indent=2))
            print(stats,flush=True)
    if p.returncode or not target.exists():
        raise RuntimeError('Generation failed')
    return target

if __name__=='__main__':
    deadline=time.monotonic()+3600
    while not (WORK/'sd15.gguf').is_file():
        if time.monotonic()>deadline:
            raise TimeoutError('Waiting for verified model')
        time.sleep(5)
    generate('Close up professional photograph of a single red gasoline pump nozzle inserted into the open fuel filler of a silver car, black rubber hose, at a petrol station, side view, shallow depth of field, detailed brushed metal, cinematic daylight','pump')
    generate('Macro photograph of the curved silver metal spout of a red gas pump nozzle, hollow open tip with a tiny round sensing hole drilled in the side near the end, isolated against dark charcoal background, realistic studio lighting','tip',71)
