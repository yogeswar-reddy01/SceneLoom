from animate import *
import wave,os
langs=['te','en','hi']
def clock(sec,ass=False):
    step=100 if ass else 1000
    x=round(sec*step)
    return f'{x//step//3600}:{x//step//60%60:02}:{x//step%60:02}.{x%100:02}' if ass else f'{x//step//3600:02}:{x//step//60%60:02}:{x//step%60:02},{x%1000:03}'

def captions(lines,spoken,sub):
    b=lines[0]
    pos={'lower':1382,'middle':960,'upper':370}.get(b.get('position'),1382)
    color={'gold':'45D9FF','mint':'ACFF63','sky':'FFDA64','pink':'D79AFF'}.get(b.get('caption'),'45D9FF')
    size=(94 if sub=='en' else 114)+int(b.get('scale',0))
    font='Segoe UI' if sub=='en' else 'Nirmala UI'
    if b.get('font')=='Nirmala UI':font='Nirmala UI'
    rows=[f'''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Reel,{font},{size},&H00FFFFFF,&H00FFFFFF,&H000D0905,&H75000000,-1,0,0,0,100,100,0,0,1,7,4,5,67,67,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text''']
    srt=[]
    for b in lines:
        words=b[sub].replace('{','').replace('}','').replace('\\','').split()
        n=len(words)
        anchors=b['words']
        same=sub==spoken and n==len(anchors)
        points=[x['start'] for x in anchors]+[anchors[-1]['end']]
        ts=np.interp(np.linspace(0,len(anchors),n+1),np.arange(len(points)),points)
        ts[-1]=min(b['end'],ts[-1]+.11)
        breaks={j for j in range(1,n) if same and anchors[j]['start']-anchors[j-1]['end']>.25}
        i=0
        while i<n:
            stop=min([x for x in breaks if x>i]+[n])
            length=min(3,stop-i)
            if stop-i==4 or (length==3 and len(' '.join(words[i:i+3]))>18):length=2
            j=i+length
            end=min(ts[j],anchors[j-1]['end']+.12) if j in breaks else ts[j]
            srt.append(f'{len(srt)+1}\n{clock(ts[i])} --> {clock(end)}\n'+' '.join(words[i:j])+'\n')
            for k in range(i,j):
                body=' '.join((r'{\c&H45D9FF&}'+words[x]+r'{\r}') if x==k else words[x] for x in range(i,j))
                until=end if k==j-1 else ts[k+1]
                rows.append(f'Dialogue: 0,{clock(ts[k],True)},{clock(until,True)},Reel,,0,0,0,,'+r'{\pos(540,1382)}'+body)
            i=j
    for ext,data in [('ass',rows),('srt',srt)]:
        text='\n'.join(data)+'\n'
        if ext=='ass':text=text.replace('540,1382',f'540,{pos}').replace('45D9FF',color)
        Path(f'{spoken}-{sub}.{ext}').write_text(text,'utf-8-sig')

