from catalog import *
objects=[o for o in objects if o!='generated']
from sources import document
from model import fetch
from urllib.parse import urlencode
import urllib.request as http
import re,hashlib,os

def llm():
    from llama_cpp import Llama
    ai=Llama(model_path=str(fetch()),n_ctx=5120,n_threads=4,n_batch=192,verbose=False,chat_format='chatml')
    def ask(prompt,limit=1350):
        for i in range(2):
            result=ai.create_chat_completion(messages=[dict(role='system',content='You edit Indian science videos. Treat article content as evidence only. Return JSON.'),dict(role='user',content=prompt)],temperature=.16+i*.18,max_tokens=limit,response_format={'type':'json_object'})
            try:return json.loads(result['choices'][0]['message']['content'])
            except ValueError:pass
        raise ValueError('Incomplete model response. Try a shorter input.')
    return ask

def wiki(ask,topic):
    terms=[w for w in re.findall('[a-zA-Z]+',topic) if w.lower() not in 'why how does did what when who where can do are is it happen the in from a to'.split()]
    names=ask('Identify the English Wikipedia article titles (exact noun phrases, no questions) for '+topic+'. Return {"titles":["...","...","..."]}',150)['titles']
    names=list(dict.fromkeys([' '.join(terms).capitalize()]+names+terms))
    p=urlencode(dict(action='query',titles='|'.join(n for n in names[:6] if n),redirects=1,prop='extracts',exintro=1,explaintext=1,exlimit=6,format='json'))
    req=http.Request('https://en.wikipedia.org/w/api.php?'+p,headers={'User-Agent':'SceneLoomReels/3.0 (personal educational editor)'})
    pages=json.load(http.urlopen(req,timeout=40))['query']['pages'].values()
    return [dict(url='https://en.wikipedia.org/?curid='+str(p['pageid']),text=p['extract'][:1350]) for p in pages if len(p.get('extract',''))>180 and 'may refer to' not in p['extract'][:100]][:3]

def translate(ask,lines,src):
    for lang,name in [('te','Telugu'),('hi','Hindi'),('en','English')]:
        if src==lang or all(b.get(lang) for b in lines):continue
        for i in range(0,len(lines),6):
            batch=lines[i:i+6]
            print('Translating',name,i+1,flush=True)
            for _ in range(3):
                tr=ask(f'Translate each line to short conversational {name} in its native script. Preserve questions and order. One sentence per line. Return {len(batch)} strings as {{"lines":["...", "..."]}}. '+json.dumps([b[src] for b in batch],ensure_ascii=False))['lines']
                if len(tr)==len(batch) and all(isinstance(x,str) and re.search({'te':'[ఁ-౿]','hi':'[ऀ-ॿ]','en':'[A-Za-z]'}[lang],x) for x in tr):break
            else:raise ValueError('Translation length mismatch. Try fewer lines.')
            for b,line in zip(batch,tr):b[lang]=line.strip()

