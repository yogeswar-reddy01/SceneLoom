"""Time an uncached render from a local saved studio sample, with voice only."""
import time,sys,os,re
from mix import *
from library import cover
name=sys.argv[1]
if not re.fullmatch('[a-z0-9_-]{1,40}',name):raise ValueError('Use a short new benchmark name')
source=ROOT/('projects/ace000000002' if 'glass' in name or name.startswith('beef') else 'showcase')
out=ROOT/'projects'/name
out.mkdir()
os.chdir(out)
lines=json.loads((source/'te-scenes.json').read_text('utf8'))
settings=json.loads((source/'settings.json').read_text('utf8'))
settings['music']=False
save('settings.json',settings)
save('status.json',dict(status='Rendering'))
start=time.perf_counter()
times={}
def step(name,fn):
    t=time.perf_counter()
    fn()
    times[name]=round(time.perf_counter()-t,3)
    print(name,times[name],flush=True)
    save('profile.json',times)
step('speech',lambda:narrate(lines,'te',music=False,auto_fit=True))
from beats import plan,VERSION
plan(lines,'te')
settings['renderer']=VERSION
save('settings.json',settings)
save('plan.json',lines)
step('draw',lambda:draw(lines,list(range(len(lines)))))
step('combine',lambda:combine(lines))
step('export',lambda:export('te','te'))
step('cover',lambda:cover(out))
times['total']=round(time.perf_counter()-start,3)
save('profile.json',times)
save('status.json',dict(status='Ready'))
print(times)
