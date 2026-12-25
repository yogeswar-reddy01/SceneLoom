// Volumetric-looking accretion bands around a white-hot stellar core.
vec3 plasma(vec2 q,float rad,float phase,vec3 hue){
 q/=rad;
 float d=length(q),a=atan(q.y,q.x);
 vec2 v=rot(phase)*q;v.y*=3.8;
 float r=length(v),b=atan(v.y,v.x)+r*2.6-t*3.;
 float strands=noise(vec3(cos(b)*4.,sin(b)*4.,r*15.));
 float bandEnergy=exp(-abs(r-1.48)*1.75)*(.24+strands*strands*2.)*(.74+.26*sin(60.*r+4.*strands));
 vec3 col=hue*(.68*exp(-d*.85)+bandEnergy*1.72);
 float lens=abs(d-1.15-.045*sin(a*4.+t*4.));
 col+=hue*.85*exp(-lens*17.);
 float surf=fb(vec3(q*4.,t*1.5));
 col+=hue*(.56+surf)*exp(-abs(d-1.)*4.);
 col+=vec3(1.,.94,.83)*(1.-smoothstep(.55,1.02,d))*(1.85+surf*2.);
 col+=hue*.72*exp(-abs(v.x)*18.-abs(v.y)*.11);
 return col;
}
vec3 burst(vec2 q,float radius){
 float d=length(q),a=atan(q.y,q.x);
 float k=hash(vec3(floor(a*64.),2.,5.));
 return gold*(.4+1.8*k)*exp(-abs(d-radius*(.6+.7*k))*14.)+vec3(1.,.62,.31)*exp(-abs(d-radius)*45.);
}
vec3 galaxies(vec2 q){
 vec3 c=vec3(.026,.029,.049);
 #if defined(giant)
 c+=plasma(q,.69+.12*u,.25,vec3(1.,.21,.024))*.54;
 if(length(q)<.78)c*=.27+fb(vec3(q*9.,t))*.77;
 #elif defined(collapse)
 float x=smoothstep(.12,.69,u);
 c+=plasma(q,.82-.63*x,.3,gold)+burst(q,.28+max(0.,u-.46)*3.);
 c+=vec3(1.,.73,.38)*exp(-abs(u-.58)*31.);
 #elif defined(pulsar)
 c+=plasma(q,.32,.48+.26*sin(4.*t),vec3(.35,.68,1.));
 vec2 a=rot(.48+.26*sin(4.*t))*q;
 c+=ice*exp(-abs(a.x)*55.)*(1.+sin(a.y*14.-t*16.));
 #elif defined(binary)||defined(spiral)||defined(nova)
 float gap=.59,ang=1.85*t,rad=.223;
 #ifdef spiral
 q=rot(-.45)*q;q.y*=1.68;
 gap=.78-.53*u;ang=4.*u+11.*u*u;rad=.18;
 float l=length(q);
 c+=ice*pow(.5+.5*sin(47.*l-15.*t),9.)*exp(-abs(l-gap)*2.5)*.38;
 #endif
 #ifdef nova
 gap=.32*(1.-smoothstep(.08,.48,u));ang=u*12.;rad=.195;
 #endif
 vec2 pos=gap*vec2(cos(ang),sin(ang));
 c+=plasma(q-pos,rad,.36,ice)+plasma(q+pos,rad,-.31,gold);
 vec2 w=rot(ang)*q;
 float a=atan(w.y,w.x)+length(w)*5.;
 c+=mix(ice,gold,.5+.5*cos(a))*pow(abs(cos(a)),16.)*exp(-abs(length(w)-gap)*3.)*.53;
 #ifdef nova
 float x=max(0.,u-.46);
 c+=burst(q,x*4.)*smoothstep(0.,.09,x)+vec3(1.,.83,.64)*4.*exp(-abs(u-.49)*24.);
 c+=gold*exp(-abs(q.y)*18.)*smoothstep(.46,.51,u)*2.;
 #endif
 #elif defined(nebula)
 vec2 v=rot(-.48)*q;v.y*=2.1;
 float d=length(v),a=atan(v.y,v.x)+d*3.8-t;
 float f=fb(vec3(vec2(sin(a),cos(a))*3.,d*8.-u));
 c+=mix(ice,gold,f)*pow(f,3.)*6.*(.67+.33*sin(a*3.))*exp(-d*.56)+plasma(q,.14,-.48,gold);
 #elif defined(stream)||defined(ejecta)||defined(accrete)
 for(int i=1;i<=54;i++){
 float id=float(i),h=hash(vec3(id,7.,2.)),k=hash(vec3(id,1.,3.));
 float a=id*2.4+.32*t;
 float depth=fract(k+u*.93);
 vec2 p=vec2(cos(a),sin(a))*(.16+h)*(.4+depth*1.56);
 vec3 hue=ice;
 #ifdef stream
 p=vec2(-1.44+depth*2.88,.47*sin(5.*depth+t)+.68*(h-.5));hue=gold;
 #endif
 #ifdef accrete
 p*=1.-u;hue=mix(gold,vec3(.52,.38,.26),h);
 #endif
 float r=.016+.071*depth*depth;
 float l=length(q-p)/r;
 c+=hue*(.34*exp(-l*.62)+(1.-smoothstep(.75,1.,l))*(.46+1.38*exp(-length(q-p+vec2(.32,-.35)*r)*2./r)));
 }
 #endif
 return c;
}

