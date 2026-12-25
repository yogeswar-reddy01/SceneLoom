from mix import *
from episodes import episode
from library import cover
import sys
for uid,topic,duration in [('ace000000001','Neeru ela erpadindi?',60),('ace000000002','Why does a cold glass sweat?',30)]:
    d=ROOT/'projects'/uid
    d.mkdir(exist_ok=True)
    os.chdir(d)
    if 'audio' in sys.argv:
        lines=episode(topic,duration)
        for b in lines:b.update(speaker='Shruti',delivery='storyteller',pitch=1,pace=3,pause=100)
        narrate(lines,'te',auto_fit=True)
        save('plan.json',lines)
        save('settings.json',dict(topic=topic,voice='te',speaker='Shruti',sub='te',duration=duration,delivery='storyteller',pitch=1,pace=3,pause=100,music=True))
    else:
        lines=json.loads(Path('plan.json').read_text('utf8'))
        draw(lines,range(len(lines)))
        combine(lines)
        export('te','te')
        cover(d)
