"""Generate narration first, then a constrained scene description from actual word offsets."""
import json,re
from catalog import fit,save
from gemini import client
def write(body,ask):
    from story import wiki
    from episodes import choose,ANGLES
    topic=body['topic']
    duration=int(body.get('duration',30))
    count={30:9,60:17,90:24}[duration]
    if not body.get('dynamic') and re.search('nozzle',topic,re.I) and re.search('petrol|fuel|gasoline',topic,re.I):
        sources=[dict(url='https://pei.org/wiki_pei/automatic-nozzle/',text='Technical notes: liquid fuel flowing through a Venturi creates suction. Air entering a small sensing port near the spout tip through a sensing tube limits the vacuum. When rising liquid covers this port the pressure drops in the diaphragm chamber. Pressure difference moves diaphragm, releases latch, spring closes main valve. Not a measurement of tank capacity.')]
    else:sources=wiki(ask,topic)
    if not sources:raise ValueError('Missing evidence for this topic')
    save('research.json',sources)
    print('Generating original Gemini narration',flush=True)
    result=ask('Topic: '+topic+' Evidence: '+str(sources)[:4500]+'''
    Return JSON {"hooks":[five short English hook questions in order '''+str(ANGLES)+'''],"selected":zero based index of most relatable hook,"shots":[["Telugu","English","Hindi"],...]}. Exactly '''+str(count)+''' shots. Make a native Telugu creator reel, speak directly to viewer, conversational Telugu script with familiar English words in Latin script naturally mixed. Short, punchy, fluent and specific. First line translated winning hook max 3 words. Each other shot 7 to 9 spoken words. Start with familiar everyday sound or detail. Answer topic precisely step by step. Use natural mini questions, a comparison, explain all moving parts, reveal counterintuitive twist then ask viewer a comment question echoing hook. Translate faithfully to English and Hindi Devanagari. No filler or invented claims. No safety advice.''',3000)
    for attempt in range(2):
        save('script-draft.json',result)
        rows=result['shots']
        en=' '.join(r[1] for r in rows)
        if len(rows)==count and all(re.search('[ఁ-౿]',r[0]) for r in rows) and 'comment' in en.lower() and (not re.search('nozzle',topic,re.I) or all(re.search(term,en,re.I) for term in ['cover|block|submerg','suction|vacuum','air','valve','latch|release'])):break
        result['shots']=ask('Rewrite the entire draft from evidence. Return {"shots":[["తెలుగు","English","Hindi"],...]}. Exactly '+str(count)+' shots. EVERY Telugu line must use Telugu alphabet for ALL Telugu words. Only English terms in Latin. No romanized Telugu. Sound like a curious Telugu friend, 6-8 words per shot. First hook just two words! Explain the full chain of causes and effects using only evidence. End with comment question. Evidence: '+str(sources)[:3400]+' Draft: '+json.dumps(rows,ensure_ascii=False),3000)['shots']
    save('script-draft.json',result)
    if not all(re.search('[ఁ-౿]',r[0]) for r in result['shots']):raise ValueError('Missing Telugu script')
    plan=choose(result['hooks'])
    j=int(result['selected'])
    plan.update(selected=j,hook=result['hooks'][j])
    save('hooks.json',plan)
    lines=[]
    for i,(te,en,hi) in enumerate(result['shots']):
        lines.append(dict(te=te,en=en,hi=hi,object='generated',prompt=en,mood='question' if '?' in te else 'reveal' if i>=count-3 else 'story',take=0,seconds=3.5))
    if len(lines)!=count:raise ValueError('Unexpected narration length')
    lines[0]['hookPlan']=plan
    fit(lines,duration)
    return lines

