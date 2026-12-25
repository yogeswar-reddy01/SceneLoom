#version 330
uniform float t,u,pulse;
uniform int lens;
uniform vec2 size;
out vec4 color;
const vec3 gold=vec3(1.,.48,.075),ice=vec3(.18,.53,1.);
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float hash(vec3 p){
 p=fract(p*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);
}
float noise(vec3 p){
 vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 vec2 b=vec2(0,1);
 return mix(mix(mix(hash(i),hash(i+b.yxx),f.x),mix(hash(i+b.xyx),hash(i+b.yyx),f.x),f.y),
 mix(mix(hash(i+b.xxy),hash(i+b.yxy),f.x),mix(hash(i+b.xyy),hash(i+1.),f.x),f.y),f.z);
}
float fb(vec3 p){
 return noise(p)*.53+noise(p*2.1)*.26+noise(p*4.3)*.13+noise(p*9.)*.08;
}
// COSMOS
vec3 turn(vec3 p){
 p.xy=rot(.38+.25*sin(t))*p.xy;
 p.yz=rot(.62+.46*sin(t*.85))*p.yz;
 p.xz=rot(.28*sin(t*.62))*p.xz;return p;
}
float box(vec3 p,vec3 b){
 vec3 q=abs(p)-b;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.);
}
float field(vec3 p){
 vec3 q=turn(p);
 #if defined(volcano)
 return max(max(length(p.xz)-.42+.54*p.y,.19-length(p.xz)),abs(p.y+.22)-.68)+.07*noise(p*8.);
 #elif defined(charge)||defined(ion)
 p.xy=rot(.35*sin(t*3.))*p.xy;
 float l=length(vec3(p.x,abs(p.y)-.51,p.z))-.31;
 return min(l,length(vec2(length(q.xz)-.88,q.y))-.015);
 #elif defined(pendant)
 q=p;q.xy=rot(.19*sin(t*2.))*p.xy;q.xz=rot(.62*sin(t*2.3))*q.xz;
 float r=length(q.xy);
 float a=atan(q.y,q.x);
 float starD=(r-.45-.18*sin(5.*a))*0.41;
 float gem=abs(q.z)*.72+r*.44-.28-.085*sin(5.*a);
 float chain=length(vec2(abs(q.x)-.55*(q.y-.71),q.z))-.037;
 return min(min(max(starD,gem),length(vec2(r-.75,q.z))-.045),max(chain,.73-q.y));
 #elif defined(crystal)
 q=p;q.xz=rot(t*.52)*p.xz;
 float d=2.;
 for(int i=-3;i<4;i++){
 float f=float(i);vec3 v=q+vec3(0.,.62,0.);
 v.xy=rot(f*.28)*v.xy;v.x-=.062*f;
 float h=(1.5-.175*abs(f))*smoothstep(.04*abs(f),.71+.07*abs(f),u);
 float r=max(abs(v.x),.5*abs(v.x)+.866*abs(v.z));
 d=min(d,max(max(r-.147,-v.y),v.y+r*1.61-h)*.52);
 }
 return d;
 #elif defined(relic)
 return box(q,vec3(.63,.24,.47))-.075;
 #elif defined(battery)
 return min(max(length(q.xz)-.45,abs(q.y)-.69)-.04,max(length(q.xz)-.15,abs(q.y-.75)-.09));
 #elif defined(rain)||defined(lightning)
 float d=min(length(p-vec3(0.,.46,0.))-.52,length(vec3(abs(p.x)-.51,p.y-.35,p.z))-.32);
 return d+.13*noise(p*5.+t*.5);
 #elif defined(dna)
 q=p;q.xz=rot(6.*q.y+t*3.)*p.xz;
 return max(abs(p.y)-.91,min(length(vec2(abs(q.x)-.47,q.z))-.095,box(vec3(q.x,mod(q.y,.16)-.08,q.z),vec3(.47,.023,.023))))*.28;
 #elif defined(forge)
 q=p;
 q.yz=rot(.72)*p.yz;
 float fall=length(vec2(p.x-.72-.05*sin(t*6.+p.y*5.),p.z))-.061;
 float streamD=max(fall,max(-p.y,p.y-2.5+smoothstep(.57,.88,u)*3.));
 float ringD=max(length(vec2(length(q.xz)-.72,q.y))-.122,abs(atan(q.z,q.x))-3.2*smoothstep(.08,.91,u));
 return min(streamD,ringD);
 #elif defined(band)||defined(ancient)
 vec2 a=abs(vec2(length(q.xz)-.75,q.y))-vec2(.06,.102);
 float d=length(max(a,0.))+min(max(a.x,a.y),0.)-.065;
 #ifdef ancient
 return min(d,length(p)-.54*smoothstep(.12,.68,u));
 #else
 return min(d,(abs(q.x)+abs(q.z-.89)+abs(q.y)*.68-.23)*.68);
 #endif
 #elif defined(mine)
 q=p;
 q.yz=rot(-.96)*p.yz;
 q.xz=rot(u*.32)*q.xz;
 float r=length(q.xz);
 return max(max(r-.91,abs(q.y)-.56),.47+floor(q.y*6.)*.11-r)+.026*noise(q*12.);
 #elif defined(catcher)||defined(decay)
 float d=3.;
 for(int i=0;i<13;i++){
 float a=float(i)*2.4;
 float h=float(i)/6.-1.;
 vec3 center=vec3(cos(a)*sqrt(max(0.,1.-h*h)),h,sin(a)*sqrt(max(0.,1.-h*h)))*.33;
 if(i>8)center*=1.+3.*(1.-smoothstep(float(i-9)*.18,float(i-9)*.18+.37,u));
 d=min(d,length(q-center)-.194);
 }
 return d;
 #elif defined(magma)
 float crack=abs(q.x+.24*sin(q.y*4.)+.095*sin(q.y*14.+q.z*3.));
 return max(box(q,vec3(.69,.74,.43)),.075-crack)+.06*noise(q*9.);
 #elif defined(ring)
 vec2 a=abs(vec2(length(q.xz)-.785,q.y))-vec2(.053,.132);
 return length(max(a,0.))+min(max(a.x,a.y),0.)-.065;
 #elif defined(ore) || defined(vein)
 return max(max(abs(q.x)+abs(q.z)*.33,abs(q.y)+abs(q.x)*.42),abs(q.z)+abs(q.y)*.36)-.77+.125*noise(q*6.);
 #elif defined(stars) || defined(merge)
 p.xy=rot(t*2.+u*u*3.)*p.xy;
 float gap=.58;
 #ifdef merge
 gap*=1.-smoothstep(.25,.93,u);
 #endif
 return length(vec3(abs(p.x)-gap,p.yz))-.335;
 #elif defined(atom) || defined(capture)
 float d=length(p)-.39;
 for(int i=0;i<3;i++){
   q.yz=rot(1.0472)*q.yz;
   d=min(d,length(vec2(length(q.xy)-.84,q.z))-.009);
   vec3 a=vec3(cos(t*3.+float(i)),sin(t*3.+float(i)),0.)*.84;
   #ifdef capture
   a*=1.-.56*smoothstep(.1,.8,u);
   #endif
   d=min(d,length(q-a)-.09);
 }
 return d;
 #elif defined(disk) || defined(dust)
 return length(p)-.24;
 #elif defined(blast)
 return length(p)-(.21+.42*u);
 #elif defined(planet)
 return length(p)-(.48+.3*u);
 #elif defined(cube)
 return box(q,vec3(.575))-.055;
 #elif defined(gear)
 float r=length(q.xy);
 return max(max(r-.75-.105*smoothstep(-.15,.15,cos(14.*atan(q.y,q.x))),.32-r),abs(q.z)-.135)-.028;
 #elif defined(cell)
 return length(q)-.73-.09*noise(q*5.+t);
 #elif defined(coin)
 return max(length(q.xz)-.79,abs(q.y)-.105)-.026;
 #else
 return length(q)-.74;
 #endif
}
vec3 render(vec2 uv){
 vec3 tint=gold;
 #if defined(stars)||defined(star)||defined(merge)||defined(cell)
 tint=ice;
 #endif
 vec3 bg=vec3(.025,.032,.055)+vec3(.085,.10,.13)*exp(-2.*length(uv-vec2(-.34,.6)));
 bg+=tint*.14*exp(-2.*dot(uv,uv));
 float zoom=1.12-.13*u-.10*exp(-u*15.)-.012*pulse;
 vec3 ro=vec3(0,0,3.6),rd=normalize(vec3(uv*zoom,-3.6));
 float dist=2.23,nearD=2.;
 for(int j=0;j<68;j++){
   float h=field(ro+rd*dist);nearD=min(nearD,h);
   if(h<.0013||dist>5.)break;
   dist+=h*.85;
 }
 vec3 c=bg;
 if(nearD<.0013){
   vec3 p=ro+rd*dist;vec2 e=vec2(.002,0.);
   vec3 n=normalize(vec3(field(p+e.xyy)-field(p-e.xyy),field(p+e.yxy)-field(p-e.yxy),field(p+e.yyx)-field(p-e.yyx)));
   vec3 q=turn(p);
   vec3 r=reflect(rd,n);r.xz=rot(.5*sin(t))*r.xz;
   float edge=pow(1.-clamp(dot(n,-rd),0.,1.),2.);
   float soft=pow(max(0.,dot(n,normalize(vec3(-.6,.8,.45)))),2.);
   float spec=2.*smoothstep(.91,.97,abs(r.x)) + 1.6*smoothstep(.7,.76,r.y)*(1.-smoothstep(.91,.94,r.y))
       + .95*exp(-abs(r.y+.45)*12.)+2.*exp(-abs(r.x+.45)*45.);
   c=tint*(.18+.52*soft+edge+spec)+vec3(1.,.83,.52)*max(0.,spec-1.1);
   #if defined(volcano)
   c=vec3(.38,.29,.25)*(.24+soft+edge)*fb(p*13.)+gold*exp(-abs(p.y-.43)*9.);
   #elif defined(charge)||defined(ion)
   c=mix(ice,vec3(1.,.23,.05),step(.0,p.y))*(.33+edge+soft+spec*.42);
   #if defined(charge)
   if(abs(p.z)>.21&&abs(p.x)<.19&&abs(abs(p.y)-.52)<.14){
     if(abs(abs(p.y)-.52)<.025||(p.y>0.&&abs(p.x)<.025))c=vec3(2.);
   }
   #endif
   #elif defined(mine)
   c=vec3(.42,.34,.29)*(.27+soft+edge)*fb(q*12.)+gold*pow(noise(q*11.),7.)*3.;
   #elif defined(crystal)
   c+=gold*exp(-abs(p.y+1.-u*2.)*9.)*1.6;
   #elif defined(battery)
   if(abs(q.y)<.64)c=mix(vec3(.1,.12,.17),vec3(.2,1.,.47),step(q.y,u*1.3-.65))*(.6+edge+spec*.53);
   #elif defined(rain)||defined(lightning)
   c=ice*(.24+soft+edge+fb(p*8.+t)*.48);
   #elif defined(magma)
   float fissure=abs(q.x+.24*sin(q.y*4.)+.095*sin(q.y*14.+q.z*3.));
   float m=exp(-max(0.,fissure-.1)*14.)*smoothstep(-.25,.02,2.2*u-1.-q.y);
   c=vec3(.32,.34,.44)*(.25+soft+edge)*fb(q*18.)+m*gold*(1.+2.4*noise(q*9.-vec3(0.,t*4.,0.)));
   #ifdef magma
   c+=vec3(1.,.14,.016)*m*1.6;
   #else
   c+=gold*pow(noise(q*21.),8.)*5.*u;
   #endif
   #elif defined(catcher)||defined(decay)
   vec3 mat=mix(ice,vec3(1.,.17,.055),step(.5,noise(q*3.)));
   #ifdef decay
   mat=mix(mat,gold,smoothstep(.60,.73,u));
   #endif
   c=mat*(.38+soft+edge+spec*.42);
   #elif defined(forge)
   c+=vec3(1.,.2,.01)*(1.-u)*2.;
   #elif defined(band)
   if(q.z>.88)c=ice*(.48+edge+spec)+.4;
   #endif
   #if defined(ore)||defined(vein)
   float s=fb(q*4.);
   float v=abs(q.x+.55*q.y+.76*(s-.5)+.12*sin(q.y*9.));
   float mask=exp(-v*27.);
   #ifdef vein
   mask*=smoothstep(-.95,.0,2.2*u-1.-q.y);
   #endif
   c=vec3(.28,.31,.38)*(.2+soft+edge)*s*(.4+noise(q*97.))+gold*mask*(1.8+spec+1.5*noise(q*47.));
   #elif defined(planet)||defined(world)||defined(ancient)
   #ifdef ancient
   if(length(p)<.58){
   #endif
   float a=fb(q*4.);
   c=mix(vec3(.025,.23,.48),vec3(.36,.55,.31),smoothstep(.48,.52,a));
   c=(c+smoothstep(.61,.74,fb(q*10.+t*.15)))*(.17+soft*1.4)+ice*edge*1.7;
   #ifdef ancient
   }
   #endif
   #elif defined(star)||defined(stars)||defined(merge)||defined(blast)||defined(disk)||defined(dust)
   float f=fb(q*9.+t*.55);
   c=tint*(.25+3.*f*f+edge*2.)+vec3(.9)*smoothstep(.48,.72,f);
   #elif defined(atom)||defined(capture)
   if(length(p)<.40)c=mix(ice,gold,smoothstep(.3,.8,u))*(.3+soft+edge+fb(q*16.+t));
   else c+=tint*.72;
   #elif defined(cell)
   c=ice*(fb(q*12.+t)+edge+spec*.2);
   #endif
 }else c+=tint*(.34*exp(-nearD*17.)+.13*exp(-nearD*4.));
 #if defined(giant)||defined(collapse)||defined(pulsar)||defined(binary)||defined(spiral)||defined(nova)||defined(stream)||defined(ejecta)||defined(accrete)||defined(nebula)
 c=galaxies(uv);
 #endif
 for(int j=1;j<4;j++){
   float k=float(j);
   vec2 a=uv*(10.+k*5.)+vec2(t*.32,k*t*.65);
   float h=hash(vec3(floor(a),k));
   if(h>.91)c+=mix(tint,vec3(1),h*.5)*exp(-length(fract(a)-.5)*34.)*(.5+.49*sin(t*3.+h*200.));
 }
 #if defined(disk)||defined(dust)||defined(blast)||defined(merge)||defined(planet)
 vec2 a=rot(-.32)*uv;a.y*=2.65;
 float r=length(a),ang=atan(a.y,a.x);
 float speed=t*1.6;
 #ifdef blast
 r-=u*1.35;
 #endif
 float m=fb(vec3(cos(ang+speed+r*4.)*5.,sin(ang+speed+r*4.)*5.,r*25.));
 float stream=exp(-abs(r-.58)*3.)*pow(m,3.)*6.;
 #ifdef planet
 stream*=1.-u;
 #endif
 if(a.y<0.||nearD>.0013)c+=gold*stream;
 #endif
 #ifdef merge
 c+=vec3(1.,.89,.64)*smoothstep(.83,1.,u)*exp(-abs(uv.y)*5.);
 #endif
 #ifdef world
 vec2 a=rot(.4)*uv;a.y*=2.4;
 float rad=length(a);
 float dust=noise(vec3(atan(a.y,a.x)*11.+t*5.,rad*36.,t));
 if(a.y<0.||nearD>.0013)c+=gold*exp(-abs(rad-1.4+.94*u)*8.)*dust*(1.-u)*2.;
 #endif
 #ifdef decay
 float r=length(uv);
 float a=atan(uv.y,uv.x);
 c+=gold*(.25+noise(vec3(a*29.,r*5.-t*3.,t)))*exp(-abs(r-.34-.75*u)*13.);
 c+=gold*exp(-abs(u-.68)*25.)*exp(-abs(uv.y)*6.);
 #endif
 #ifdef mine
 c+=gold*exp(-abs(uv.y-1.+u*2.)*28.)*exp(-abs(uv.x)*2.);
 #endif
 #ifdef lightning
 if(uv.y<.2){
 float x=uv.x+.21*sin(7.*uv.y)+.14*noise(vec3(uv.y*37.,floor(t*5.),1.));
 c+=ice*(exp(-abs(x)*70.)*4.+exp(-abs(x)*11.))*(.6+.45*sin(t*14.));
 }
 #endif
 #if defined(arc)||defined(discharge)||defined(thunder)||defined(heat)
 c=bg;
 vec2 w=uv;
 #ifdef arc
 w=rot(.63)*uv;
 #endif
 #ifdef discharge
 w=rot(-1.35)*uv;
 #endif
 float h=floor(t*4.);
 float bolt=w.x+.16*sin(5.*w.y)+.17*(noise(vec3(w.y*18.,h,2.))-.5)+.09*noise(vec3(w.y*52.,h,1.));
 vec3 glow=ice;
 #ifdef heat
 glow=vec3(1.,.28,.045);
 bolt+=.04*sin(w.y*13.+t*4.);
 c+=glow*fb(vec3(uv*5.,t))*exp(-abs(bolt)*3.);
 #endif
 float env=1.-smoothstep(.68,1.03,abs(w.y));
 c+=env*(glow*.6*exp(-abs(bolt)*7.)+vec3(.93,.97,1.)*2.1*exp(-abs(bolt)*91.));
 for(int i=1;i<=5;i++){
 float k=float(i);
 float z=w.y-.17*k+.41;
 float branch=bolt+sin(k*7.)*z;
 c+=glow*exp(-abs(branch)*97.-abs(z)*4.)*step(z,0.)*env;
 }
 #ifdef thunder
 float r=length(uv);
 c+=mix(ice,gold,u)*pow(.5+.5*cos(r*35.-t*9.),12.)*smoothstep(.0,.3,r)*exp(-r*.67);
 #endif
 #endif
 #ifdef volcano
 c+=gold*exp(-length(uv-vec2(0.,.41))*4.);
 if(uv.y>.4)c+=ice*exp(-abs(uv.x+.12*sin(uv.y*14.+floor(t*4.)))*53.)*1.6;
 #endif
 #if defined(ion)||defined(charge)
 for(int j=1;j<16;j++){
 float k=float(j);
 vec2 o=vec2(sin(k*3.+t)*.76,fract(u*2.+k*.17)*1.4-.7);
 c+=mix(ice,gold,step(0.,o.y))*exp(-length(uv-o)*56.)*1.6;
 }
 #endif
 #ifdef rain
 if(uv.y<.18){vec2 z=uv*vec2(13.,4.)+vec2(0.,t*6.);z.y+=hash(vec3(floor(z.x),1.,2.))*4.;c+=ice*exp(-length((fract(z)-.5)*vec2(22.,7.)));}
 #endif
 return c;
}
void main(){
 vec2 uv=(gl_FragCoord.xy-.5*size)/size.x*2.18;
 uv.y-=.17;
 float drift=smoothstep(.04,.96,u);
 if(lens==1)uv*=.89-.22*drift;
 else if(lens==2){uv.x+=.18*(drift-.5);uv*=.96;}
 else if(lens==3)uv*=.78+.25*drift;
 else if(lens==4)uv*=1.12-.21*drift;
 else uv*=1.08-.12*drift;
 uv*=1.-.012*pulse;
 vec3 c;
 if(uv.y< -1.){
   float d=-uv.y-1.;
   c=render(vec2(uv.x+(.005+d*.03)*sin(uv.y*600.),-2.-uv.y))*.32*exp(-2.8*d)
     +vec3(.038,.044,.065)+gold*.12*exp(-abs(uv.x)*3.-d*5.);
 }else c=render(uv);
 c*=1.-.13*dot(uv,uv);
 color=vec4(1.-exp(-c*1.48),1.);
}
