from catalog import gold_story,publish
from mix import *
import shutil
def build():
    path=ROOT/'showcase'
    path.mkdir(exist_ok=True)
    os.chdir(path)
    lines=gold_story(60)
    save('plan.json',lines)
    save('settings.json',dict(topic='Gold ela, ekkada thayyaraithundhi?',voice='te',speaker='Shruti',sub='te',music=True,duration=60,accent='#ffae43',template='explainer',position='lower',caption='gold'))
    save('research.json',json.loads((ROOT/'gold.json').read_text('utf8'))['sources'])
    for lang in voices:
        narrate(lines,lang)
        save(lang+'-post.json',publish(lines,lang,'Gold'))
    missing=[i for i in range(len(lines)) if not Path(f'shot{i}.mp4').exists() or Path(f'shot{i}.mp4').stat().st_size<50000]
    if missing:draw(lines,missing)
    combine(lines)
    for lang,sub in [('te','te'),('en','en'),('te','hi')]:
        export(lang,sub)
if __name__=='__main__':build()
