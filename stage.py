import numpy as np, math
from pathlib import Path
palette=dict(steel='84929d',black='1a222d',red='b41d20',brass='c58332',blue='1565be',cyan='23bafa',amber='ff940e',white='e1ebed',rubber='232530',teal='077877')
class Stage:
    def __init__(self,studio):
        self.studio=studio
        self.p=studio.ctx.program(vertex_shader="""#version 330
        void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
        gl_Position=vec4(p*2.-1.,0.,1.);}""",fragment_shader=Path(__file__).with_suffix('.frag').read_text())
        self.v=studio.ctx.vertex_array(self.p,[])
        self.p['size'].value=studio.size
        self.background=None
    def set_background(self,photo):
        if self.background is not None:
            self.background.release()
            self.background=None
        self.p['hasPhoto'].value=photo is not None
        if photo:
            self.background=self.studio.ctx.texture(self.studio.size,3,photo)
            self.background.use(0)
    def frame(self,b,t,u,target=None):
        design=b['design']
        focus,zoom,index,before,after=design['shot']
        marks=b.get('words',[])
        when=marks[min(max(int(index),0),len(marks)-1)]['start']-b['start'] if marks else b['seconds']*.5
        h=min(1,max(0,(t-when+.095)/.4))
        h=h*h*(3-2*h)
        parts=[]
        center=(0,0)
        if getattr(self,'last',None) is not b:
            self.rows=design['parts'] if b.get('dynamic') else constrain(design)
            self.last=b
        for row in self.rows:
            name,mat,x,y,z,X,Y,Z,r,key,dx,dy,flow=row
            start=float(before.get(key,1 if flow else 0))
            end=float(after.get(key,start))
            amount=start+(end-start)*h
            if not b.get('dynamic') and key=='level' and start!=end:
                amount=start+(end-start)*min(1,max(0,t/max(.1,when)))
            if not b.get('dynamic') and key=='latch' and key not in before:
                amount=before.get('valve',0)+(after.get('valve',0)-before.get('valve',0))*h
            if not b.get('dynamic') and key=='valve' and 'fuel' in before:
                amount=1-before['fuel']+(before['fuel']-after.get('fuel',before['fuel']))*h
            dx*=amount
            dy*=amount
            if name==focus:center=((x+X)/2+dx,(y+Y)/2+(dy*.5 if key=='level' else dy))
            if flow and amount<.02:continue
            rgb=[v/255 for v in bytes.fromhex(palette.get(mat,'818996'))]
            parts.append([x+dx,y+dy,z,max(.1,r),X+dx,Y+dy,Z,amount if flow else -1 if key=='level' else 0,*rgb,.86 if mat in ('brass','steel') else .26])
        parts.sort(key=lambda a:(a[7]>0,a[2]))
        buf=np.zeros((100,12),'f4')
        if parts:buf[:len(parts)]=parts
        self.p['part'].write(buf.tobytes())
        self.p['count'].value=len(parts)
        self.p['clock'].value=t
        self.p['turn'].value=.11*math.sin(u*3+b['scene']+b['take'])
        move=b.get('beat',{}).get('camera')
        progress=min(1,max(0,t/max(.2,when+.2)))
        progress=progress**2*(3-2*progress)
        width=max(10,min(190,float(zoom)))*({'establish':1.16-.16*progress,'detail':1.34-.39*progress,'follow':1.08-.1*progress}.get(move,1.09-.16*u))
        if move=='detail':
            center=tuple(c*(.85+.15*progress) for c in center)
        self.p['cam'].value=center[0]+width*.035*(u-.5),center[1]-.09*width,width
        self.v.render(vertices=3)
        if target is not None:
            self.studio.f.read_into(target,components=3)
            return
        return self.studio.f.read()

