"""ElevenLabs timestamp API adapter. The production app only consumes saved responses."""
import base64,hashlib,json,math,re,subprocess
from pathlib import Path
import numpy as np

IMPORT='ElevenLabs · saved audio'
LIVE='ElevenLabs · live'
LOCK='ElevenLabs live synthesis is locked. Free-only billing cannot be verified. Choose saved audio or an existing narrator.'

def api_request(text,language,voice_id):
    if language not in ('te','en') or not re.fullmatch('[A-Za-z0-9]{16,40}',voice_id):
        raise ValueError('Invalid voice or language.')
    if not 0<len(text)<=5000:raise ValueError('Invalid Eleven v3 text length.')
    return ('https://api.elevenlabs.io/v1/text-to-speech/'+voice_id+'/with-timestamps?output_format=mp3_44100_128',
            dict(model_id='eleven_v3',language_code=language,text=text))

def live(text,language,voice_id,*,transport=None):
    # No production billing guarantee or credential path. Never accept a browser billing flag.
    if transport is None:raise ValueError(LOCK)
    url,payload=api_request(text,language,voice_id)
    account=transport.subscription()
    if not isinstance(account,dict) or account.get('tier')!='free' or account.get('status')!='active':
        raise ValueError(LOCK)
    used,limit=account.get('character_count'),account.get('character_limit')
    if type(used)!=int or type(limit)!=int or not 0<=used<=limit-len(text) or limit>10000:
        raise ValueError(LOCK)
    if any(account.get(k) is not False for k in ('can_extend_character_limit','allowed_to_extend_character_limit')):
        raise ValueError(LOCK)
    # Reserved for a trusted transport enforcing an atomic zero-cost ceiling, not a quota estimate.
    return decode(transport.post_free_only(url,payload),text)

def decode(response,text):
    try:
        a=response['alignment']
        chars=a['characters']
        starts=a['character_start_times_seconds']
        ends=a['character_end_times_seconds']
        if not isinstance(chars,list) or ''.join(chars)!=text or not len(starts)==len(ends)==len(chars)==len(text):
            raise ValueError()
        if any(len(ch)!=1 for ch in chars):raise ValueError()
        if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=30 for v in starts+ends):raise ValueError()
        if starts!=sorted(starts) or ends!=sorted(ends) or any(s>e for s,e in zip(starts,ends)):raise ValueError()
        marks=[]
        for m in re.finditer(r'\S+',text):
            start=starts[m.start()]
            end=ends[m.end()-1]
            if end<=start:raise ValueError()
            marks.append(dict(text=m.group(),offset=round(start*1e7),duration=round((end-start)*1e7)))
        if not marks:raise ValueError()
        binary=base64.b64decode(response['audio_base64'],validate=True)
        if not 0<len(binary)<=1500000:raise ValueError()
        pcm=subprocess.run(['ffmpeg','-v','error','-protocol_whitelist','pipe','-f','mp3','-i','pipe:0','-t','30','-ar','24000','-ac','1','-f','s16le','pipe:1'],
            input=binary,capture_output=True,check=True,timeout=15).stdout
        if len(pcm)/48000<ends[-1]-.04 or len(pcm)/48000>ends[-1]+1:raise ValueError()
        return np.frombuffer(pcm,dtype='<i2'),marks
    except (TypeError,KeyError,ValueError,AttributeError,subprocess.SubprocessError,IndexError):
        raise ValueError('Expected one ElevenLabs MP3 timestamp response matching each spoken line exactly.') from None

def bind(lines,lang,records,cache):
    if not isinstance(records,list) or len(records)!=len(lines):raise ValueError('Supply one timestamp response per shot, in timeline order.')
    for b,response in zip(lines,records):
        pcm,marks=decode(response,b[lang])
        meta=json.dumps([lang,b[lang],marks],ensure_ascii=False).encode()
        uid=hashlib.sha256(meta+pcm.tobytes()).hexdigest()
        (cache/(uid+'.pcm')).write_bytes(pcm.tobytes())
        (cache/(uid+'.json')).write_bytes(meta)
        b['elevenRef']=uid

def saved(b,lang,cache):
    uid=b.get('elevenRef','')
    if not isinstance(uid,str) or not re.fullmatch('[a-f0-9]{64}',uid):raise ValueError('Attach saved ElevenLabs timing files first.')
    try:
        meta=(cache/(uid+'.json')).read_bytes()
        audio=(cache/(uid+'.pcm')).read_bytes()
        if hashlib.sha256(meta+audio).hexdigest()!=uid:raise ValueError()
        code,text,marks=json.loads(meta)
        if code!=lang or text!=b[lang]:raise ValueError()
        return np.frombuffer(audio,dtype='<i2'),marks
    except (ValueError,OSError):raise ValueError('Saved audio is missing or the script changed. Reattach matching files.') from None
