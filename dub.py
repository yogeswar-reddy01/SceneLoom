from voice import *
from narrators import generate
ROOT=Path(__file__).resolve().parent
voices={'te':'Shruti','en':'en-US-GuyNeural'}
styles={'question':(2,9),'impact':(7,6),'story':(0,-1),'reveal':(-4,-4)}
def gold():
    return [dict(zip(['object','mood','te','en','hi'],s.split('|'))) for s in (ROOT/'gold2.txt').read_text('utf8').splitlines()]

async def read(lines,lang):
    cache=ROOT/'speech'
    cache.mkdir(exist_ok=True)
    if lang=='te' and lines[0].get('speaker')=='Sindhu':
        import cartesia_voice
        return cartesia_voice.narrate_all(lines,cache)
    out=[]
    for i,b in enumerate(lines):
        r,p=styles[b['mood']]
        try:
            data,marks=await generate(b,lang,cache,(r,p))
        except Exception:
            if lang!='en' or b.get('speaker','Guy')!='Guy' or not (ROOT/'lessac.onnx').exists():raise
            from offline import english
            print('Using offline English for the whole narration',flush=True)
            return [english(x['en'],x['mood']) for x in lines]
        out.append((data,marks))
        print(lang,i+1,round(len(data)/24000,2),flush=True)
    return out

if __name__=='__main__':
    for lang in voices:
        audio=asyncio.run(read(gold(),lang))
        print(sum(len(x[0]) for x in audio)/24000)
