import os,re,json,shutil
from datetime import datetime
from mix import ROOT,Path,ff,save
from catalog import publish
jobs=ROOT/'projects'
jobs.mkdir(exist_ok=True)
def folder(uid):
    if uid in ('v2','showcase'):return ROOT/uid
    if not re.fullmatch('[a-f0-9]{12}',uid):raise ValueError('Unknown project')
    return jobs/uid

def read_json(file,default):
    try:return json.loads(file.read_text('utf8'))
    except (OSError,ValueError):return default

def record(d):
    lines=read_json(d/'plan.json',[])
    settings=read_json(d/'settings.json',{})
    if not lines or (d/'preview.mp3').exists():return
    status=read_json(d/'status.json',{}).get('status')
    if status is None:status='Ready' if list(d.glob('??-off.mp4')) else 'Draft'
    return dict(uid=d.name,title=settings.get('topic','Gold • original'),date=datetime.fromtimestamp((d/'plan.json').stat().st_mtime).isoformat(),status=status,voice=settings.get('voice','te'),sub=settings.get('sub','te'),duration=round(sum(b['seconds'] for b in lines),1),count=len(lines),deleted=(d/'.deleted').exists(),poster=(d/'cover.jpg').exists())

def listing():
    cards=[]
    for d in [ROOT/'showcase',ROOT/'v2',*jobs.iterdir()]:
        if not re.fullmatch('showcase|v2|[0-9a-f]{12}',d.name):continue
        item=record(d)
        if item:cards.append(item)
    return sorted(cards,key=lambda x:(x['uid']=='showcase',x['date']),reverse=True)

def cover(d):
    if (d/'cover.jpg').exists():return
    src=next((p for p in [d/'shot0.mp4',d/'master.mp4',*d.glob('shot*.mp4')] if p.exists()),None)
    if src:
        ff('-ss','0.68','-i',src,'-frames:v',1,'-vf','scale=540:960','-q:v',2,d/'cover.jpg')

def reuse(src,dst):
    if Path(dst).exists():raise ValueError('Output already exists')
    try:os.link(src,dst)
    except OSError:shutil.copyfile(src,dst)
