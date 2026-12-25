from voice import *
import moderngl as gl
import math
objects='ring ore stars star merge blast atom capture dust disk planet vein gear cube coin cell sphere'.split()
fps=25
from dub import gold, ROOT
objects=list(dict.fromkeys([s['object'] for s in gold()]+objects+['pendant','relic','lightning','rain','battery','dna','charge','arc','thunder','heat','ion','discharge','volcano']))

plates='tap earthview eruption sea shower rocks iced beads kettle molecule cosmic sunfire dew doubleglass'.split()
plates+=['wipe','probe','air']
objects+=plates+['generated']
class Studio:
    def __init__(self,w):
        self.ctx=c=gl.create_standalone_context()
        self.size=(w,w*16//9)
        self.f=c.simple_framebuffer(self.size,components=3)
        self.f.use()
        self.shaders={}
    def frame(self,obj,t,u,pulse,camera="establish",target=None):
        if obj not in objects: raise ValueError(obj)
        if obj not in self.shaders:
            shader=(ROOT/'studio.frag').read_text().replace('// COSMOS',(ROOT/'cosmos.glsl').read_text())
            if obj in plates:
                from PIL import Image
                if not hasattr(self,'atlas'):
                    im=Image.open(ROOT/'atlas.png').convert('RGB')
                    self.atlas=self.ctx.texture(im.size,3,im.tobytes(),alignment=1)
                    im=Image.open(ROOT/'cafe.png').convert('RGB')
                    self.cafe=self.ctx.texture(im.size,3,im.tobytes(),alignment=1)
                self.atlas.use(0)
                self.cafe.use(1)
                shader=(ROOT/'natural.frag').read_text()
            p=self.ctx.program(vertex_shader="""#version 330
            void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
            gl_Position=vec4(p*2.-1.,0.,1.);}""",
            fragment_shader=shader.replace('#version 330','#version 330\n#define '+obj))
            self.shaders[obj]=(p,self.ctx.vertex_array(p,[]))
        p,v=self.shaders[obj]
        if obj in plates:
            p['scene'].value=plates.index(obj)
            p['cafe'].value=1
        p['size'].value=self.size
        p['t'].value=t
        p['u'].value=u
        p['pulse'].value=pulse
        if 'lens' in p:p['lens'].value={'detail':1,'follow':2,'reveal':3,'return':4}.get(camera,0)
        v.render(vertices=3)
        if target is not None:
            self.f.read_into(target,components=3)
            return
        return self.f.read()

def clips(beats,width):
    studio=Studio(width)
    for i in range(8):
        shots=[b for b in beats if b['scene']==i+1]
        print('Animating scene',i+1,flush=True)
        with subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%studio.size,'-r',str(fps),'-i','-','-vf','vflip,format=yuv420p','-preset','veryfast','-crf','15','-c:v','libx264',f'scene{i+1}.mp4'],stdin=subprocess.PIPE) as proc:
            for j,b in enumerate(shots):
                start,end=round(b['start']*fps),round(b['end']*fps)
                for k in range(start-(5 if i and j==0 else 0),end+(5 if i<7 and j==len(shots)-1 else 0)):
                    pulse=max([math.exp(-abs(k/fps-a['start'])*18) for a in b['words']]+[0])
                    proc.stdin.write(studio.frame(b['object'],k/fps,max(0,min(1,(k-start)/(end-start))),pulse))
            proc.stdin.close()
            if proc.wait(): raise RuntimeError('Clip encoding failed')
if __name__=='__main__':
    from PIL import Image
    s=Studio(216)
    img=Image.new('RGB',(216*6,384*3))
    for i,obj in enumerate(objects):
        img.paste(Image.frombytes('RGB',s.size,s.frame(obj,i+1,.65,.4)).transpose(Image.Transpose.FLIP_TOP_BOTTOM),(i%6*216,i//6*384))
    img.save('frames.jpg',quality=93)

