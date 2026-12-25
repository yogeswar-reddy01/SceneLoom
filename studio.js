'use strict'
const $=id=>document.getElementById(id),v=$('player')
const names={te:'Telugu',en:'English',hi:'Hindi',off:'Off'}
let lib,data,base,mode='topic',trashed=false,busy=false,pending=false,view='library',playing=-1,sindhuReady=false
const settings=['voice','sub','speaker','template','position','caption','scale','font','accent','duration']
function notice(t){$('alert').textContent=t;$('alert').hidden=!t}
async function api(url,body){
 const r=await fetch(url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
 if(!r.ok)throw Error(r.status===409?'Another video is processing.':'Could not open this project.')
 return r.json()
}
function button(t,fn,css=''){
 const b=document.createElement('button');b.textContent=t;b.className=css;b.onclick=fn;return b
}
function clock(t){return Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')}
function switchView(name){
 v.pause();$('sound').pause();$('sound').hidden=true;view=name
 $('library').hidden=name!=='library';$('desk').hidden=name==='library'
 for(const id of ['brief','createActions'])$(id).hidden=name!=='create'
 for(const id of ['shots','editActions','publish'])$(id).hidden=name!=='edit'
 $('videos').classList.toggle('on',name==='library'&&!trashed)
 $('trash').classList.toggle('on',name==='library'&&trashed)
 $('new').classList.toggle('on',name==='create')
 if(!busy)notice('')
 window.scrollTo(0,0)
}
async function library(trash=false){
 trashed=trash;switchView('library')
 $('libTitle').textContent=trash?'Trash':'My videos'
 $('search').value='';$('filter').value='All statuses'
 lib=await api('/library');gallery();await providers()
}
function gallery(){
 const list=lib.cards.filter(c=>c.deleted===trashed&&c.title.toLowerCase().includes($('search').value.toLowerCase())&&($('filter').selectedIndex===0||$('filter').value===c.status))
 const feature=$('feature')
 feature.replaceChildren()
 if(!trashed&&list.some(c=>c.uid==='showcase')){
   feature.innerHTML='<div class="hero"><img src="/showcase/cover.jpg" alt=""><small>FEATURED STORY　/　01:00</small><h2>బంగారం ఎక్కడ పుట్టింది?</h2><p>From stellar cores to gold jewelry · 17 shots</p><div class="row"></div></div>'
   const row=feature.querySelector('.row')
   for(const [label,voice,sub] of [['▶　Telugu','te','te'],['English','en','en'],['Hindi captions','te','hi']])row.append(button(label,()=>openProject('showcase',voice,sub,true),sub==='te'?'cta':''))
 }
 $('total').textContent=list.length+' project'+(list.length===1?'':'s')
 $('gallery').replaceChildren()
 if(!list.length)$('gallery').textContent=trashed?'Nothing in Trash.':'No matching projects.'
 for(const c of list){
   const el=document.createElement('article');el.className='tile'
   el.innerHTML='<button class="thumb"><span class="badge"></span><span class="duration"></span></button><div class="info"><h3></h3><p></p><div class="row space"></div></div>'
   const q=s=>el.querySelector(s),thumb=q('.thumb')
   if(c.poster){const img=new Image();img.alt='';img.src='/'+c.uid+'/cover.jpg';thumb.prepend(img)}
   else thumb.prepend('✦')
   thumb.onclick=()=>openProject(c.uid);thumb.disabled=trashed
   q('.badge').textContent=c.status;q('.duration').textContent=clock(c.duration)
   q('h3').textContent=c.title;q('h3').title=c.title
   q('p').textContent=names[c.voice]+' · '+c.count+' shots · '+new Date(c.date).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})
   if(!trashed)q('.row').append(button('Open editor ↗',()=>openProject(c.uid),'flat minor'))
   q('.row').append(button(trashed?'Restore':'Delete',()=>remove(c.uid),'flat'))
   $('gallery').append(el)
 }
}
async function remove(uid){
 if(!trashed){
  let dialog=$('confirm');dialog.returnValue='cancel';dialog.showModal()
  await new Promise(ok=>dialog.addEventListener('close',ok,{once:true}))
  if(dialog.returnValue!=='delete')return
 }
 await api('/trash',{uid,restore:trashed});await library(trashed)
}
function chooseMode(m){
 if(m!==mode)$('topic').value=''
 mode=m;for(let b of $('modes').children)b.classList.toggle('on',b.dataset.mode===m)
 $('question').firstChild.textContent=m==='url'?'Public HTTPS article':m==='topic'?'Topic or question':'Project title'
 $('topic').placeholder=m==='url'?'https://…':m==='topic'?'Gold ela, ekkada thayyaraithundhi?':'Name this story'
 $('scriptWrap').hidden=m!=='script';$('pdfWrap').hidden=m!=='pdf';$('example').hidden=m!=='topic'
}
const tuning={delivery:'natural',pace:0,pitch:0,pause:0}
function tune(s){
 for(let k of Object.keys(tuning))$(k).value=s[k]??tuning[k]
 voiceNote()
}
function voiceNote(){
 const saved=$('speaker').value==='ElevenLabs · saved audio'
 $('elevenUpload').hidden=!saved
 if(saved)$('elevenPanel').open=true
 const local=$('voice').value==='te'&&!['Shruti','Mohan'].includes($('speaker').value)
 $('paceLabel').textContent=(1+Number($('pace').value)/100).toFixed(2)+'×'
 $('pitchLabel').textContent=Number($('pitch').value)>0?'+'+$('pitch').value:$('pitch').value
 $('speakerNote').textContent=(local?'Hima · Offline Telugu. Estimated caption timing. Check model rights before commercial use. ':'Edge · Word timing from the speech engine. ')+ 'Final pacing adapts to the shot duration.'
 if($('speaker').value.endsWith('· alternate'))$('speakerNote').textContent='Alternate take of the existing Hima speaker, using a different sampling seed. Estimated timing. Check rights before publishing.'
 if(saved)$('speakerNote').textContent='Saved ElevenLabs audio · exact script match required. Pace and pause apply. Pitch and delivery come from the recording. No cloud requests.'
 if($('speaker').value==='Sindhu')$('speakerNote').textContent=sindhuReady?'Cartesia · Telugu · Sonic 3.6. Free use is noncommercial. Preview and generation consume credits. Delivery and pitch are automatic.':'Preferred narrator · Sindhu. Cartesia Free is not configured. Preview and export use Shruti for the whole reel.'
 if($('speaker').value==='Lessac')$('speakerNote').textContent='Piper · Offline English. Estimated timing. Check the voice license before publishing.'
 $('sound').pause();$('sound').hidden=true
}
function speakers(selected){
 $('speaker').replaceChildren()
 if($('voice').value==='te')$('speaker').append(new Option('Sindhu · Cartesia · preferred','Sindhu'))
 const groups=$('voice').value==='te'?{'Edge · Telugu':['Shruti','Mohan'],'Hima · Offline Telugu':['Bhavana','Lakshmi','Sravani','Srinivas','Karthik','Pranay']}:{'India':['Neerja','Neerja Expressive','Prabhat'],'United States':['Guy','Ava','Emma','Brian'],'United Kingdom':['Oliver','Hollie']}
 if($('voice').value==='te')groups['Hima · experimental offline']=['Bhavana · alternate','Karthik · alternate']
 if($('voice').value==='en')groups['Piper · Offline English']=['Lessac']
 for(const [label,voices] of Object.entries(groups)){
   const opt=document.createElement('optgroup');opt.label=label
   for(let name of voices)opt.append(new Option(name,name))
   $('speaker').append(opt)
 }
 const saved=new Option(data?'ElevenLabs · saved audio':'ElevenLabs · open a draft to import','ElevenLabs · saved audio')
 saved.disabled=!data
 const live=new Option('ElevenLabs v3 · live locked','ElevenLabs · live')
 live.disabled=true
 $('speaker').append(saved,live)
 $('elevenFiles').value=''
 if($('voice').value==='en'&&['Shruti','Mohan'].includes(selected))selected='Guy'
 if([...$('speaker').options].some(o=>o.value===selected))$('speaker').value=selected
 voiceNote()
}
function presets(){
 const styles={...lib.styles,...JSON.parse(localStorage.getItem('lights')||'{}')}
 $('swatches').replaceChildren()
 for(let [name,color] of Object.entries(styles)){
   const b=button(name,()=>{$('accent').value=color;presets();mark()},'swatch')
   b.style.setProperty('--accent',color);b.classList.toggle('on',color===$('accent').value)
   $('swatches').append(b)
 }
 if(view==='create')v.style.filter='hue-rotate('+hue($('accent').value)+'deg)'
}
function hue(hex){
 let [r,g,b]=hex.slice(1).match(/../g).map(x=>parseInt(x,16))
 let d=Math.max(r,g,b)-Math.min(r,g,b)
 return !d?0:60*(Math.max(r,g,b)===r?(g-b)/d:Math.max(r,g,b)===g?2+(b-r)/d:4+(r-g)/d)-34
}
function configure(s){
 $('template').replaceChildren(...Object.entries(lib.templates).map(([k,t])=>new Option(t.name,k)))
 for(let k of settings)if(k!=='speaker')$(k).value=s[k]??({voice:'te',sub:'te',template:'explainer',duration:60,caption:'gold',font:'Auto',scale:0,position:'lower',accent:'#ffae43'}[k])
 speakers(s.speaker);tune(s);$('music').checked=s.music!==false;presets()
}
function create(){
 data=null;base='showcase';switchView('create');configure({});chooseMode('topic')
 $('heading').textContent='Create a reel';$('topic').value='';$('script').value='';$('pdf').value=''
 $('previewTitle').textContent='STUDIO SAMPLE';$('notice').textContent='Gold example · preview the lighting here.'
 $('files').replaceChildren();v.src='/showcase/te-te.mp4';v.poster='/showcase/cover.jpg';$('topic').focus()
}
async function openProject(id,voice,sub,play=false){
 data=await api('/'+id+'/plan');base=id;switchView('edit')
 configure(data.settings)
 if(voice){$('voice').value=voice;speakers(voice==='en'?'Guy':data.settings.voice==='te'?data.settings.speaker:'Sindhu')}
 if(sub)$('sub').value=sub
 data.objects=[...new Set([...data.objects,...'tap earthview eruption sea shower rocks iced beads kettle molecule cosmic sunfire dew doubleglass wipe probe air'.split(' ')])]
 $('topic').value=data.settings.topic;$('heading').textContent=data.settings.topic.slice(0,72)
 $('sources').textContent=data.sources.map(x=>typeof x==='string'?x:[x.url,x.text].join('\n')).join('\n\n')||'No source notes saved.'
 const plan=data.lines[0].hookPlan
 if(plan)$('sources').textContent='Story angles\n'+Object.entries(plan.angles).map(([type,line])=>(line===plan.hook?'★ ':'')+type+' — '+line).join('\n')+'\n\n'+$('sources').textContent
 $('previewTitle').textContent='LAST EXPORT';v.style.filter='';v.removeAttribute('poster')
 cards();show();if(play)v.play().catch(()=>{})
}
function show(){
 let l=$('voice').value,s=$('sub').value,file=l+'-'+s+'.mp4'
 let lines=data.lines
 const note=lines[0].hookPlan?'Illustrative reconstruction · '+(/what if|imagine/i.test(lines[0].en)?'Hypothetical scenario. ':'')+(/estimate|about|roughly|around/i.test(lines.map(b=>b.en).join(' '))?'Figures are approximate.':''):''
 $('post').value=[lines[0][l]+(data.settings.speaker==='ElevenLabs · saved audio'?' · elevenlabs.io':''),lines[Math.min(1,lines.length-1)][l]+' '+lines.at(-1)[l],note,data.post.hashtags.replace(/#TeluguFacts|#Explained/,l==='te'?'#TeluguFacts':'#Explained')].filter(Boolean).join('\n\n')
 $('files').replaceChildren()
 function add(name,label){
 if(!data.files.includes(name))return
 let a=document.createElement('a');a.href='/'+base+'/'+name;a.download=name;a.textContent=label;$('files').append(a)}
 if(data.files.includes(file)){v.src='/'+base+'/'+file;$('notice').textContent=names[l]+' voice · '+names[s]+(s==='off'?'':' captions')}
 else{v.removeAttribute('src');v.load();$('notice').textContent='Export to preview this combination.'}
 if(s!=='off')add(file,'↓ Captioned MP4')
 add(l+'-off.mp4','↓ Clean MP4');add(l+'-multi.mp4','↓ Selectable tracks')
 for(let code of ['te','hi','en'])add(l+'-'+code+'.srt','↓ '+names[code]+' SRT')
}
function mark(){if(view==='edit')$('notice').textContent='Preview shows the last export. Export to apply edits.'}
function count(){$('count').textContent=data.lines.length+' shots · '+data.lines.reduce((v,b)=>v+b.seconds,0).toFixed(1)+'s'}
function cards(){
 $('grid').replaceChildren();$('timeline').replaceChildren();playing=-1;count()
 data.lines.forEach((b,i)=>{
 let card=document.createElement('article')
 card.innerHTML='<div class="row"><video muted controls playsinline loop preload="none"></video><section><small>SHOT '+String(i+1).padStart(2,'0')+' · SCENE '+(b.scene||Math.floor(i/2)+1)+'</small><select aria-label="Object"></select><select aria-label="Delivery"></select><label>Seconds<input type="number" min="1" max="12" step=".04"></label></section></div><input class="prompt" aria-label="Visual prompt"><textarea rows="3" aria-label="Spoken line"></textarea><details><summary>Other languages</summary></details>'
 if(b.beat){
   const info=document.createElement('details'), title=document.createElement('summary')
   title.textContent=b.beat.camera+' · '+b.beat.word+'  +'+Number(b.beat.cue).toFixed(2)+'s'
   info.append(title)
   const desc=document.createElement('p')
   desc.textContent=[b.beat.subject,b.beat.environment,b.beat.action].join(' · ')+' — '+b.beat.cause+' → '+b.beat.effect
   info.append(desc);card.append(info)
 }
 let clip=card.querySelector('video'),f='shot'+i+'.mp4'
 if(data.files.includes(f)){clip.src='/'+base+'/'+f+'#t=0.65';observer.observe(clip)}
 let [obj,mood]=card.querySelectorAll('select'),d=card.querySelector('input'),p=card.querySelector('.prompt')
 for(let name of data.objects)obj.add(new Option(name,name))
 for(let name of ['question','impact','story','reveal'])mood.add(new Option(name,name))
 obj.value=b.object;mood.value=b.mood;p.value=b.prompt;d.value=b.seconds
 obj.onchange=()=>{b.object=obj.value;b.prompt=p.value=obj.value+' • '+b.en}
 mood.onchange=()=>b.mood=mood.value
 p.oninput=()=>{b.prompt=p.value;if(data.settings.dynamic)return;let key=p.value.toLowerCase().trim().split(/\W/)[0];if(data.objects.includes(key))obj.value=b.object=key}
 d.onchange=()=>{b.seconds=Number(d.value);count()}
 for(let lang of ['te','en','hi']){
 let first=lang===$('voice').value
 let txt=first?card.querySelector('textarea'):document.createElement('textarea')
 txt.value=b[lang];txt.lang=lang;txt.oninput=()=>b[lang]=txt.value
 if(!first)card.querySelector('details').append(names[lang],txt)
 }
 card.oninput=mark
 card.append(button('↻ Regenerate shot',()=>run('redo',i),'job'))
 $('grid').append(card)
 $('timeline').append(button(i+1,()=>{card.scrollIntoView({block:'center'});if(v.hasAttribute('src'))v.currentTime=data.lines.slice(0,i).reduce((s,x)=>s+x.seconds,0);else clip.play().catch(()=>{})}))
 })
}
const observer=new IntersectionObserver(entries=>{for(let e of entries)if(e.isIntersecting){e.target.preload='metadata';observer.unobserve(e.target)}})
v.ontimeupdate=()=>{
 if(!data||view!=='edit')return
 let s=0,idx=data.lines.findIndex(b=>(s+=b.seconds)>v.currentTime)
 if(idx===playing)return
 $('timeline').children[playing]?.classList.remove('on');$('grid').children[playing]?.classList.remove('playing')
 $('timeline').children[idx]?.classList.add('on');$('grid').children[idx]?.classList.add('playing');playing=idx
}
function block(flag){
 busy=flag
 document.querySelectorAll('.job,#auto,#draft,#export,#preview,#save').forEach(b=>b.disabled=flag)
}
async function run(action,index){
 if(busy)return
 try{
 const body={action,index,base,mode: data?'edit':mode,topic:$('topic').value.trim(),music:$('music').checked}
 for(let k of settings)body[k]=$(k).value
 for(let k of Object.keys(tuning))body[k]=$(k).value
 body.dynamic=data?!!data.settings.dynamic:$('dynamic').checked
 if(body.dynamic && action!=='preview'){
  body.engine=data?data.settings.engine:$('engine').value
  if(!data && (mode!=='topic'||body.engine==='local'||!connected))throw Error('Dynamic scenes need a topic and a connected Gemini Free Tier model.')
 }
 if(data)body.lines=data.lines
 else if(action!=='preview'){
  body.engine=$('engine').value
  body.fresh=body.dynamic||$('fresh').checked
  if(body.engine!=='local'&&!connected)throw Error('Confirm the Free Tier and connect first, or choose Local.')
  if(mode==='url'&&!/^https:\/\/[^\s/]+/i.test(body.topic))throw Error('Paste an HTTPS article link, or select Topic to ask a question.')
  if(mode==='script'){body.script=$('script').value.trim();if(!body.script)throw Error('Enter narration first.');body.topic||=body.script.slice(0,50)}
  if(mode==='pdf'){
   const file=$('pdf').files[0];if(!file||file.size>8000000)throw Error('Choose a PDF under 8 MB.')
   body.topic||=file.name
   body.pdf=await new Promise((ok,fail)=>{let r=new FileReader();r.onload=()=>ok(r.result.split(',')[1]);r.onerror=fail;r.readAsDataURL(file)})
  }
  if(!body.topic)throw Error('Enter a topic or use the gold example.')
 }
 if(body.speaker==='ElevenLabs · saved audio'){
   const files=Array.from($('elevenFiles').files).sort((a,b)=>a.name.localeCompare(b.name,'en',{numeric:true}))
   if(files.length){
     if(files.reduce((n,f)=>n+f.size,0)>10000000)throw Error('Keep the combined timestamp files under 10 MB.')
     body.elevenImports=[]
     for(const f of files){
       const parsed=JSON.parse(await f.text())
       for(const row of Array.isArray(parsed)?parsed:[parsed]){
         const {characters,character_start_times_seconds,character_end_times_seconds}=row.alignment
         body.elevenImports.push({audio_base64:row.audio_base64,alignment:{characters,character_start_times_seconds,character_end_times_seconds}})
       }
     }
     if(body.elevenImports.length!==body.lines.length)throw Error('One timestamp response is required per shot.')
   }
 }
 block(true);notice('Starting…');await api('/run',body);pending=true;await poll()
 }catch(e){block(false);notice(e.message)}
}
async function poll(){
 let s=await api('/state')
 if(s.busy){block(true);pending=true;notice('Working　·　'+(s.message.startsWith('llama_')?'Loading the local writing model. A new topic can take several minutes.':s.message))}
 else if(pending){
 pending=false;block(false)
 if(s.message.startsWith('Error'))return notice(s.message)
 if(s.action==='preview'){let a=$('sound');a.hidden=false;a.src='/'+s.uid+'/preview.mp3';a.play().catch(()=>{});notice($('speaker').value==='Sindhu'&&!sindhuReady?'Preview · Shruti fallback. Cartesia is not configured.':'Voice preview ready');return}
 await openProject(s.uid);notice(s.action==='redo'?'Shot regenerated. Export to update the full video.':'Project saved.')
 }
}
$('videos').onclick=$('logo').onclick=$('back').onclick=()=>library()
$('trash').onclick=()=>library(true);$('new').onclick=$('plus').onclick=create
$('search').oninput=$('filter').onchange=gallery
$('voice').onchange=()=>{speakers();if(data){cards();show()}}
$('sub').onchange=()=>{if(data)show()}
for(const [id,title,d] of [['try','Gold ela, ekkada thayyaraithundhi?',60],['water','Neeru ela erpadindi?',60],['glass','Why does a cold glass sweat?',30]])$(id).onclick=()=>{$('topic').value=title;$('duration').value=d;$('fresh').checked=false}
$('modes').onclick=e=>{if(e.target.dataset.mode)chooseMode(e.target.dataset.mode)}
$('accent').oninput=()=>{presets();mark()}
$('saveStyle').onclick=()=>{
 let name=$('styleName').value.trim();if(!name)return $('styleName').focus()
 const styles=JSON.parse(localStorage.getItem('lights')||'{}');styles[name]=$('accent').value
 localStorage.setItem('lights',JSON.stringify(styles));presets();$('styleName').value=''
}
$('copy').onclick=async()=>{await navigator.clipboard.writeText($('post').value);notice('Post copy copied.')}
for(let id of ['auto','draft','export','preview','save'])$(id).onclick=()=>run(id)
for(let id of ['music','position','font','scale','caption'])$(id).onchange=mark
for(let id of ['speaker',...Object.keys(tuning)])$(id).oninput=()=>{voiceNote();mark()}
$('resetVoice').onclick=()=>{tune({});mark()}
window.onunhandledrejection=e=>notice(e.reason.message)
let connected=false
async function providers(){
 const res=await fetch('/provider')
 if(!res.ok)return
 let provider=await res.json()
 connected=provider.enabled
 sindhuReady=provider.sindhu===true
 $('cartStatus').textContent=provider.sindhu===undefined?'Old server · use the updated SceneLoom server':sindhuReady?'Sindhu connected':provider.cartConfigured?'Server configured':'Setup required'
 $('cartConnect').disabled=provider.sindhu===undefined
 voiceNote()
 $('engine').replaceChildren(new Option('Local · Qwen','local'))
 for(const m of provider.models)$('engine').add(new Option('Google · '+m,m))
 $('engine').value=connected?(localStorage.getItem('model')||provider.models[0]):'local'
 if(connected)$('fresh').checked=true
 $('google').hidden=!connected
 $('keyState').textContent=connected?'Connected':provider.configured?'Server configured':'Setup required'
}
$('engine').onchange=()=>{$('google').hidden=$('engine').value==='local';if(!$('google').hidden)$('fresh').checked=true}
$('connect').onclick=async()=>{
 if(!$('free').checked)return $('keyState').textContent='Confirm the Free Tier setting first.'
 $('keyState').textContent='Checking…'
 const request={free:true,model:$('engine').value}
 const result=await api('/provider',request)
 if(result.error){$('keyState').textContent=result.error;return}
 localStorage.setItem('model',request.model);await providers()
}
$('forget').onclick=async()=>{await api('/provider',{clear:true});$('free').checked=false;await providers()}
$('cartConnect').onclick=async()=>{
 if(!$('cartFree').checked)return $('cartStatus').textContent='Confirm your Free workspace first.'
 $('cartStatus').textContent='Checking Sindhu…'
 const result=await api('/cartesia',{free:true})
 if(result.error)return $('cartStatus').textContent=result.error
 sindhuReady=true;$('cartStatus').textContent='Sindhu connected';voiceNote()
}
$('cartForget').onclick=async()=>{
 await api('/cartesia',{clear:true})
 $('cartFree').checked=false;sindhuReady=false;$('cartStatus').textContent='Disconnected';voiceNote()
}
library().then(()=>{poll();setInterval(poll,2300);if(location.hash==='#sindhu'){create();$('cartPanel').open=true;$('cartPanel').scrollIntoView({block:'center'})}})
