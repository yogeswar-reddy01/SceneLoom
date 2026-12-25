"""Build a portable source archive without credentials or personal projects."""
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
base=Path(__file__).resolve().parent
source='main.py library.py pipeline.py catalog.py story.py sources.py gemini.py model.py animate.py render.py cosmos.glsl studio.frag voice.py dub.py offline.py mix.py home.html studio.css studio.js gold.json gold2.txt sample_run.py test_app.py test_site.py requirements.txt README.md REFERENCE.md package_source.py .gitignore'.split()+['Start Studio.cmd']
source+=['narrators.py','install_telugu.py','voice_demo.py','atlas.png','cafe.png','natural.frag','episodes.py','episodes.txt','run_real.py']
source+=['motion.py','stage.py','stage.frag','beats.py','encoding.py','benchmark.py','test_beats.py','eleven_voice.py','test_voices.py','VOICES.md']
source+=['cartesia_voice.py','test_cartesia.py']
source+=['dynamic_scene.py','image_trial.py','wan_benchmark.py']
with ZipFile(base/'SceneLoom-Studio-source.zip','w',ZIP_DEFLATED) as z:
    for name in source:z.write(base/name,name)
    for pattern in ('*.json','*.ass','*.srt','*.jpg'):
        for p in (base/'showcase').glob(pattern):z.write(p,'showcase/'+p.name)
with ZipFile(base/'Gold-subtitles.zip','w',ZIP_DEFLATED) as z:
    for pattern in ('*.srt','*.ass'):
        for p in (base/'showcase').glob(pattern):z.write(p,p.name)
