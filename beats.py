"""Compile speech marks into physical action, cut and camera cues."""
import re,json
from pathlib import Path
VERSION=4
# (subject, setting, visible action, cue stems, event phase)
ACTIONS={
'collapse':('stellar core','massive star','compress then eject the envelope','కుప్ప|collaps',.55),
'nova':('two stellar cores','space','collide and eject matter','ఢీ|collid',.49),
'decay':('heavy nucleus','atomic scale','change composition','బంగార|gold',.68),
'catcher':('nucleus','atomic scale','capture incoming particles','పట్టుక|capture',.71),
'forge':('molten metal','workshop','pour and solidify','ఉంగర|ring',.74),
'crystal':('mineral deposits','rock fracture','build up deposits','పేరు|build',.69),
'magma':('hot fluid','rock fracture','carry dissolved material','మోసు|carry',.63),
'binary':('two stars','space','orbit around shared centre','రెండు|two',.21),
'spiral':('binary system','space','accelerate inward','వేగ|faster',.7),
'ejecta':('neutron-rich debris','space','expand from impact','న్యూట్రా|neutron',.49),
'world':('planet','accretion disk','assemble from rocks','భూమి|earth',.55),
'nebula':('dust cloud','solar nursery','mix and contract','మేఘ|cloud',.62),
'giant':('massive star','space','expand toward end of life','భారీ|massive',.25),
'pulsar':('compact remnant','space','emit two beams','న్యూట్రా|neutron',.5),
'wipe':('wet glass','table','wipe away droplets','తుడి|wipe',.42),
'probe':('air against glass','table','cool at the surface','చల్ల|cool',.62),
'beads':('water vapor','cold surface','coalesce into drops','చుక్క|drops',.56),
'doubleglass':('two glasses','table','compare cold and ambient','చల్ల|cold',.65),
'iced':('ice water','table','collect moisture on glass','చుక్క|drops|లీక|leak',.5),
'air':('vapor','air near glass','approach surface','vapor|ఆవిరి',.56),
'dew':('drops','outer surface','form from air','గాలి|air',.54),
'shower':('rain','clouds','precipitate','వర్ష|rain',.55),
'eruption':('volcano','crust','release vapor','ఆవిరి|steam',.53),
'molecule':('atoms','molecular scale','bond','కల|join|bond',.68),
'lightning':('charge','cloud','discharge','మెరుప|lightning',.5)}
def plan(lines,lang):
    out=[]
    for i,b in enumerate(lines):
        obj=b['object']
        words=b.get('words',[])
        if not words:continue
        subject,env,act,pattern,phase=ACTIONS.get(obj,(obj,'studio',b['en'],r'(?!)',.5))
        idx=next((j for j,w in enumerate(words) if re.search(pattern,w['text'],re.I)),len(words)//2)
        camera='establish' if i==0 else 'return' if i==len(lines)-1 else 'detail' if env in ('atomic scale','rock fracture','cold surface') else 'follow' if i%2 else 'reveal'
        if obj=='generated':
            focus,width,idx,old,new=b['design']['shot']
            subject=focus
            env='cutaway'
            camera='establish' if width>=90 else 'detail' if width<40 else 'follow'
            act=b['en']
        w=words[min(len(words)-1,max(0,int(idx)))]
        cue=round((w['start']+w['end'])/2-b['start'],3)
        pauses=[round((a['end']+z['start'])/2-b['start'],3) for a,z in zip(words,words[1:]) if z['start']-a['end']>.26]
        entry=dict(subject=subject,environment=env,action=act,cause=lines[i-1]['en'] if i else 'opening question',effect=b['en'],camera=camera,cue=cue,word=w['text'],phase=phase,pauses=pauses)
        if b.get('blocking'):
            entry.update({k:v for k,v in b['blocking'].items() if k in ('subject','environment','cause','effect','action')})
        # Use a second view for a spoken contrast or change of location.
        for regex,target,when in [('అంతరిక్ష|space','cosmic','but'),('బయట|outside','beads','inside'),('భూమి|earth','earthview','form earth'),('చుక్క|drops','beads','condens'),('ఉంగర|ring','band','melt')]:
            if when not in b['en'].lower() or obj=='generated':continue
            mark=next((a for a in words if re.search(regex,a['text'],re.I)),None)
            if mark:
                cut=mark['start']-b['start']
                if when=='but' and pauses:cut=pauses[0]
                if .38<cut<b['seconds']-.42:
                    entry.update(cut=round(cut,3),insert=target if target!=obj else ('iced' if when=='inside' else 'air'),insertFirst=target==obj)
                    break
        b['beat']=entry
        out.append(dict(index=i,start=b['start'],end=b['end'],**entry))
    if out:Path('beats.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
def motion_at(b,t):
    beat=b.get('beat',{})
    d=b['seconds']
    cue=max(.08,min(d-.08,beat.get('cue',d*.5)))
    phase=beat.get('phase',.5)
    u=phase*t/cue if t<cue else phase+(1-phase)*(t-cue)/(d-cue)
    obj=b['object']
    if 'cut' in beat:
        cut=beat['cut']
        if (t<cut)==beat['insertFirst']:
            obj=beat['insert']
            u=t/cut if t<cut else (t-cut)/(d-cut)
        elif beat['insertFirst']:u=(t-cut)/(d-cut)
    return obj,min(1.,max(0.,u)),beat.get('camera','establish')
