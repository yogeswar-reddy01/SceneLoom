"""Templates, editorial scripts and reusable styling for SceneLoom Studio."""
from animate import default, ROOT, save, objects
import json
TEMPLATES={'explainer':{'name':'Faceless explainer','format':'9:16','style':'Ember','duration':60}}
STYLES={'Ember':'#ffae43','Glacier':'#68cfff','Orchid':'#c09aff','Jade':'#4fe7a8'}
def is_gold(text):
    return text.strip().lower().strip('?') in ('gold','బంగారం','బంగారం ఎక్కడ పుట్టింది','బంగారం ఎలా, ఎక్కడ పుట్టింది','where was gold born','how is gold formed') or text.strip().lower().startswith('gold ela')
def gold_story(seconds):
    beats=default()
    def change(i,obj,text):
        te,en,hi=text.split('|')
        beats[i].update(object=obj,te=te,en=en,hi=hi,prompt=obj+' • '+en)
    change(1,'mine','గనుల్లో దొరుకుతుంది. కానీ పుట్టింది మాత్రం అంతరిక్షంలో!|We mine it on Earth. But it was born in space!|सोना खदानों में मिलता है, पर पैदा अंतरिक्ष में हुआ!')
    change(19,'pendant','మీ నగలో నక్షత్రాల కథ! ఊహించారా? కామెంట్ చేయండి.|A star in your jewelry! Surprised? Comment below.|आपके गहने में तारों की कहानी! हैरान हुए? बताइए।')
    beats[19]['seconds']=4.44
    beats[1]['seconds']=3.75
    if seconds==30:
        change(3,'giant','భారీ నక్షత్రం పేలాక న్యూట్రాన్ నక్షత్రం మిగలొచ్చు.|A massive star can leave behind a neutron star.|विशाल तारे के बाद न्यूट्रॉन तारा बच सकता है।')
        change(8,'nova','అలాంటివి రెండు ఢీకొంటే న్యూట్రాన్లు బయటకి చిమ్ముతాయి.|Two can collide, ejecting matter rich in neutrons.|दो तारे टकराएँ तो न्यूट्रॉन युक्त पदार्थ बिखरता है।')
        change(13,'nebula','అలాంటి బంగారం మన సౌర కుటుంబంలోకి చేరింది.|Some gold became part of our solar system.|वह सोना हमारे सौरमंडल का हिस्सा बना।')
        keep=[0,1,3,8,10,11,13,18,19]
    elif seconds==90:
        keep=list(range(20))
        change(2,'relic','భూమి పుట్టక ముందే బంగారం ఉంది!|In fact, gold already existed before our planet was born!|धरती बनने से पहले भी सोना मौजूद था!')
    else:keep=[i for i in range(20) if i not in (2,12,14)]
    lines=[beats[i] for i in keep]
    fit(lines,seconds)
    return lines
def fit(lines,seconds):
    # Work in whole frames. The hook stays under two seconds.
    if len(lines)==1:return
    left=round(seconds*25)-45
    lines[0]['seconds']=1.8
    weights=[b['seconds'] for b in lines[1:]]
    prev=0
    for j,b in enumerate(lines[1:]):
        edge=round(left*sum(weights[:j+1])/sum(weights))
        b['seconds']=(edge-prev)/25
        prev=edge
    for j,b in enumerate(lines):b['scene']=1+j*min(8,len(lines))//len(lines)
def publish(lines,lang,topic):
    tag=''.join(c for c in topic.split()[0] if c.isalnum())[:24]
    attribution=' · elevenlabs.io' if lines[0].get('speaker')=='ElevenLabs · saved audio' else ''
    return dict(title=lines[0][lang]+attribution,caption=lines[1 if len(lines)>1 else 0][lang]+' '+lines[-1][lang],hashtags='#'+(tag or 'Explainer')+' #Shorts '+('#TeluguFacts' if lang=='te' else '#Explained'))
