// Live scale model (made in Blender) and flies the camera as the page scrolls.
import * as THREE from './three.module.min.js';
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),ss=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)},mix=(a,b,t)=>a+(b-a)*t,R=Math.PI/180;
export async function makeTown(canvas,{onPins}){
const small=innerWidth<800;
const gl=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'high-performance'});
gl.shadowMap.enabled=true;gl.shadowMap.type=THREE.PCFSoftShadowMap;gl.setClearColor(0,0);
let dpr=Math.min(devicePixelRatio||1,small?1.75:2);
const {meta,b64}=await import('./towndata.js');const bs=atob(b64),u8=new Uint8Array(bs.length);for(let i=0;i<bs.length;i++)u8[i]=bs.charCodeAt(i);const buf=u8.buffer;
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(24,1,1,400),island=new THREE.Group();scene.add(island);
scene.add(new THREE.HemisphereLight('#eaf2fa','#5d7286',1.55));
const sun=new THREE.DirectionalLight('#ffedd2',2.9);sun.position.set(-27,20,16);sun.castShadow=true;sun.shadow.mapSize.setScalar(small?1024:2048);sun.shadow.radius=3;sun.shadow.bias=-.0006;sun.shadow.normalBias=.03;
Object.assign(sun.shadow.camera,{left:-21,right:21,top:17,bottom:-17,near:5,far:80});scene.add(sun);
const pal='#eceff1 #b9c4ce #dde3e8 #f5f6f7 #ffffff #2c4056 #ccd4da #22364a #7d868c #8fa59b #a9b8ac #e2e7ea #e6eaec #a3b2bf #dfe5e8 #d3dadf #8598ab #e4e8ea #dde3e7 #b3c0cb #c4cdd5 #4d6379 #1c3650 #f1f3f4'.split(' ').map(h=>new THREE.Color(h));
const mats=[];const mat=()=>{const u={value:0},m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.62,metalness:0});m.onBeforeCompile=s=>{s.uniforms.uD=u;s.fragmentShader='uniform float uD;\n'+s.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\nfloat lu=dot(diffuseColor.rgb,vec3(.3,.5,.2));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.80,.43,.105)*(.34+.92*lu),uD);')};m.u=u;return m};
const mesh=d=>{const g=new THREE.BufferGeometry(),p=new Int16Array(buf,d.o,d.v*4),n=new Int8Array(buf,d.o+d.v*8,d.v*4),c=new Uint8Array(buf,d.o+d.v*8,d.v*4),P=new Float32Array(d.v*3),N=new Float32Array(d.v*3),C=new Float32Array(d.v*3);
for(let i=0;i<d.v;i++){for(let k=0;k<3;k++){P[i*3+k]=p[i*4+k]/1000;N[i*3+k]=n[i*4+k]/127}const q=pal[c[i*4+3]];C[i*3]=q.r;C[i*3+1]=q.g;C[i*3+2]=q.b}
g.setAttribute('position',new THREE.BufferAttribute(P,3));g.setAttribute('normal',new THREE.BufferAttribute(N,3));g.setAttribute('color',new THREE.BufferAttribute(C,3));g.setIndex(new THREE.BufferAttribute(new Uint16Array(buf.slice(d.o+d.v*12,d.o+d.v*12+d.i*2)),1));
const m=new THREE.Mesh(g,mat());m.castShadow=m.receiveShadow=true;return m};
const by=Object.fromEntries(meta.m.map(d=>[d.n,d])),lots=[];
island.add(mesh(by.base));
for(let i=0;i<16;i++){const m=mesh(by['lot'+i]);m.position.set(...by['lot'+i].p);m.scale.setScalar(.001);island.add(m);lots.push({m,x:m.position.x,z:m.position.z,s:0,v:0,d:0,at:.15+Math.hypot(m.position.x+4,m.position.z-6)*.045,sold:meta.sold.includes(i)})}
// vans drive loops along the streets
const loops=[[-6.6,6.6,-5.85,6.55,.055],[-6.6,0,.35,6.55,.09],[0,6.6,-5.85,.35,.085],[-6.6,6.6,.35,6.55,.06]];
const vans=loops.map((L,i)=>{const g=mesh(by['van'+i]);island.add(g);return{g,L,t:i*.27,dir:i%2?1:-1,a:null}});
const drive=(v,dt)=>{const o=.24*v.dir,[a,b,c,d,sp]=v.L,x0=a+o,x1=b-o,z0=c+o,z1=d-o,w=x1-x0,h=z1-z0,per=2*(w+h);v.t=((v.t+v.dir*dt*sp*15/per)%1+1)%1;let s=v.t*per,x,z,ang;
if(s<w){x=x0+s;z=z1;ang=0}else if((s-=w)<h){x=x1;z=z1-s;ang=90}else if((s-=h)<w){x=x1-s;z=z0;ang=180}else{s-=w;x=x0;z=z0+s;ang=270}
if(v.dir<0){ang+=180}ang*=R;if(v.a==null)v.a=ang;let df=((ang-v.a+Math.PI)%(2*Math.PI)+2*Math.PI)%(2*Math.PI)-Math.PI;v.a+=df*Math.min(1,dt*7);v.g.position.set(x,0,z);v.g.rotation.y=v.a};
// scan sheet, soft shadow
const sheet=new THREE.Mesh(new THREE.PlaneGeometry(30,9),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,uniforms:{o:{value:0}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 u;uniform float o;void main(){float e=smoothstep(0.,.06,u.x)*smoothstep(1.,.94,u.x);float a=pow(1.-u.y,1.7)*.75+smoothstep(.03,.0,u.y);gl_FragColor=vec4(.78,.9,1.,a*e*o);}'}));sheet.rotation.y=Math.PI/2;sheet.position.y=4.5;island.add(sheet);
const cv=document.createElement('canvas');cv.width=cv.height=128;const cx=cv.getContext('2d'),gr=cx.createRadialGradient(64,64,8,64,64,64);gr.addColorStop(0,'rgba(2,8,16,.5)');gr.addColorStop(1,'rgba(2,8,16,0)');cx.fillStyle=gr;cx.fillRect(0,0,128,128);
const sh=new THREE.Mesh(new THREE.PlaneGeometry(46,42),new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(cv),transparent:true,depthWrite:false}));sh.rotation.x=-Math.PI/2;sh.position.y=-6;scene.add(sh);
// camera stops: target, turn, height angle, radius to fit, screen shift (wide / phone)
const K=[{p:0,t:[.5,1.6,0],a:-24,e:23,r:12.4,rs:9.2,w:[0,-.33],s:[0,-.24]},{p:.15,t:[.5,1.6,0],a:-22,e:24,r:12.6,rs:9.6,w:[0,-.33],s:[0,-.24]},
{p:.32,t:[0,.4,0],a:-34,e:46,r:17.4,rs:18,w:[.18,-.02],s:[0,-.13]},{p:.46,t:[0,.4,0],a:-20,e:50,r:17.2,rs:18,w:[.18,-.02],s:[0,-.13]},{p:.72,t:[0,.4,0],a:14,e:48,r:17,rs:18,w:[.18,-.02],s:[0,.02]},
{p:.86,t:[3.3,1.5,9.3],a:-30,e:13,r:3.7,rs:4.1,w:[.2,-.06],s:[0,-.17]},{p:1,t:[3.3,1.5,9.3],a:-14,e:15,r:3.5,rs:3.9,w:[.2,-.06],s:[0,-.17]}];
let want=0,p=0,mx=0,my=0,cxm=0,cym=0,W=0,H=0,run=false,last=0,t0=0,slow=0,raf=0;const v3=new THREE.Vector3();
const size=()=>{W=canvas.clientWidth;H=canvas.clientHeight;gl.setPixelRatio(dpr);gl.setSize(W,H,false);cam.aspect=W/H};
const place=()=>{let i=0;while(i<K.length-2&&p>K[i+1].p)i++;const A=K[i],B=K[i+1],t=ss(A.p,B.p,p),ph=W<800,q=k=>mix(A[k],B[k],t),sa=ph?A.s:A.w,sb=ph?B.s:B.w,r=ph?q('rs'):q('r'),a=(q('a')+cxm*4+Math.sin(last*.00025)*1.6)*R,e=(q('e')-cym*2.5)*R,f=Math.tan(cam.fov*R/2),D=r/f/Math.min(1,cam.aspect*(ph?1:.78));
v3.set(mix(A.t[0],B.t[0],t),mix(A.t[1],B.t[1],t),mix(A.t[2],B.t[2],t));cam.position.set(v3.x+Math.sin(a)*Math.cos(e)*D,v3.y+Math.sin(e)*D,v3.z+Math.cos(a)*Math.cos(e)*D);cam.lookAt(v3);cam.far=D+90;cam.near=Math.max(1,D-60);
cam.setViewOffset(W,H,-mix(sa[0],sb[0],t)*W,mix(sa[1],sb[1],t)*H,W,H)};
const step=now=>{if(!run)return;raf=requestAnimationFrame(step);const dt=Math.min(.05,(now-last)/1000||.016);if(last&&now-last>34&&now-last<400)slow++;else slow=Math.max(0,slow-.5);if(slow>40&&dpr>1){dpr=Math.max(1,dpr*.75);slow=0;size()}last=now;tick(dt)};
let age=0;
const tick=dt=>{age+=dt;const k=1-Math.exp(-dt*7);p+=(want-p)*k;cxm+=(mx-cxm)*(1-Math.exp(-dt*3));cym+=(my-cym)*(1-Math.exp(-dt*3));
const s=clamp((p-.47)/.15),sx=mix(-15,15,s);sheet.position.x=sx;sheet.material.uniforms.o.value=Math.sin(Math.PI*s)*.95;sheet.visible=s>0&&s<1;
for(const l of lots){if(age>l.at){const n=2,h=dt/n;for(let i=0;i<n;i++){l.v+=((1-l.s)*60-l.v*15.5)*h;l.s+=l.v*h}}l.m.scale.set(mix(.6,1,clamp(l.s)),Math.max(.001,l.s),mix(.6,1,clamp(l.s)));const d=l.sold&&sx>l.x+.6&&s>0?1:0;l.d+=(d-l.d)*(1-Math.exp(-dt*6));l.m.material.u.value=l.d}
for(const v of vans)drive(v,dt);
place();cam.updateProjectionMatrix();gl.render(scene,cam);
onPins(meta.sold.map(i=>{v3.set(lots[i].x,[2,8].includes(i)?4.2:i==11?4.1:3.1,lots[i].z).project(cam);return[(v3.x+1)/2*W,(1-v3.y)/2*H,lots[i].d]}),p)};
size();addEventListener('resize',()=>{size();if(!run)tick(0)});
if(matchMedia('(hover:hover)').matches)addEventListener('pointermove',e=>{mx=e.clientX/innerWidth*2-1;my=e.clientY/innerHeight*2-1},{passive:true});
canvas.addEventListener('webglcontextlost',e=>e.preventDefault());
return{set:x=>{want=clamp(x)},jump:x=>{want=p=clamp(x)},play:on=>{if(on&&!run){run=true;last=0;raf=requestAnimationFrame(step)}else if(!on){run=false;cancelAnimationFrame(raf)}},tick}}