def soundtrack(lines):
    sr=24000
    a=np.zeros(round(lines[-1]['end']*sr))
    rng=np.random.default_rng(9)
    for i,at in enumerate(range(0,len(a),12000)):
        s=a[at:at+48000]
        t=np.arange(len(s))/sr
        f=[73.416,55,65.406,49][i//8%4]
        if i%2==0:s+=.086*np.sin(6.283*t*f)*np.exp(-t*2)+.042*np.sin(12.566*t*f)*np.exp(-t*3)
        if i%8 in (0,3,6):s+=.042*np.sin(6.283*t*f*[4,6,8][i%8//3])*np.exp(-t*3)*np.minimum(1,t*40)
    for b in lines:
        for offset in ([0,.49*b['seconds']] if b['object']=='nova' else [0]):
            pos=round((b['start']+offset)*sr)
            s=a[max(0,pos-6000):pos+16000]
            t=(np.arange(len(s))-min(pos,6000))/sr
            noise=np.convolve(rng.normal(size=len(s)),np.ones(12)/12,'same')
            s+=.125*noise*np.exp(-abs(t+.045)*15)
            s+=(.29 if offset else .14)*np.sin(6.283*(95*t-74*t*t))*np.exp(-abs(t)*9)
    a[-6000:]*=np.linspace(1,0,6000)
    return a

def wav(name,samples):
    with wave.open(name,'wb') as w:
        w.setparams((1,2,24000,0,'NONE','NONE'))
        w.writeframes(np.clip(samples,-32767,32767).astype('<i2').tobytes())

def narrate(lines,lang,preview=False,music=True,auto_fit=False):
    if preview:
        stop=1
        while sum(b['seconds'] for b in lines[:stop])<5 and stop<len(lines):stop+=1
        lines=lines[:stop]
    audio=asyncio.run(read(lines,lang))
    if auto_fit and len(lines)>1:
        # Shorten only quiet interiors, preserving consonants and updating TTS marks.
        for i,(pcm,marks) in enumerate(audio):
            for j in reversed(range(1,len(marks))):
                left=marks[j-1]['offset']+marks[j-1]['duration']
                right=marks[j]['offset']
                a=round(left*.0024)+4800
                z=round(right*.0024)-4800
                if z-a>2400 and z<len(pcm) and np.max(np.abs(pcm[a:z].astype(float)))<650:
                    pcm=np.concatenate((pcm[:a],pcm[z:]))
                    for w in marks[j:]:w['offset']-=round((z-a)/.0024)
            audio[i]=(pcm,marks)
        from catalog import fit
        target=round(sum(b['seconds'] for b in lines))
        for b,(pcm,_) in zip(lines,audio):b['seconds']=max(1.6,len(pcm)/24000)
        fit(lines,target)
    track=[]
    pos=0
    for b,(pcm,marks) in zip(lines,audio):
        n=round(b['seconds']*24000)
        if lang=='en' and b['en']=='Then they collide! Matter bursts out into space.' and len(marks)==8:
            # Move a portion of the silence after the first sentence before it.
            a=marks[2]['offset']+marks[2]['duration']
            gap=marks[3]['offset']-a
            shift=max(0,int((gap-1400000)*.0024))
            cut=round((a+700000)*.0024)
            pcm=np.concatenate([np.zeros(shift,dtype=pcm.dtype),pcm[:cut],pcm[cut+shift:]])
            for mark in marks[:3]:mark['offset']+=round(shift/.0024)
        gap=round(b.get('pause',0)*24)
        speed=1+b.get('pace',0)/100
        natural=len(pcm)/n
        if preview:
            n=round(len(pcm)/speed)+gap
            natural=len(pcm)/n
        if b.get('pace',0) or gap:
            rate=max(speed if not auto_fit else .88,len(pcm)/max(n-gap,n*.82))
        else:
            rate=max(.84,natural)
        if rate>1.68 and gap:rate=max(speed,natural)
        if rate>(1.85 if pos==0 else 1.68):raise ValueError('Give this shot more time • '+b[lang])
        lead=min(round(.21*24000),max(0,round((n-len(pcm)/rate-gap)/2)))
        raw=pcm.tobytes()
        stretch_key=hashlib.sha256(raw+f'/atempo/{rate}/{n}'.encode()).hexdigest()
        cached=ROOT/'speech'/(stretch_key+'.fit')
        if cached.exists() and cached.stat().st_size==2*n:
            stretched=cached.read_bytes()
        else:
            stretched=ff('-ar',24000,'-f','s16le','-i','-','-af',f'atempo={rate},apad=whole_len={n},atrim=end_sample={n}','-f','s16le','-',input=raw,stdout=subprocess.PIPE).stdout
            cached.write_bytes(stretched)
        track.append(np.pad(np.frombuffer(stretched,dtype='<i2'),(lead,0))[:n])
        b.update(start=pos/24000,end=(pos+n)/24000,rate=rate,words=[dict(text=w['text'],start=(pos+lead)/24000+w['offset']/1e7/rate,end=(pos+lead)/24000+(w['offset']+w['duration'])/1e7/rate) for w in marks])
        pos+=n
    wav(lang+'.wav',np.concatenate(track))
    if preview:
        ff('-i',lang+'.wav','-af','highpass=f=70,loudnorm=I=-16:TP=-2:LRA=8,apad','-t',5,'-ar',48000,'-b:a','160k','preview.mp3')
        return
    if not music:
        ff('-i',lang+'.wav','-af',f'highpass=f=65,loudnorm=I=-16:TP=-2:LRA=8,aresample=48000,apad=whole_len={2*pos},atrim=end_sample={2*pos},asetpts=N/SR/TB','-ar',48000,'-b:a','192k',lang+'.m4a','-b:a','160k',lang+'-voice.mp3')
        save(lang+'-scenes.json',lines)
        for sub in langs:captions(lines,lang,sub)
        return
    wav('score.wav',soundtrack(lines)*32767)
    ff('-i',lang+'.wav','-i','score.wav','-filter_complex',f'[0:a]loudnorm=I=-16:TP=-2:LRA=8,aresample=48000[v];[v][1:a]amix=inputs=2:weights=1 {0.35 if music else 0}:normalize=0:duration=first,alimiter=limit=0.94:latency=1','-t',pos/24000,'-ar',48000,'-b:a','192k',lang+'.m4a')
    ff('-i',lang+'.wav','-b:a','160k',lang+'-voice.mp3')
    save(lang+'-scenes.json',lines)
    for sub in langs:captions(lines,lang,sub)

def combine(lines):
    Path('list.txt').write_text(''.join(f"file 'shot{i}.mp4'\n" for i in range(len(lines))))
    ff('-f','concat','-safe','0','-i','list.txt','-c','copy','master.mp4')

def export(lang,sub):
    print('Export',lang,sub,flush=True)
    if sub!='off':
        import encoding
        args=['-i','master.mp4','-i',lang+'.m4a','-vf',f'ass={lang}-{sub}.ass,format=yuv420p',*encoding.options(16),'-c:a','copy','-movflags','+faststart',f'{lang}-{sub}.mp4']
        subprocess.run([encoding.hardware() or 'ffmpeg','-loglevel','error','-y',*args],check=True)
    ff('-i','master.mp4','-i',lang+'.m4a','-c','copy','-movflags','+faststart',lang+'-off.mp4')
    ff('-i',lang+'-off.mp4','-i',lang+'-te.srt','-i',lang+'-en.srt','-i',lang+'-hi.srt','-map',0,'-map',1,'-map',2,'-map',3,'-c','copy','-c:s','mov_text','-metadata:s:s:0','language=tel','-metadata:s:s:1','language=eng','-metadata:s:s:2','language=hin','-disposition:s:0','0',lang+'-multi.mp4')
if __name__=='__main__':
    os.chdir('v2')
    lines=default()
    for lang in sys.argv[1:]:
        narrate(lines,lang)
        combine(lines)
        export(lang,lang)

