#version 330
uniform vec2 size;
uniform float t,u,pulse;
uniform sampler2D atlas;
uniform sampler2D cafe;
uniform int scene;
out vec4 color;
float hash(vec2 p){return fract(sin(dot(p,vec2(45.17,73.24)))*4275.23);}
float noise(vec2 p){
 vec2 a=floor(p),b=fract(p);b=b*b*(3.-2.*b);
 return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);
}
vec3 photo(vec2 p,int id){
 return texture(atlas,(clamp(p,.016,.984)+vec2(id%3,id/3))/3.).rgb;
}
vec3 atom(vec3 c,vec2 p,float r,vec3 shade){
 vec2 d=p/r;float z=sqrt(max(0.,1.-dot(d,d)));
 float s=max(0.,dot(vec3(d,z),normalize(vec3(-.5,-.6,.55))));
 return mix(c,shade*(.19+.82*s)+pow(s,32.)*.75+.18*pow(1.-z,4.),1.-smoothstep(.98,1.,length(d)));
}
void main(){
 vec2 uv=gl_FragCoord.xy/size;uv.y=1.-uv.y;
 vec2 q=(uv-.5)*vec2(.5625,1.);
 int id=scene;
 if(id==9||id==12)id=7;
 if(id==10||id==11)id=5;
 if(id>=13)id=6;
 vec2 p=q*(.94-.11*u-.006*pulse)+vec2(.5+.03*sin(t*.8),.5);
 if(id==0)p.x+=.065;
 if(id==8)p.x-=.12;
 if(scene==11)p=.5+(p-.5)*(.51-.18*u)+vec2(.22,-.27);
 if(scene==10)p=vec2(.45,.7)+q*.55;
 float f=noise(p*24.+vec2(.4*t,2.*t));
 if(id==0&&abs(p.x-.57)<.036&&p.y>.24&&p.y<.66)p.y+=.027*sin(177.*p.y-t*28.)+.03*f;
 if(id==0&&p.y>.54&&p.y<.88&&abs(p.x-.55)<.127)p.x+=.013*(f-.5);
 if(id==2&&p.y<.55)p+=vec2(.03*sin(9.*p.y+t),.08*fract(t*.27+f*.22))*(1.-smoothstep(.24,.53,p.y));
 if(id==3||id==4){
 float water=smoothstep(id==3?.36:.5,.69,p.y);
 p.y+=water*(.019*sin(38.*p.y+7.*t+p.x*6.)+.042*(f-.5));
 p.x+=water*.03*sin(23.*p.y+t);
 }
 if(id==1)p.x+=.043*sin(t)*smoothstep(.1,.22,.5-length(p-.5));
 if(id==8&&p.y<.41)p.x+=(.08*sin(12.*p.y+2.*t)+.045*f)*smoothstep(.0,.3,.41-p.y);
 if(id==5)p+=.009*(f-.5)*step(p.y,.36);
 vec3 c=photo(p,id);
 if(scene==10){
   float radius=length(q);
   vec2 w=q/(.23+u*.86);
   float fog=noise(w*3.+noise(w*7.+t*.23))*noise(w*5.+f*.29);
   c=mix(vec3(.01,.014,.04),vec3(.21,.43,.73),fog);
   c+=vec3(1.,.56,.24)*exp(-radius*8.)*(1.-u)*2.;
   for(int j=1;j<5;j++){
     vec2 a=w*(12.+float(j)*6.);
     c+=vec3(.9,.86,.78)*exp(-length(fract(a)-.5)*19.)*step(.82,hash(floor(a)));
   }
 }
 if(scene==5){
   for(int j=1;j<7;j++){
     float k=float(j);
     vec2 z=q-vec2(-.57+fract(k*.37+u*.53)*1.14,.29*sin(k*4.-u*.85));
     float r=.014+.008*k;
     float d=length(z)/r+.21*noise(z*92.+k+t*.4);
     vec3 stone=vec3(.53,.39,.27)*noise(z*144.+k)*(.9-z.y/r+z.x/r);
     c=mix(c,stone,1.-smoothstep(.95,1.,d));
   }
 }
 if(id==0){
  float a=abs(p.x-.568-.005*sin(t*19.+p.y*51.));
  c+=vec3(.84,.95,1.)*exp(-a*98.)*step(.25,p.y)*step(p.y,.56)*(.36+.27*sin(t*32.-p.y*97.));
 }
 if(id==2)c+=vec3(1.,.18,.014)*smoothstep(.38,.85,c.r)*(.7+.6*sin(7.*t+45.*p.y));
 if(id==8||id==2){
 vec2 a=p-(id==8?vec2(.27,.39):vec2(.54,.36));
 float steam=exp(-abs(a.x+.06*sin(a.y*13.+t*2.))*8.)*smoothstep(.0,.2,-a.y);
 c=mix(c,vec3(.95),steam*noise(p*10.+vec2(0,t))*.58);
 }
 if(scene>=13){
 int m=scene-13;
 vec2 z=(uv-.5)*vec2(.55,.9)+.5;
 if(m==0)z=(uv-.5)*vec2(.76,.98)+.5;
 z+=(.5-z)*u*.061;
 c=texture(cafe,(z+vec2(m%2,m/2))/2.).rgb;
 if(m==3)c+=vec3(.97,.71,.32)*pow(noise(q*69.+t*.77),26.)*.7;
 if(m==1)c=mix(photo(p,7),c,smoothstep(-.05,.05,u*2.-uv.x+uv.y-.76));
 }
 if((id==6||id==7)&&scene!=16&&scene!=9){
 vec2 x=uv*vec2(10.,12.);
 if(scene==13)x*=1.5;
 float k=hash(vec2(floor(x.x),4.));
 x.y-=t*(.21+k*.71);
 vec2 a=fract(x)-.5;a.x+=.22*sin(floor(x.y)*3.+k*5.);
 a.x*=1.36;
 float radius=.16+.09*sin(k*18.+u*2.);
 float mask=(1.-smoothstep(radius-.02,radius,length(a)))*smoothstep(.02,.35,u);
 if(scene==13&&uv.x>.5)mask=0.;
 c=mix(c,photo(p-a*.18,id)*.78+vec3(.82)*exp(-length(a+vec2(.05,.09))*23.)+.22*pow(length(a)/radius,4.),mask);
 }
 if(id==4){
 for(int i=1;i<4;i++){
 float j=float(i);
 vec2 rain=vec2((uv.x+uv.y*.23)*73.*j,uv.y*8.-t*(11.+j*3.));
 rain.y+=hash(vec2(floor(rain.x),j))*7.;
 c+=vec3(.6,.82,1.)*exp(-length((fract(rain)-.5)*vec2(13.,5.)))*.48;
 }
 }
 if(id==5||id==1){
 for(int j=1;j<4;j++){
 float a=float(j);
 vec2 x=q*(13.+a*5.)/(.75+.28*fract(t*.39+a*.32));
 c+=vec3(1.,.84,.54)*exp(-length(fract(x)-.5)*27.)*step(.82,hash(floor(x)))*.9;
 }
 }
 if(scene==9){
 c*=.21;
 vec2 z=q+vec2(0.,.06);
 float gap=.15+.13*(1.-smoothstep(.13,.76,u));
 z.x=abs(z.x);
 c=atom(c,z,.115,vec3(.94,.13,.06));
 c=atom(c,z-vec2(.79,.613)*gap,.061,vec3(.99));
 }
 // Track approaching vapor, cooling at a boundary and coalescing on contact.
 if(scene==15||scene==16){
   float edge=.67;
   float cool=smoothstep(.05,.78,u);
   c*=.69;
   c+=vec3(.24,.68,1.)*exp(-abs(uv.x-edge)*78.)*.56;
   if(uv.x>edge)c=mix(c,vec3(.11,.39,.58),.23*cool);
   for(int i=0;i<12;i++){
     float a=float(i);
     float h=.23+.069*floor(a/2.);
     float path=scene==15?smoothstep(.05,.9,u):fract(t*.29+hash(vec2(a,7.)));
     vec2 pos=vec2(mix(.06+.23*hash(vec2(a,1.)),edge-.014,path),h+(.05*sin(t*3.+a)+.04*mod(a,2.))*(1.-path));
     vec2 d=(uv-pos)*vec2(.5625,1.);
     float rad=mix(.005,.015,smoothstep(.75,1.,path));
     c+=mix(vec3(1.,.66,.26),vec3(.28,.83,1.),path)*(.82*exp(-length(d)/rad)+.46*exp(-abs(length(d)-rad)*610.));
   }
 }
 c*=1.-smoothstep(.57,.94,uv.y)*.55;
 color=vec4(c,1.);
}
