from catalog import *
import re
PLATES='tap earthview eruption sea shower rocks iced beads kettle molecule cosmic sunfire dew doubleglass'.split()
ANGLES=['what-if','hidden underground','daily mystery','number shock','myth busting']
def choose(angles):
    if len(angles)!=5 or not all(isinstance(h,str) and h.strip() for h in angles):
        raise ValueError('Five hook questions required')
    def score(h):
        return 4*int('?' in h)+3*int(len(h.split())<=4)+2*int(bool(re.search(r'you|your|glass|phone|మీ|గ్లాస్|నీళ్ల|mirror|tea',h,re.I)))-.02*len(h)
    scores=[score(h) for h in angles]
    idx=scores.index(max(scores))
    result=dict(angles=dict(zip(ANGLES,angles)),selected=idx,hook=angles[idx],scores=scores)
    save('hooks.json',result)
    return result

def episode(topic,duration):
    cold=bool(re.search('condens|cold glass|ice glass|cold drink|dew point',topic,re.I))
    if not cold and not re.search('neeru ela|నీరు ఎలా|నీళ్లు ఎలా|water origin|origin of water|water form|water come|how did water|water earth meedha ela',topic,re.I):return
    if (cold and duration!=30) or (not cold and duration==90):return
    raw=(ROOT/'episodes.txt').read_text('utf8').split('---')[int(cold)].strip().splitlines()
    lines=[]
    for i,row in enumerate(raw):
        obj,te,en,hi=row.split('|')
        lines.append(dict(object=obj,te=te,en=en,hi=hi,prompt=obj+' • '+en,mood='reveal' if i==len(raw)-2 else 'question' if '?' in te else 'story',take=i%3,seconds=3.6))
    if duration==30 and not cold:lines=[lines[i] for i in (0,5,6,7,8,9,10,15,16)]
    fit(lines,duration)
    hooks=['What if Earth had no water?','What came out of early volcanoes?',lines[0]['te'],'Two plus one makes water?','Is every drop younger than Earth?'] if not cold else ['What if you wiped it dry?','Can moisture hide under a glass?',lines[0]['te'],'Two glasses, one wet table?','Is water seeping through glass?']
    selected=choose(hooks)
    lines[0]['hookPlan']=selected
    lines[0]['te']=selected['hook']
    save('research.json',['https://www.usgs.gov/water-science-school/science/condensation-and-water-cycle']+([] if cold else ['https://nasa.gov/specials/ocean-worlds/index.html']))
    return lines