def constrain(design):
    """Resolve mechanical contacts on generated parts, retaining the model's world coordinates."""
    rows=[list(r) for r in design['parts']]
    by={r[0]:r for r in rows}
    port=next((r for r in rows if 'port' in r[0] and 'sensor' in r[0]),None)
    level=next((r for r in rows if r[9]=='level'),None)
    def rod(mat,a,b,z,r,key='base',dx=0,dy=0,flow=0):
        if len(rows)<99:rows.append(['detail',mat,*a,z,*b,z,r,key,dx,dy,flow])
    if port and level:
        px,py=port[2:4]
        span=max(8,abs(level[5]-level[2])/2)
        travel=max(9,level[11])
        level[2:9]=[px-span,py-travel+1,18,px+span,py-travel+1,18,.6]
        level[11]=travel
        for i,w in enumerate(r for r in rows if 'wall' in r[0]):
            x=px+(-span if i%2==0 else span)
            w[2:9]=[x,py-travel-26,19,x,py+4,19,1.2]
            rod('black',(x,py+4),(x,py+5),20,2)
        rod('black',(px,py),(px+.2,py),19,.9)
        # Keep two visible paths within the spout wall.
        sp=[r for r in rows if r[0].startswith('spout')]
        if sp:
            for flow in ('air','fuel'):
                streams=[r for r in rows if r[9]==flow and r[-1]]
                if not streams:continue
                path=[r[2:4] for r in sp]+[sp[-1][5:7]]
                if flow=='air':path.reverse()
                for i,r in enumerate(streams):
                    def at(f):
                        k=min(len(sp)-1,int(f))
                        return [path[k][j]+(path[k+1][j]-path[k][j])*(f-k) for j in range(2)]
                    a=at(i*len(sp)/len(streams))
                    b=at((i+1)*len(sp)/len(streams))
                    shift=.88 if flow=='air' else -.88
                    r[2:8]=[a[0],a[1]+shift,16,b[0],b[1]+shift,16]
            if 'inner_tube' in by:rows.remove(by['inner_tube'])
            rod('amber',(px,py-1),(px,py-travel-1),17,.82,'fuel',0,0,1)
            for s in sp:
                x,y=s[2:4]
                rod('black',(x,y),(x+.1,y),1,s[8]+.42)
    if all(k in by for k in ('body','grip','lever','diaphragm','valve_body','latch_arm')):
        grip,lever,mem,valve,arm=[by[k] for k in ('grip','lever','diaphragm','valve_body','latch_arm')]
        x,y=grip[2:4]
        X,Y=lever[5:7]
        rod('black',(x,y),(X,y+4),1,1.55)
        rod('black',(X,y+4),(X,Y),1,1.55)
        for f in np.linspace(.1,.85,7):
            a=x+(grip[5]-x)*f
            b=y+(grip[6]-y)*f
            rod('black',(a-2,b+1),(a+2,b-1),4,.5)
        mx,my=mem[2:4]
        if design['shot'][0]=='diaphragm':
            for j in range(4):
                rod('cyan',(mx-2+j*2.6,my+4),(mx-2+j*2.6,my+.6),15,.26,'pressure',0,0,1)
        rod('red',(mx-2,my),(mx+6,my),0,7.5)
        rod('black',(mx-2,my),(mx+6,my),6,5.6)
        mem[2:9]=[mx-5,my,13,mx+9,my,13,.95]
        rod('brass',(mx+2,my),(mx+2,arm[3]),12,1,'latch',0,3)
        for r in rows:
            if r[9]=='latch':r[4]=r[7]=13;r[11]=3
            if 'bolt' in r[0]:r[4]=r[7]=10
            if 'spring' in r[0]:
                sx,sy=r[2:4]
                r[2:9]=[sx,sy-3,10,sx,sy+7,10,1]
                for j in range(6):rod('steel',(sx-2,sy+j*1.4),(sx+2,sy+j*1.4+.7),12,.48,'valve',0,-j*.65)
        valve[4]=valve[7]=8
        rod('amber',grip[2:4],grip[5:7],15,1,'fuel',0,0,1)
        rod('amber',grip[5:7],valve[5:7],15,1,'fuel',0,0,1)
    return rows
