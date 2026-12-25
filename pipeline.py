from mix import *
import beats,time,hashlib
import eleven_voice as eleven
import cartesia_voice as cartesia
from library import *
from catalog import TEMPLATES,is_gold
from story import create
from narrators import SPEAKERS,tuning

def process(body):
    clock_start=time.perf_counter()
    profile={}
    def checkpoint(label):
        now=time.perf_counter()-clock_start
        profile[label]=round(now-sum(profile.values()),3)
        save('profile.json',profile)
    lang,sub=body['voice'],body['sub']
    speaker=body.get('speaker') or ('Sindhu' if lang=='te' else 'Guy')
    body.pop('preferredSpeaker',None)
    if lang=='te' and speaker=='Sindhu':
        body['preferredSpeaker']='Sindhu'
        if not cartesia.enabled():
            speaker='Shruti'
            print('Sindhu unavailable. Using Shruti for the entire narration.',flush=True)
    if lang=='en' and speaker in ('Shruti','Sindhu'):speaker='Guy'
    body['speaker']=speaker
    if speaker==eleven.LIVE:raise ValueError(eleven.LOCK)
    imports=body.pop('elevenImports',None)
    if imports is not None and Path('request.json').is_file():
        save('request.json',body)
    if speaker==eleven.IMPORT:
        if not body.get('lines'):raise ValueError('Draft or open a project first to match the narration to each shot.')
        cache=ROOT/'speech'/'eleven'
        cache.mkdir(parents=True,exist_ok=True)
        if imports is not None:eleven.bind(body['lines'],lang,imports,cache)
        for line in body['lines']:eleven.saved(line,lang,cache)
    elif imports is not None:raise ValueError('Choose saved ElevenLabs audio to import.')
    if lang not in voices or sub not in langs+['off'] or speaker not in SPEAKERS[lang]:raise ValueError('Invalid language')
    if body.get('template','explainer') not in TEMPLATES:raise ValueError('Unknown template')
    action=body['action']
    accent=body.get('accent','#ffae43').lower()
    if not re.fullmatch('#[0-9a-f]{6}',accent):raise ValueError('Invalid light color')
    lines=body.get('lines')
    director=None
    dynamic=body.get('dynamic') and action!='preview'
    if dynamic:
        import dynamic_scene
        if not (dynamic_scene.WORK/'sd15.gguf').is_file():
            raise ValueError('The local Dynamic image model is not installed.')
        if not lines:
            if body.get('mode','topic')!='topic' or body.get('engine','local')=='local':
                raise ValueError('Dynamic scenes need a Gemini topic.')
            body['fresh']=True
    if not lines and body.get('fresh') and body.get('engine','local')!='local' and body.get('mode','topic')=='topic' and action!='preview':
        import motion
        director=motion.client(body['engine'])
        lines=motion.write(body,director)
    base=body.get('base','showcase')
    if not lines:
        if body.get('engine','local')!='local' and action!='preview' and not os.getenv('ASTRA_JOB_GEMINI'):raise ValueError('Connect a free Gemini key in Create first.')
        if action=='preview':
            from catalog import gold_story
            lines=gold_story(60)[:2]
            lines[1]['seconds']=3.9
        else:
            lines=create(body)
    if not 1<=len(lines)<=32:raise ValueError('Invalid shot count')
    for b in lines:
        b.update(tuning(body))
        if b['object'] not in objects or b['mood'] not in styles:raise ValueError('Invalid shot')
        if not 1<=float(b['seconds'])<=12:raise ValueError('Set 1–12 seconds for each shot')
        if any(not b[l].strip() or len(b[l])>300 for l in langs):raise ValueError('Check each translation')
        b.update(seconds=round(float(b['seconds'])*25)/25,accent=accent,speaker=speaker,position=body.get('position','lower'),caption=body.get('caption','gold'),font=body.get('font','Auto'),scale=int(body.get('scale',0)))
    if action=='redo':
        idx=int(body['index'])
        lines[idx]['take']+=1
    if action=='preview':
        narrate(lines,lang,True)
        return
    settings={k:v for k,v in body.items() if k not in ('lines','pdf','script','index')}
    settings['renderer']=beats.VERSION
    save('settings.json',settings)
    save('plan.json',lines)
    save(lang+'-post.json',publish(lines,lang,body['topic'] or 'Explainer'))
    parent=folder(base)
    if body.get('lines') and (parent/'research.json').exists():shutil.copyfile(parent/'research.json','research.json')
    prev=read_json(parent/'plan.json',[])
    old=read_json(parent/'settings.json',{})
    for item in prev:
        for k,v in tuning(old).items():item.setdefault(k,v)
        for k,v in dict(accent='#ffae43',speaker='Shruti',position='lower',caption='gold',font='Auto',scale=0).items():
            item.setdefault(k,old.get(k,v))
    checkpoint('script')
    def direct_shots():
        if dynamic:
            import motion
            ids=[i for i,b in enumerate(lines) if (action!='redo' or i==idx) and
                 b.get('dynamic',{}).get('source')!=dynamic_scene.fingerprint(b)]
            if ids:
                if not director and not os.getenv('ASTRA_JOB_GEMINI'):
                    raise ValueError('Reconnect Gemini Free Tier to design changed shots.')
                dynamic_scene.plan(lines,director or motion.client(body['engine']),body['topic'],ids)
                save('plan.json',lines)
        elif director:
            import motion
            motion.direct(lines,director)
    if action=='export' and lines==prev and (parent/'master.mp4').exists():
        if old.get('renderer')==beats.VERSION and all(old.get(k)==settings.get(k) for k in ('voice','speaker','music','sub')) and tuning(old)==tuning(settings):
            needed=[f'{lang}-off.mp4',f'{lang}-multi.mp4',f'{lang}-{sub}.mp4',f'{lang}.m4a',f'{lang}-scenes.json']
            if all((parent/n).is_file() for n in needed):
                for src in parent.iterdir():
                    if re.fullmatch(r'(?:shot\d+\.mp4|cover\.jpg|master\.mp4|beats\.json|direction\.json|'+lang+r'(?:\.m4a|-(?:scenes\.json|voice\.mp3|(?:te|en|hi|multi|off)\.(?:srt|ass|mp4))))',src.name):
                        reuse(src,src.name)
                checkpoint('reuse')
                return
    if action in ('draft','save'):
        if director:
            narrate(lines,lang,music=body.get('music',True),auto_fit=True)
            direct_shots()
            beats.plan(lines,lang)
            save('plan.json',lines)
        for i,b in enumerate(lines):
            src=parent/f'shot{i}.mp4'
            if i<len(prev) and b==prev[i] and src.exists():reuse(src,src.name)
        cover(Path.cwd())
        return
    if action!='redo':
        same=read_json(parent/'settings.json',{})
        timed=read_json(parent/f'{lang}-scenes.json',[])
        music=body.get('music',True)
        old_speaker=same.get('speaker','Shruti')
        if lang=='en' and old_speaker in ('Shruti','Mohan'):old_speaker='Guy'
        same_recordings=speaker!=eleven.IMPORT or all(a.get('elevenRef')==b.get('elevenRef') for a,b in zip(timed,lines))
        if same_recordings and (parent/f'{lang}.m4a').exists() and same.get('music',True)==music and old_speaker==speaker and tuning(same)==tuning(body) and len(timed)==len(lines) and all(a['seconds']==b['seconds'] and a[lang]==b[lang] and a['mood']==b['mood'] and a['object']==b['object'] for a,b in zip(timed,lines)):
            print('Reusing narration',flush=True)
            reuse(parent/f'{lang}.m4a',lang+'.m4a')
            for a,b in zip(timed,lines):
                for key in ('start','end','rate','words'):b[key]=a[key]
            save(lang+'-scenes.json',lines)
            for l in langs:captions(lines,lang,l)
        else:
            auto_fit=not body.get('lines')
            narrate(lines,lang,music=music,auto_fit=auto_fit)
            if auto_fit:
                save('plan.json',[{k:v for k,v in b.items() if k not in ('words','rate','start','end')} for b in lines])

    checkpoint('speech')
    if director or dynamic:direct_shots()
    elif any(b['object']=='generated' for b in lines):
        if any(b['object']=='generated' and not b.get('design') for b in lines):
            raise ValueError('Choose Gemini and Fresh story in Create to design a new animated model.')
        if action!='redo':
            save('plan.json',lines)
    if action=='redo':
        timed=read_json(parent/f'{lang}-scenes.json',[])
        for b,old in zip(lines,timed):
            if b[lang]==old[lang] and b['seconds']==old['seconds']:
                for k in ('start','end','words'):b[k]=old[k]
    beats.plan(lines,lang)
    checkpoint('direction')
    indices=[]
    oldsettings=read_json(parent/'settings.json',{})
    def signature(b):
        fields={k:b.get(k) for k in ('prompt','take','object','accent','design','beat','scene')}
        if b.get('dynamic'):fields['dynamic']=b['dynamic']
        fields['frames']=round(b['seconds']*25)
        fields['clock']=[round(w['start']-b['start'],4) for w in b.get('words',[])]
        return hashlib.sha256(json.dumps(fields,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    cache=ROOT/'.shot-cache'
    cache.mkdir(exist_ok=True)
    def clip_path(i,b):
        key=f'{beats.VERSION}-{int(i==len(lines)-1)}-{signature(b)}.mp4'
        return cache/key
    for i,b in enumerate(lines):
        src=parent/f'shot{i}.mp4'
        match=(oldsettings.get('renderer')==beats.VERSION and i<len(prev) and signature(b)==signature(prev[i]) and (i==len(prev)-1)==(i==len(lines)-1))
        if match and src.exists():reuse(src,src.name)
        elif clip_path(i,b).exists():reuse(clip_path(i,b),src.name)
        elif action!='redo' or i==idx:indices.append(i)
    save('plan.json',lines)
    if indices:
        draw(lines,indices)
        for i in indices:
            try:os.link(f'shot{i}.mp4',clip_path(i,lines[i]))
            except OSError:pass
    checkpoint('draw')
    cover(Path.cwd())
    if action=='redo':return
    if not indices and (parent/'master.mp4').exists() and len(lines)==len(prev) and all((parent/f'shot{i}.mp4').exists() and Path(f'shot{i}.mp4').samefile(parent/f'shot{i}.mp4') for i in range(len(lines))):reuse(parent/'master.mp4','master.mp4')
    else:combine(lines)
    checkpoint('assembly')
    export(lang,sub)
    checkpoint('export')
