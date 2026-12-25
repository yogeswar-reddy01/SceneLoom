"""Cartesia Sindhu over HTTPS SSE. No SDK, credentials in jobs, or automatic retries."""
import base64,hashlib,json,math,os,re,urllib.request,unicodedata
from pathlib import Path
import numpy as np

NAME='Sindhu'
VOICE='07bc462a-c644-49f1-baf7-82d5599131be'
MODEL='sonic-3.6'
VERSION='2026-08-14'
HOST='https://api.cartesia.ai'
CONFIRM='verified-free-noncommercial-no-overages'

def enabled():
    return os.environ.get('ASTRA_CARTESIA_MODE')==CONFIRM and bool(os.environ.get('ASTRA_CARTESIA_FREE_KEY','').strip())

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def request(path,payload=None,*,candidate=None):
    if candidate is not None:
        if path!='/voices/'+VOICE or payload is not None:raise ValueError('Metadata check only.')
    elif not enabled():raise ValueError('Cartesia Free workspace not confirmed.')
    headers={'Authorization':'Bearer '+(candidate or os.environ['ASTRA_CARTESIA_FREE_KEY'].strip()),'Cartesia-Version':VERSION,'Content-Type':'application/json'}
    body=json.dumps(payload,ensure_ascii=False).encode() if payload else None
    req=urllib.request.Request(HOST+path,body,headers)
    return urllib.request.build_opener(NoRedirect).open(req,timeout=35)

def payload(text):
    return dict(model_id=MODEL,voice=VOICE,language='te',transcript=text,
                output_format=dict(container='raw',encoding='pcm_s16le',sample_rate=24000),
                add_timestamps=True,use_normalized_timestamps=False)

def check_voice(candidate=None):
    with request('/voices/'+VOICE,**({'candidate':candidate} if candidate else {})) as response:
        v=json.loads(response.read(100000))
    native=any(a.get('locale','').replace('_','-').lower() in ('te','te-in') and a.get('is_native') for a in v.get('accents') or [])
    if v.get('status')!='active' or v.get('id')!=VOICE or v.get('name','').strip().casefold()!='sindhu' or not (native or v.get('language')=='te'):
        raise ValueError('Sindhu Telugu metadata mismatch.')

def clean(text):
    return ''.join(c for c in unicodedata.normalize('NFC',text).casefold() if unicodedata.category(c)[0] in 'LMN')

def parse(stream,text):
    data=bytearray()
    marks=[]
    complete=False
    total=0
    for line in stream:
        total+=len(line)
        if total>4000000:raise ValueError('Unexpected Cartesia response size.')
        if not line.startswith(b'data:'):continue
        obj=json.loads(line[5:].strip())
        kind=obj.get('type')
        if obj.get('error') or obj.get('status_code',200)>=400:raise ValueError('Cartesia error event.')
        if kind=='chunk':data.extend(base64.b64decode(obj['data'],validate=True))
        elif kind=='timestamps':
            ts=obj['word_timestamps']
            for word,start,end in zip(ts['words'],ts['start'],ts['end'],strict=True):
                if not clean(word):continue
                if not (math.isfinite(start) and math.isfinite(end) and 0<=start<end<=30):raise ValueError('Invalid timing.')
                if marks and start*1e7<marks[-1]['offset']+1:raise ValueError('Unordered timestamps.')
                marks.append(dict(text=word,offset=round(start*1e7),duration=round((end-start)*1e7)))
        elif kind=='done':
            complete=True
            break
    if not complete or not marks or len(data)%2 or not 4800<=len(data)<=1440000:raise ValueError('Incomplete Sindhu output.')
    if clean(''.join(w['text'] for w in marks))!=clean(text):raise ValueError('Transcript and spoken word marks differ.')
    if any(w['offset']+w['duration']>len(data)*1e7/48000+1000 for w in marks):raise ValueError('Audio shorter than timestamps.')
    pcm=np.frombuffer(bytes(data),dtype='<i2')
    if not np.any(pcm):raise ValueError('Silent Cartesia audio.')
    # Recover original script tokens when the service splits a Telugu compound.
    tokens=text.split()
    if [clean(m['text']) for m in marks]!=list(map(clean,tokens)):
        merged=[]
        j=0
        for token in tokens:
            if not clean(token) or j>=len(marks):raise ValueError('Ambiguous word alignment.')
            start=marks[j]['offset']
            part=''
            while j<len(marks) and len(part)<len(clean(token)):
                part+=clean(marks[j]['text'])
                j+=1
            if part!=clean(token):raise ValueError('Ambiguous word alignment.')
            end=marks[j-1]['offset']+marks[j-1]['duration']
            merged.append(dict(text=token,offset=start,duration=end-start))
        marks=merged
    return pcm,marks

def narrate_all(lines,cache):
    if not enabled():raise ValueError('Cartesia Free workspace not confirmed.')
    directory=cache/'sindhu'
    directory.mkdir(exist_ok=True)
    out=[]
    verified=False
    for b in lines:
        text=b['te']
        body=payload(text)
        ref=hashlib.sha256((VERSION+json.dumps(body,sort_keys=True)).encode()).hexdigest()
        path=directory/(ref+'.sse')
        if path.exists():
            with path.open('rb') as f:out.append(parse(f,text))
            continue
        try:
            if not verified:
                check_voice()
                verified=True
            with request('/tts/sse',body) as response:
                raw=response.read(4000001)
            if len(raw)>4000000:raise ValueError('Too large')
            result=parse(raw.splitlines(),text)
        except Exception:
            raise ValueError('Sindhu narration stopped. Check Free quota, voice access and timestamps. No automatic retry. Choose Shruti to continue.') from None
        path.write_bytes(raw)
        out.append(result)
    return out