def direct(lines,ask):
    print('Designing geometry and movement from speech marks',flush=True)
    transcript=compact_transcript(lines)
    spec="""Direct one spatial explainer from these spoken beats. Return JSON only:
    {"parts":[[name,material,x1,y1,z1,x2,y2,z2,radius,group,dx,dy,flow]],"shots":[[focusPartName,viewWidth,cueWordIndex,initialStates,finalStates]],"blocking":[[subject,action,environment,cause,effect]]}.
    For each beat give one shot and one five-field blocking row of short concrete phrases. Begin with contrasting scale or states. Establish a familiar location and identifiable subject with a scale reference before moving inside. Keep directions consistent. Show the cause acting, then its visible consequence. Vary establishing, tracking, cross-section and close-up shots. Return to opening for payoff. Situate each process in connected surroundings. No arbitrary geometry. Build recognizable silhouettes from 24-48 joined rounded cylinders. x right y up z toward viewer; world x ±45 y ±55. Separate layers by radius. Materials steel black red brass blue cyan amber white rubber teal. Camera follows named part, width 115 for context, 22-65 for detail. 
    State maps group name to 0..1, same groups move together. Solid flow=0 translates by state*(dx,dy), default 0. Stream flow=1 runs A to B with state intensity, default 1. Specify persistent states. Move relevant parts at the zero-based spoken action word index. Show a physical change every beat. Input rows [meaning,ordered words,optional visual direction]."""
    if any('nozzle' in b['en'].lower() for b in lines):
        spec+="""
        Essential art direction: grip left; long bent spout descending right, tip inside filler neck. substantial RED enamel body and rubber angled grip, black guard, steel lever, black hose curving away. Metal spout with collar, separate sensing port, two filler walls and rising horizontal amber surface BELOW tip. Use at least 30 parts. Build a continuous amber stream group 'fuel' in 4 connected segments all the way through the spout. Separate cyan stream group 'air' from tip back. Streams MUST be z=16 in front. Liquid surface group 'level' rises dy=14 to cover port. Valve group 'valve' moves down dy=-6. Latch must visibly release. Each before and after dictionary MUST specify fuel,air,level,valve. Air goes to zero when level rises, fuel goes to zero when valve shuts. Macro shots focus on spoken components. No missing parts.
        """
    spec+=' Example shot ["lever",45,1,{"handle":0},{"handle":1}]. Both states MUST be JSON objects keyed by actual part groups with numeric values, never descriptive strings. Restart word indices at zero for EACH beat. Use numbers for widths.'
    data=ask(spec+json.dumps(transcript,ensure_ascii=False,separators=(',',':')),6500)
    save('direction.json',data)
    apply_direction(lines,data)

def number(value,default):
    import math
    try:
        n=float(value)
        if math.isfinite(n):return n
    except (ValueError,TypeError,OverflowError):pass
    return default

def apply_direction(lines,data,persist=True):
    if len(data['shots'])!=len(lines) or not 1<=len(data['parts'])<=100:raise ValueError('Invalid scene count')
    for part in data['parts']:
        if len(part)!=13 or not all(isinstance(part[i],str) for i in (0,1,9)) or not all(isinstance(part[i],(int,float)) and abs(part[i])<=500 for i in (2,3,4,5,6,7,8,10,11,12)):
            raise ValueError('Invalid generated part geometry. Generate a new design.')
    groups={p[9] for p in data['parts']}
    names={p[0] for p in data['parts']}
    previous={}
    warnings=[]
    offset=0
    for i,(b,shot) in enumerate(zip(lines,data['shots'])):
        if i<len(data.get('blocking',[])):
            fields=data['blocking'][i]
            if isinstance(fields,list) and len(fields)==5 and all(isinstance(f,str) for f in fields):
                b['blocking']=dict(zip(('subject','action','environment','cause','effect'),fields))
        if not isinstance(shot,list) or not shot or not isinstance(shot[0],str) or shot[0] not in names:
            raise ValueError(f'Unknown camera subject in scene {i+1}')
        focus,width,cue,start,end=(shot+[None]*4)[:5]
        count=len(b.get('words',[]))
        cue=int(number(cue,count//2))
        if cue>=count and offset<=cue<offset+count:cue-=offset
        if not 0<=cue<count:cue=count//2
        offset+=count
        states=[]
        for raw in (start,end):
            state={}
            if isinstance(raw,dict):
                for key,value in raw.items():
                    n=number(value,None)
                    if key in groups and n is not None:state[key]=max(0,min(1,n))
            if not isinstance(raw,dict) or len(state)!=len(raw):
                if i+1 not in warnings:warnings.append(i+1)
                state={**previous,**state}
            previous={**previous,**state}
            states.append(state)
        b['design']=dict(parts=data['parts'],shot=[focus,max(10,min(190,number(width,65))),cue,*states])
    if warnings and not persist:
        raise ValueError('Motion must use numeric group maps')
    if warnings:
        print('Incomplete motion states, retaining available controls and timed camera cues in scenes',warnings,flush=True)
        save('motion-warnings.json',dict(recoveredScenes=warnings))
    if persist:save('plan.json',lines)

def compact_transcript(lines):
    return [[b['en'],[w['text'] for w in b['words']]]+([b['prompt']] if b['prompt']!=b['en'] else []) for b in lines]
