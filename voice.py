import asyncio, hashlib, json, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'.deps'))
sys.path.insert(0,str(Path(__file__).resolve().parent/'.cpu'))
import truststore
truststore.inject_into_ssl()
import edge_tts
import numpy as np

def ff(*args, **kw):
    return subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True,**kw)

async def speak(line,voice,cache,rate=0,pitch=0):
    ident=hashlib.sha256((f'{rate}/{pitch}/'+voice+line).encode()).hexdigest()[:24]
    audio,marks=cache/(ident+'.mp3'),cache/(ident+'.json')
    for attempt in range(4):
        try:
            if not (audio.exists() and marks.exists()):
                name=voice if '-' in voice else 'te-IN-'+voice+'Neural'
                await edge_tts.Communicate(line,name,rate=f'{rate:+d}%',pitch=f'{pitch:+d}Hz',boundary='WordBoundary').save(str(audio),str(marks))
            words=[json.loads(row) for row in marks.read_text('utf8').splitlines()]
            if not words: raise ValueError('Missing speech timings')
            raw=cache/(ident+'.s16')
            if raw.exists() and raw.stat().st_mtime_ns>=audio.stat().st_mtime_ns:
                pcm=np.fromfile(raw,dtype='<i2')
            else:
                pcm=np.frombuffer(ff('-i',audio,'-ar',24000,'-ac',1,'-f','s16le','-',stdout=subprocess.PIPE).stdout,dtype='<i2')
                raw.write_bytes(pcm.tobytes())
            duration=(words[-1]['offset']+words[-1]['duration'])/1e7
            return pcm[:int((duration+.19)*24000)],words
        except Exception:
            marks.unlink(missing_ok=True)
            if attempt==3: raise
            await asyncio.sleep(2**attempt)

async def record(plan,voice):
    cache=Path(__file__).resolve().parent/'speech'
    cache.mkdir(exist_ok=True)
    track=[]
    for i,scene in enumerate(plan['scenes']):
        print('Voice',i+1,flush=True)
        for obj,line in scene:
            data,words=await speak(line,voice,cache)
            track.append((i,obj,line,data,words))
    return track

if __name__=='__main__':
    t=asyncio.run(record(json.loads(Path('gold.json').read_text('utf8')),'Shruti'))
    print([round(len(x[3])/24000,2) for x in t],sum(len(x[3]) for x in t)/24000)
