#version 330
uniform vec2 size;
uniform float clock;
uniform sampler2D backdrop;
uniform bool hasPhoto;
uniform vec3 cam;
uniform float turn;
uniform vec4 part[300];
uniform int count;
out vec4 color;
float sq(float x){return x*x;}
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711,.005837))));}
void main(){
 vec2 uv=(gl_FragCoord.xy-.5*size)/size.x;
 vec2 p=uv*cam.z+cam.xy;
 vec3 col=mix(vec3(.016,.026,.045),vec3(.12,.17,.22),exp(-3.*dot(uv,uv)));
 if(hasPhoto)col=texture(backdrop,gl_FragCoord.xy/size).rgb*.72;
 float high=-1000.,ao=0.;vec3 glow=vec3(0);
 for(int i=0;i<count;i++){
    vec4 first=part[3*i],last=part[3*i+1],paint=part[3*i+2];
    vec3 a=first.xyz,b=last.xyz;
    a.x+=turn*a.z;b.x+=turn*b.z;
    vec2 v=b.xy-a.xy;
    float r=first.w;
    float h=clamp(dot(p-a.xy,v)/max(dot(v,v),.0001),0.,1.);
    vec3 c=mix(a,b,h);
    vec2 q=p-c.xy;
    float d2=dot(q,q);
    float fl=last.w;
    if(fl<0. && h>0. && h<1. && q.y<.38*sin(clock*4.+p.x*.7) && p.y>min(a.y,b.y)-40.){
        col=mix(col,vec3(.92,.37,.02)*exp(q.y*.056),.76);
        col+=vec3(.42,.24,.04)*pow(.5+.5*sin(p.x*1.6+q.y*.3+clock*3.),6.)*.4;
        if(q.y<-.3)continue;
    }
    if(d2>r*r*6.25)continue;
    float depth=c.z+sqrt(max(0.,r*r-d2));
    if(fl>0.){
        float spark=pow(.5+.5*cos(length(v)*h*1.2-clock*17.+q.x*.6),6.);
        glow+=paint.rgb*exp(-d2/(r*r*2.))*.2*fl;
        if(d2<r*r && depth>high-1.){
            col=paint.rgb*(.82+.6*spark)+vec3(.7)*spark+.24*(1.-d2/(r*r));
            high=depth;
        }
        continue;
    }
    if(d2>=r*r || depth<high){
        if(c.z>high)col*=1.-.48*exp(-max(0.,sqrt(d2)-r)*1.25);
        continue;
    }
    high=depth;
    vec3 n=normalize(vec3(q,sqrt(max(.0001,r*r-d2))));
    vec3 l=normalize(vec3(-.45,.8,.65));
    vec3 reflectDir=reflect(vec3(0,0,-1),n);
    float bands=.14+.72*smoothstep(-.1,.28,reflectDir.y)+.9*exp(-sq((reflectDir.y+.48)*8.));
    float spec=pow(max(0.,dot(n,normalize(l+vec3(0,0,1)))),42.);
    float rim=pow(1.-n.z,2.);
    col=paint.rgb*(.35+.55*max(dot(n,l),0.)+bands*paint.w)+vec3(1,.93,.8)*spec*.65;
    col+=mix(vec3(.2,.58,.92),vec3(1,.61,.27),smoothstep(-1.,1.,n.x))*rim;
    col+=.035*hash(vec2(floor(p.y*75.),.1));
 }
 color=vec4(pow(max(vec3(0),col+glow),vec3(.9))+.023*(hash(gl_FragCoord.xy)-.5),1.);
}
