import {inflateRawSync} from 'zlib';import fs from 'fs';const un=f=>inflateRawSync(Buffer.from(fs.readFileSync(f,'utf8').slice(15,-1),'base64')).toString();
const A={};for(const f of fs.readdirSync('site/data/d'))for(const l of un('site/data/d/'+f).split('\n')){const s=l.slice(0,2),d=JSON.parse(l.split('\t')[1]);(A[s]??=[]).push(d)}
const T=(...a)=>console.log('T',...a);for(const s of Object.keys(A).sort()){const a=A[s],p=f=>(100*a.filter(f).length/a.length).toFixed(0)+'%';T(s,a.length,'any',p(d=>d.b),'home',p(d=>d.b?.some(b=>b[7])),'active',p(d=>d.b?.some(b=>b[3]==1)),'lic',p(d=>d.i),'disc',a.filter(d=>d.i?.some(i=>i[7])).length)}
const pick=(a,n)=>a.filter((_,i)=>i%Math.max(1,Math.floor(a.length/n))==0).slice(0,n);
for(const s of ['NY','CO','CT','OR','PA','TX','DC','OH','FL'])for(const d of pick(A[s].filter(d=>d.b),7))T('  ',s,d.r.split('|').slice(1,6).join('|'),JSON.stringify(d.b.slice(0,3)));
for(const s of ['WA','IL','CT','CO','TX','OR','NY','DE'])for(const d of pick(A[s].filter(d=>d.i),5))T('L ',s,d.r.split('|').slice(1,3).join('|'),JSON.stringify(d.i.slice(0,3)));
for(const d of pick(A.CO.filter(d=>d.b?.every(b=>b[3]!=1)),8))T('bad',d.r.split('|').slice(1,8).join('|'),JSON.stringify(d.b));
for(const d of pick(Object.values(A).flat().filter(d=>d.b?.[0][7]&&d.b[0][3]==1&&+d.b[0][2].slice(0,4)>+d.r.split('|')[5]+8),10))T('newer',d.r.split('|').slice(1,7).join('|'),JSON.stringify(d.b[0]));
