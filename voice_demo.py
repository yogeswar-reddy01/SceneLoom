from mix import *
from narrators import SPEAKERS
from catalog import gold_story
import shutil

def demo(lang):
    base=ROOT/'voice-samples'
    base.mkdir(exist_ok=True)
    os.chdir(base)
    for name in SPEAKERS[lang]:
        print('Sampling',name,flush=True)
        lines=gold_story(60)[:2]
        for b in lines:b.update(speaker=name,delivery='storyteller',pause=120)
        try:
            narrate(lines,lang,preview=True)
            shutil.copyfile('preview.mp3',name+'.mp3')
        except Exception as e:print(name,type(e).__name__,str(e)[:130],flush=True)
def compare():
    from zipfile import ZipFile
    os.chdir(ROOT/'voice-samples')
    clips=[]
    with ZipFile('SceneLoom-voices.zip','w') as z:
        for lang,names in SPEAKERS.items():
            for name in names:
                file=name+'.mp3'
                z.write(file)
                if lang!='te':continue
                b=gold_story(60)[0]
                b.update(speaker=name,delivery='storyteller')
                pcm=asyncio.run(read([b],'te'))[0][0]
                clips.extend((pcm,np.zeros(10800,dtype='<i2')))
        ff('-ar',24000,'-f','s16le','-i','-','-af','highpass=f=70,loudnorm=I=-16:TP=-2:LRA=8','-ar',48000,'-b:a','160k','Telugu-comparison.mp3',input=np.concatenate(clips).tobytes())
        z.write('Telugu-comparison.mp3')
        z.writestr('Listening order.txt',', '.join(SPEAKERS['te']))

if __name__=='__main__':
    if sys.argv[1]=='compare':compare()
    else:demo(sys.argv[1])
