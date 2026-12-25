from render import *
from dub import *
import re
def save(name,value):
    Path(name).write_text(json.dumps(value,ensure_ascii=False,indent=2),'utf8')
def default():
    lines=gold()
    for b,d in zip(lines,[1.8,3.36,3.88,3.68,3.92,3.68,4,3.52,4.32,3.12,3,4.44,2.8,4,3.36,4.48,3.64,4.24,2.92,3.68]):
        b.update(seconds=d,prompt=b['object']+' • '+b['en'],take=0)
    return lines
def draw(lines,indices,width=1080):
    generated=any(b['object']=='generated' for b in lines)
    if generated:
        from stage import Stage
        width=720
    from beats import motion_at
    s=Studio(width)
    import encoding
    if generated:stage=Stage(s)
    indices=list(indices)
    whole=indices==list(range(len(lines))) and len(indices)>1 and len({b.get('accent') for b in lines})==1
    for group in ([indices] if whole else [[j] for j in indices]):
        b=lines[group[0]]
        filt="vflip,format=yuv420p" if not generated else 'vflip,scale=1080:1920:flags=lanczos,format=yuv420p'
        if b.get('accent','#ffae43')!='#ffae43':
            import colorsys
            color=bytes.fromhex(b['accent'][1:])
            hue=colorsys.rgb_to_hsv(*color)[0]*360
            filt+=f',hue=h={hue-34:.2f}'
        args=[encoding.hardware() or 'ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%s.size,'-r','25','-i','-','-vf',filt,*encoding.options(15)]
        if whole:
            boundaries=np.cumsum([round(b['seconds']*fps) for b in lines])[:-1]
            args+=['-force_key_frames',','.join(f'{k/fps:.2f}' for k in boundaries),'-f','segment','-segment_frames',','.join(map(str,boundaries)),'-reset_timestamps','1','shot%d.mp4']
        else:args+=[f'shot{group[0]}.mp4']
        print('Encoder',args[0],flush=True)
        with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
          for i in group:
            b=lines[i]
            print('Animating',i+1,b['object'],flush=True)
            n=round(b['seconds']*fps)
            photo=None
            if generated:stage.set_background(None)
            if b.get('dynamic'):
                import dynamic_scene
                if b['dynamic']['placement']=='environment':
                    stage.set_background(dynamic_scene.still(b))
                elif any(dynamic_scene.photo_frame(b,k/fps) for k in range(n)):
                    photo=dynamic_scene.still(b)
            for k in range(n):
                if photo and dynamic_scene.photo_frame(b,k/fps):
                    proc.stdin.write(photo)
                    continue
                obj,u,camera=motion_at(b,k/fps)
                pulse=max((math.exp(-abs(k/fps+b.get('start',0)-w['start'])*14) for w in b.get('words',[])),default=0.)
                t=k/fps+b['take']*.87
                if i==len(lines)-1 and b['object']=='band':
                    t=(u-1)*b['seconds']
                    u*=1-max(0,(u-.9)*10)
                prompt=b['prompt'].split('•')[0].lower()
                if 'fast' in prompt:t*=1.5
                if 'reverse' in prompt:t=-t
                if 'slow' in prompt:t*=.72
                if 'close' in prompt:u=min(1.,u*1.4+.16)
                frame=stage.frame(b,k/fps,u) if obj=='generated' else s.frame(obj,t,u,pulse,camera)
                proc.stdin.write(frame)
          proc.stdin.close()
          if proc.wait():raise ValueError('Video encoding failed')
if __name__=='__main__':
    import os
    Path('v2').mkdir(exist_ok=True)
    os.chdir('v2')
    lines=default()
    save('plan.json',lines)
    draw(lines,range(len(lines)))
