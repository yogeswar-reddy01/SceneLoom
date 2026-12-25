"""Offline Wan smoke test and 5s nozzle benchmark. Only use verified local files."""
import ctypes
import json
import subprocess as sp
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / '.wan'
MODELS = ['Wan2.1-T2V-1.3B-Q4_K_M.gguf','umt5-xxl-encoder-Q3_K_S.gguf','wan_2.1_vae.safetensors']
PROMPT = ('Photoreal macro engineering cutaway of a red gasoline pump nozzle in a car filler neck. '
          'A hand squeezes the black trigger. Liquid flows through the silver spout. '
          'As the liquid reaches the tiny sensing hole near the tip, the trigger snaps back '
          'and the stream stops abruptly. Side view, subtle camera push in, real gas station lighting.')

def memory():
    # MEMORYSTATUSEX starts with two DWORDs followed by seven ULONGLONGs.
    buf = (ctypes.c_uint64 * 8)()
    buf[0] = 64
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(buf)):
        raise OSError('Cannot read system memory')
    return buf[2] >> 20, buf[4] >> 20

def gpu():
    return int(sp.check_output(['nvidia-smi','-i','0','--query-gpu=memory.used',
                                '--format=csv,noheader,nounits'],text=True).strip())

def run(label, frames, steps, width, height, fps):
    outfile = WORK / (label+'.avi')
    command = [str(WORK/'bin'/'sd-cli.exe'),'-M','vid_gen','--diffusion-model',MODELS[0],
               '--t5xxl',MODELS[1],'--vae',MODELS[2],'--backend','Vulkan0',
               '--params-backend','disk','--max-ram','0.3','--max-vram','1.4',
               '--segmented-compute','on','--disable-prefetch',
               '--diffusion-fa','--sampling-method','euler','--steps',str(steps),
               '--cfg-scale','5','--flow-shift','3','-W',str(width),'-H',str(height),
               '--video-frames',str(frames),'--fps',str(fps),'-s','42','-t','3',
               '-p',PROMPT,'-n','text, watermark, cartoon, deformed hands, blurry','-o',str(outfile)]
    start_gpu = gpu()
    if start_gpu > 1450 or memory()[1] < 2400:
        raise RuntimeError('Insufficient free GPU or system commit memory')
    start = time.monotonic()
    stats = dict(frames=frames,steps=steps,width=width,height=height,fps=fps,
                 initial_gpu_MiB=start_gpu,peak_gpu_MiB=start_gpu,min_available_RAM_MiB=memory()[0])
    with (WORK/(label+'.log')).open('w') as log:
        proc = sp.Popen(command,cwd=WORK,stdout=log,stderr=sp.STDOUT)
        try:
            while proc.poll() is None:
                ram,commit = memory()
                stats['peak_gpu_MiB']=max(stats['peak_gpu_MiB'],gpu())
                stats['min_available_RAM_MiB']=min(stats['min_available_RAM_MiB'],ram)
                if commit<1250 or ram<120 or time.monotonic()-start>1800:
                    raise RuntimeError('Stopped at memory or time limit')
                time.sleep(2)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
            stats.update(seconds=round(time.monotonic()-start,2),exit=proc.returncode)
            (WORK/(label+'.json')).write_text(json.dumps(stats,indent=2))
            print(stats,flush=True)
    if proc.returncode or not outfile.exists():
        raise RuntimeError('See '+label+'.log')
    return outfile

if __name__=='__main__':
    deadline=time.monotonic()+7200
    while not all((WORK/f).is_file() for f in MODELS):
        if time.monotonic()>deadline:
            raise RuntimeError('Waiting for verified downloads timed out')
        time.sleep(10)
    run('smoke',5,2,144,256,8)
    video=run('nozzle',41,16,224,400,8)
    project=ROOT/'projects'/'0170e50cce4c'
    sp.run(['ffmpeg','-v','error','-y','-i',str(video),'-i','te.wav',
            '-vf','fps=25,scale=540:960,ass=te-te.ass','-t','5','-c:v','libx264',
            '-pix_fmt','yuv420p','-c:a','aac',str(WORK/'nozzle-preview.mp4')],
           cwd=project,check=True)