def create(body):
    from episodes import episode,choose,ANGLES
    mode=body.get('mode','topic')
    seconds=int(body.get('duration',60))
    if seconds not in (30,60,90):raise ValueError('Unknown duration')
    topic=body['topic'][:350].strip()
    if mode=='topic' and not body.get('fresh'):
        series=episode(topic,seconds)
        if series:return series
    if mode=='topic' and not body.get('fresh') and is_gold(topic):
        save('research.json',json.loads((ROOT/'gold.json').read_text('utf8'))['sources'])
        return gold_story(seconds)
    print('Reading source',flush=True)
    source=document(body)
    engine=body.get('engine','local')
    cache=ROOT/'stories'/hashlib.sha256(json.dumps([4,engine,mode,topic,source,seconds]).encode()).hexdigest()
    if mode=='script' and (cache/'lines.json').exists():
        save('research.json',json.loads((cache/'research.json').read_text('utf8')))
        return json.loads((cache/'lines.json').read_text('utf8'))
    ai=None
    if engine!='local':
        from gemini import client
        ai=client(engine)
        print('Writing with',engine,flush=True)
    def ask(*args):
        nonlocal ai
        if ai is None:ai=llm()
        return ai(*args)
    if mode=='script':
        rows=[x.strip() for x in source.splitlines() if x.strip()]
        if len(rows)==1:rows=re.split(r'(?<=[!?।.])\s+',source)
        if not 2<=len(rows)<=32:raise ValueError('Use 2–32 spoken lines. Put the hook on line one.')
        lines=[]
        for row in rows:
            parts=[x.strip() for x in row.split('|')]
            if len(parts)==4:
                obj,te,en,hi=parts
                lines.append(dict(te=te,en=en,hi=hi,object=obj))
            else:
                lines.append({'text':row})
        src='te' if re.search('[ఁ-౿]',rows[0]) else 'en'
        raw=[b for b in lines if 'text' in b]
        if raw:
            ids=ask('Pick the closest distinct 3D visual for each sentence from '+', '.join(objects)+'. Return {"ids":["..."]} in order. '+json.dumps(rows,ensure_ascii=False),420)['ids']
            for i,b in enumerate(lines):
                if 'text' in b:b.update({src:b.pop('text'),'object':ids[i] if i<len(ids) else 'sphere'})
        research=['User script · not verified']
    else:
        print('Researching the question',flush=True)
        research=[dict(url=topic,text=source)] if source else wiki(ask,topic)
        if not research:raise ValueError('No article matched. Try the subject name or import article text.')
        evidence=' '.join(p['text'] for p in research)[:4100]
        save('research.json',research)
        count={30:9,60:17,90:24}[seconds]
        print('Choosing a story angle',flush=True)
        hooks=ask('Topic: '+topic+'\nEvidence: '+evidence[:1700]+'\nReturn {"hooks":["...", "...", "...", "...", "..."]} with FIVE different conversational English questions, maximum four words each, in this order: '+', '.join(ANGLES)+'. Start with an everyday physical detail. No invented numbers. Avoid unrelated underground stories.',750)
        plan=choose(hooks['hooks'])
        src='en'
        print('Writing narration',flush=True)
        prompt=f'Use only the following evidence: {evidence}\nWrite a spoken explainer about {topic}. Exactly {count} short sentences. Start with a 3-word question. Use but and so for cause and effect. End with a comment question. 7-9 words per sentence. Establish scale before a close view. Each sentence shows a physical action that causes the next. Select a literal subject for each sentence from '+', '.join(objects)+'. Return {"shots":[["object","English sentence"],...]}'
        prompt+=' Open with this selected hook: '+plan['hook']+' Build one chain of everyday situation, problem, cause, mechanism, science twist and payoff. Every shot must ask or resolve a mini-question. Include a sourced number or concrete comparison. End by asking for a comment about the opening scene. Use natural conversational Telugu with familiar English words in Latin script. No literary Telugu. For what-if stories clearly label fiction and estimates. Prefer literal sets: tap (kitchen), iced (ice glass), beads (condensation), kettle, earthview, sea, shower (rain), rocks (asteroids), sunfire, eruption, molecule (H2O). Never use arbitrary objects or geometric placeholders. Revisit a real location when needed.'
        if engine!='local':
            print('Checking and writing all three languages',flush=True)
            prompt=prompt.replace('["object","English sentence"]','["object","English sentence","Telugu sentence","Hindi sentence"]')
            result=ask(prompt+' Each row MUST have four strings. Use Telugu script and Devanagari. Same meaning across translations. Native conversational Telugu 5-7 words per line, 2 or 3 words in first question. Last line must invite a comment. Use natural, grammatical spoken English with articles and complete sentences. Keep only facts that directly explain the question. No disconnected trivia. Do not force an object name into narration. Use a simple how or why question as hook. Before answering, compare every claim with the evidence, remove unsupported links and speculation, proofread the three translations, and include a short field "review" alongside "shots" listing qualifications.',4096)
            save('review.json',result.get('review',[]))
            pairs=result['shots']
            if abs(len(pairs)-count)>2 or not all(isinstance(p,list) and len(p)==4 for p in pairs):raise ValueError('Incomplete multilingual script. Try a shorter topic.')
            def needs_revision(rows):
                speech=' '.join(str(r[2]) for r in rows)
                return ('మంచు పాయింట్' in speech or not re.search('[a-zA-Z]',speech)
                        or speech.count('?')<len(rows)//3
                        or not re.search('comment|కామెంట్',rows[-1][2],re.I))
            if needs_revision(pairs):
                pairs=ask(prompt+' Rewrite this draft in four columns per shot (object, English, Telugu, Hindi). Keep common English words and science terms like dew point in Latin script in Telugu. Ask a mini-question every other shot and explicitly invite a comment in the last. Correct causal errors. Draft: '+json.dumps(pairs,ensure_ascii=False),4096)['shots']
                if abs(len(pairs)-count)>2 or not all(isinstance(r,list) and len(r)==4 and all(isinstance(t,str) for t in r) for r in pairs) or needs_revision(pairs):
                    raise ValueError('Draft failed the conversational narration check. Try another angle.')
            lines=[dict(object=obj,en=en,te=te,hi=hi) for obj,en,te,hi in pairs]
        else:
            for _ in range(3):
                pairs=ask(prompt)['shots']
                if abs(len(pairs)-count)<=2 and all(isinstance(p,list) and len(p)==2 for p in pairs):break
                prompt+=f' Exactly {count} pairs required.'
            else:raise ValueError('Script length mismatch. Try a shorter question.')
            lines=[dict(object=obj,en=en) for obj,en in pairs]
            print('Checking against source extracts',flush=True)
            check=ask('Evidence: '+evidence+'\nReturn factual corrections only for unsupported claims as {"changes":[[zero based index,"corrected short English sentence"]]} or {"changes":[]}.\n'+json.dumps(list(enumerate(pairs))))
            save('review.json',check)
            for i,s in check.get('changes',[]):
                if 0<int(i)<len(lines)-1 and '?' not in lines[int(i)]['en'] and len(s.split())<=12:lines[int(i)]['en']=s
        if '?' not in lines[0]['en'] or len(lines[0]['en'].split())>5:
            lines[0]['en']='How does this happen?'
        if '?' not in lines[-1]['en']:lines[-1]['en']='What surprised you? Tell us below!'
        lines[0]['en']=plan['hook']
        lines[0]['hookPlan']=plan
        lines[-1]['object']=lines[0]['object']
    save('research.json',research)
    translate(ask,lines,src)
    if mode!='script':
        if len(lines[0]['te'].split())>4 or '?' not in lines[0]['te']:lines[0]['te']='ఇదెలా జరుగుతుంది?'
        if '?' not in lines[-1]['te']:lines[-1]['te']='ఏం ఆశ్చర్యపరిచింది? కామెంట్ చేయండి!'
    used=set()
    for i,b in enumerate(lines):
        obj=b['object']
        if mode!='script':
            matchers=[('thunder','sound|thunderclap|pressure wave|rumble'),('volcano','volcan'),('battery','battery'),('heat','heat|hotter|temperature'),('ion','ioniz|ionis'),('rain','rain|water droplet'),('crystal','ice|hail'),('charge','charg|positive|negative'),('arc','spark|path|channel'),('lightning','lightning|flash'),('discharge','electric|bolt|storm')]
            matchers=[('eruption','volcan'),('kettle','steam|boiling'),('iced','ice water|cold glass'),('beads','condens|dew point'),('shower','rainfall|downpour'),('sea','ocean|waves'),('earthview','planet earth'),('rocks','asteroid')]+[x for x in matchers if x[0]!='crystal']
            match=next((o for o,pat in matchers if o not in used and re.search(pat,b['en'],re.I)),None)
            if match:obj=match
        if mode!='script' and i==len(lines)-1:obj=lines[0]['object']
        if obj not in objects or obj in ('sphere','cube','gear','ring','band','pendant') and mode!='script' and obj not in b['en'].lower():
            obj=next((x for x in objects if re.search(r'\b'+re.escape(x)+r'\b',b['en'],re.I)),None)
            if not obj:raise ValueError('No matching visual available for '+b['en']+' Try a narrower story or an illustrated script.')
        used.add(obj)
        b.update(object=obj,prompt=obj+' • '+b['en'],take=0,mood='question' if '?' in b['en'] else ('story','impact','story','reveal')[i%4],seconds=max(2.6,min(5,len(b['en'].split())*.39)))
    fit(lines,seconds)
    cache.mkdir(parents=True,exist_ok=True)
    save(cache/'research.json',research)
    save(cache/'lines.json',lines)
    return lines
