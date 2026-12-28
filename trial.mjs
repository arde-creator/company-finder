import {inflateRawSync} from 'zlib';import fs from 'fs';const un=f=>inflateRawSync(Buffer.from(fs.readFileSync(f,'utf8').slice(15,-1),'base64')).toString();
const L=[];for(const f of fs.readdirSync('site/data/d'))if(/^(OH|TX)\d/.test(f))for(const l of un('site/data/d/'+f).split('\n')){const [id,j]=l.split('\t');L.push([id,JSON.parse(j)])}
const pc=(n,f)=>console.log('T',n,L.filter(x=>f(x[1])).length,(100*L.filter(x=>f(x[1])).length/L.length).toFixed(1)+'%');console.log('T all',L.length);
pc('website',d=>d.s?.u);pc('place',d=>d.s);pc('by phone',d=>d.s?.u&&d.s.h==1);pc('closed',d=>d.s?.o);pc('loans',d=>d.l);pc('ppp',d=>d.g);pc('epa',d=>d.v);pc('epa pen',d=>d.v?.some(v=>v[7]>0));pc('late',d=>d.p?.some(p=>p[8]));pc('union',d=>d.p?.some(p=>p[9]));pc('assets',d=>d.p?.some(p=>p[6]));pc('was',d=>d.w);
const pick=(f,n)=>{const a=L.filter(x=>f(x[1])),s=Math.floor(a.length/n)||1;return a.filter((_,i)=>i%s==0).slice(0,n)};
for(const h of [1,2])for(const [id,d] of pick(d=>d.s?.u&&d.s.h==h,45))console.log('T',h,d.r.split('|').slice(1,3).join(', '),'=>',d.s.u,'|',d.s.n,'|',d.s.c,'|',d.s.k);
for(const [id,d] of pick(d=>d.l&&d.g&&d.v,3))console.log('T full',id,JSON.stringify(d));
for(const [id,d] of pick(d=>d.s?.o,8))console.log('T closed',d.r.split('|').slice(1,7).join('|'),d.s.n);
