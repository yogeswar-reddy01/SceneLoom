"""Speaker selection, speech shaping and local Telugu inference."""
from voice import *
import eleven_voice as eleven
ROOT=Path(__file__).resolve().parent
SEEDS={'Bhavana · alternate':('Bhavana',701),'Karthik · alternate':('Karthik',702)}
LOCAL=(*SEEDS,'Bhavana','Lakshmi','Sravani','Srinivas','Karthik','Pranay')
EN={'Neerja':'en-IN-NeerjaNeural','Neerja Expressive':'en-IN-NeerjaExpressiveNeural','Prabhat':'en-IN-PrabhatNeural','Guy':'en-US-GuyNeural','Ava':'en-US-AvaNeural','Emma':'en-US-EmmaNeural','Brian':'en-US-BrianNeural','Oliver':'en-GB-OliverNeural','Hollie':'en-GB-HollieNeural'}
SPEAKERS={'te':('Sindhu','Shruti','Mohan',*LOCAL,eleven.IMPORT),'en':(*EN,'Lessac',eleven.IMPORT)}
DEFAULTS=dict(delivery='natural',pace=0,pitch=0,pause=0)
PROFILES={'natural':(1,0,0),'storyteller':(1.2,-3,-2),'energetic':(1.35,6,4),'documentary':(.65,-4,-6)}
def tuning(body):
    opts={k:body.get(k,v) for k,v in DEFAULTS.items()}
    if opts['delivery'] not in PROFILES:raise ValueError('Unknown delivery profile')
    for key,lo,hi in [('pace',-15,20),('pitch',-15,15),('pause',0,450)]:
        opts[key]=max(lo,min(hi,int(opts[key])))
    return opts

def local_speech(text,name,cache):
    dst=cache/(hashlib.sha256(('hima1'+name+text).encode()).hexdigest()+'.pcm')
    if not dst.exists():
        if not hasattr(local_speech,'tts'):
            base=ROOT/'.hima'
            if not (base/'onnx/voices/step_int8.onnx').exists():
                raise ValueError('Install Telugu voices with python install_telugu.py')
            sys.path[:0]=[str(base/'lib'),str(base),str(ROOT/'.offline')]
            from hima_onnx import OnnxTTS
            local_speech.tts=OnnxTTS(str(base),precision='int8',threads=3)
        preset,seed=SEEDS.get(name,(name,20))
        raw=local_speech.tts.say(text,voice=preset,seed=seed)
        if len(raw)<2400 or not np.isfinite(raw).all() or np.max(np.abs(raw))<.01:
            raise ValueError('No usable speech. Try another voice.')
        pcm=np.clip(raw*30000,-32767,32767).astype('<i2')
        active=np.flatnonzero(np.abs(pcm.astype(np.int32))>180)
        pcm=pcm[max(0,active[0]-1200):active[-1]+3600]
        dst.write_bytes(pcm.tobytes())
    pcm=np.fromfile(dst,dtype='<i2')
    # Snap proportional word boundaries to nearby quiet intervals when available.
    words=text.split()
    weights=[max(2,len(w.strip('?!.,…'))) for w in words]
    edges=np.cumsum([0]+weights)/sum(weights)*len(pcm)
    energy=np.abs(pcm[:len(pcm)//240*240].reshape(-1,240).astype(float)).mean(axis=1)
    for i in range(1,len(words)):
        center=int(edges[i]/240)
        radius=min(12,int(min(edges[i]-edges[i-1],edges[i+1]-edges[i])/600))
        lo,hi=max(1,center-radius),min(len(energy),center+radius)
        if hi>lo:edges[i]=240*(lo+np.argmin(energy[lo:hi]+np.abs(np.arange(lo,hi)-center)*25))
    return pcm,[dict(text=w,offset=int(edges[i]*1e7/24000),duration=int((edges[i+1]-edges[i])*1e7/24000)) for i,w in enumerate(words)]

async def generate(b,lang,cache,mood):
    opt=tuning(b)
    mult,tempo,tone=PROFILES[opt['delivery']]
    rate=round(mult*mood[0]+tempo)
    pitch=round(mult*mood[1]+tone+opt['pitch'])
    name=b.get('speaker') or ('Shruti' if lang=='te' else 'Guy')
    if name not in SPEAKERS[lang]:raise ValueError('Select a voice for this language.')
    if name=='Sindhu':
        import cartesia_voice
        return cartesia_voice.narrate_all([b],cache)[0]
    if name==eleven.IMPORT:return eleven.saved(b,lang,cache/'eleven')
    if name=='Lessac':
        from offline import english
        return english(b[lang],b['mood'])
    if name not in LOCAL:return await speak(b[lang],EN.get(name,name),cache,rate,pitch)
    pcm,marks=local_speech(b[lang],name,cache)
    ratio=2**(pitch/180)
    effect=f'asetrate={round(24000*ratio)},aresample=24000,atempo={(1+rate/100)/ratio:.5f}'
    raw=ff('-f','s16le','-ar',24000,'-i','-','-af',effect,'-f','s16le','-',input=pcm.tobytes(),stdout=subprocess.PIPE).stdout
    data=np.frombuffer(raw,dtype='<i2')
    for m in marks:
        for key in ('offset','duration'):m[key]=round(m[key]*len(data)/len(pcm))
    return data,marks
