"""Optional offline English fallback. Boundaries are estimates."""
from voice import *
import re

def english(line,mood):
    root=Path(__file__).resolve().parent
    sys.path.insert(0,str(root/'.offline'))
    try:
        from piper import PiperVoice,SynthesisConfig
    finally:
        sys.path.pop(0)
    if not hasattr(english,'engine'):
        english.engine=PiperVoice.load(str(root/'lessac.onnx'))
    engine=english.engine
    setting=SynthesisConfig(length_scale={'question':.94,'impact':.91,'story':1.,'reveal':1.07}[mood])
    buf=b''.join(c.audio_int16_bytes for c in engine.synthesize(line,syn_config=setting))
    data=ff('-ar',engine.config.sample_rate,'-f','s16le','-i','-','-ar',24000,'-f','s16le','-',input=buf,stdout=subprocess.PIPE).stdout
    pcm=np.frombuffer(data,dtype='<i2')
    words=line.split()
    weights=[max(2,len(w)) for w in words]
    edges=np.cumsum([0]+weights)/sum(weights)*len(pcm)/24000*1e7
    marks=[dict(text=w,offset=int(edges[i]),duration=int(edges[i+1]-edges[i])) for i,w in enumerate(words)]
    return pcm,marks
