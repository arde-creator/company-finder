// Rebuilds the site's company data from the newest government files.
// node scripts/build.mjs check   -> says whether a source file changed since the last build
// node scripts/build.mjs         -> downloads the files and writes site/data
import fs from 'node:fs';import path from 'node:path';import zlib from 'node:zlib';import {Readable} from 'node:stream';import {pipeline} from 'node:stream/promises';import {fileURLToPath} from 'node:url';
import * as C from './core.mjs';import {NAICS,RPE,RATIO} from './industries.mjs';
const root=path.dirname(path.dirname(fileURLToPath(import.meta.url))),OUT=process.env.OUT||path.join(root,'site/data'),STATE=path.join(root,'last-update.json'),TMP=process.env.TMP_DIR||path.join(root,'.tmp'),now=process.env.NOW?new Date(process.env.NOW):new Date(),Y=now.getFullYear();
const DOL=process.env.DOL||'https://www.askebsa.dol.gov/FOIA%20Files',PAGE=process.env.SBA_PAGE||'https://data.sba.gov/dataset/7a-504-foia';
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const get=async(u,o={})=>{let e;for(let i=0;i<4;i++){try{const r=await fetch(u,{...o,headers:{'user-agent':'Mozilla/5.0 (company list data refresh)'}});if(r.ok||r.status==404)return r;e=new Error(u+' answered '+r.status)}catch(x){e=x}await sleep(+process.env.WAIT||5000*(i+1))}throw e};
const sources=async()=>{const S=[];for(let y=Y;y>=Y-3;y--)for(const [k,n] of [['sf',`F_5500_SF_${y}_Latest.zip`],['main',`F_5500_${y}_Latest.zip`]]){const u=`${DOL}/${y}/Latest/${n}`,r=await get(u,{method:'HEAD'});if(r.ok)S.push({k,y,u,tag:r.headers.get('last-modified')||r.headers.get('content-length')})}
if(new Set(S.map(x=>x.y)).size<2)throw new Error('Fewer than two years of Form 5500 files were found, so nothing was changed.');
const h=await (await get(PAGE)).text(),l=[...h.matchAll(/https?:\/\/[^"'\s<>]+\.csv/gi)].map(m=>m[0]).filter(u=>/7a/i.test(u)&&/2020/.test(u)).sort().pop();if(!l)throw new Error('The SBA page no longer links its 7(a) file.');S.push({k:'sba',u:l,tag:l.split('/').pop()});return S};
const S=await sources(),sig=S.map(x=>x.u.split('/').pop()+'|'+x.tag).join('\n'),last=fs.existsSync(STATE)?JSON.parse(fs.readFileSync(STATE,'utf8')):{};
if(process.argv[2]=='check'){const ch=last.sig!=sig;console.log(ch?'A source file is new.':'No source file has changed.');if(process.env.GITHUB_OUTPUT)fs.appendFileSync(process.env.GITHUB_OUTPUT,`changed=${ch}\n`);process.exit()}
fs.rmSync(TMP,{recursive:true,force:true});fs.mkdirSync(TMP,{recursive:true});
const down=async(u,f)=>{for(let i=0;;i++)try{const r=await get(u);if(!r.ok)throw new Error(u+' answered '+r.status);await pipeline(Readable.fromWeb(r.body),fs.createWriteStream(f));const n=+r.headers.get('content-length');if(n&&!r.headers.get('content-encoding')&&fs.statSync(f).size!=n)throw new Error('cut short: '+u);return}catch(e){if(i>2)throw e;await sleep(+process.env.WAIT||8000)}};
// find the CSV inside a zip and return a stream of its text
const member=f=>{const n=fs.statSync(f).size,fd=fs.openSync(f),rd=(p,l)=>{const b=Buffer.alloc(l);fs.readSync(fd,b,0,l,p);return b},tl=Math.min(n,70000),t=rd(n-tl,tl);let e=tl-22;while(e>=0&&t.readUInt32LE(e)!=0x06054b50)e--;if(e<0)throw new Error('not a zip: '+f);const cd=rd(t.readUInt32LE(e+16),t.readUInt32LE(e+12));let p=0;while(p<cd.length){const nl=cd.readUInt16LE(p+28),nm=cd.toString('utf8',p+46,p+46+nl),cs=cd.readUInt32LE(p+20),lo=cd.readUInt32LE(p+42);if(/\.csv$/i.test(nm)){const h=rd(lo,30),s=lo+30+h.readUInt16LE(26)+h.readUInt16LE(28);fs.closeSync(fd);const raw=fs.createReadStream(f,{start:s,end:s+cs-1});return cd.readUInt16LE(p+10)==0?raw:raw.pipe(zlib.createInflateRaw())}p+=46+nl+cd.readUInt16LE(p+30)+cd.readUInt16LE(p+32)}throw new Error('no CSV in '+f)};
const read=async(st,kind,add)=>{let seen=false;const p=C.csv((g,h)=>{if(!seen){seen=true;const m=C.NEED[kind].filter(c=>h[c]===undefined);if(m.length)throw new Error(`Columns missing from the ${kind} file: ${m.join(', ')}`)}add(g)}),d=new TextDecoder('utf-8');for await(const b of st)p.push(d.decode(b,{stream:true}));p.push(d.decode());p.end();if(!seen)throw new Error('empty file: '+kind)};
const F=C.filings(),L=C.loans();
for(const s of S){const f=path.join(TMP,'f');await down(s.u,f);if(s.k=='sba')await read(fs.createReadStream(f),'sba',L.add);else await read(member(f),s.k,F.add(s.k));fs.rmSync(f);console.log(s.u.split('/').pop(),F.stat.rows,'filings',F.M.size,'employers',L.stat.rows,'loans')}
const size=new Map(zlib.gunzipSync(fs.readFileSync(path.join(root,'scripts/size2020.txt.gz'))).toString().split('\n').map(l=>{const a=l.split('|');return[a[0],[a[1],a[2]]]}));
const {S:out,D,c}=C.finish(F.M,L.L,NAICS,now,size),total=Object.values(out).reduce((a,b)=>a+b.length,0);console.log({total,left_out:c});
// a bad download must never replace good data
const floor=process.env.FLOOR?+process.env.FLOOR:Math.max(200000,(last.total||0)*.7);if(total<floor)throw new Error(`Only ${total} companies came out, expected at least ${floor}. The old data stays.`);
const tmp=OUT+'.new';fs.rmSync(tmp,{recursive:true,force:true});fs.mkdirSync(tmp,{recursive:true});const COUNT={};
for(const st in out){COUNT[st]=out[st].length;fs.writeFileSync(path.join(tmp,st+'.js'),'export default"'+zlib.deflateRawSync(out[st].map(r=>r.map(x=>String(x).replace(/[|\n]/g,' ')).join('|')).join('\n'),{level:9}).toString('base64')+'"')}
const iso=s=>{const m=String(s).match(/^(\d\d)\/(\d\d)\/(\d{4})/);return m?`${m[3]}-${m[1]}-${m[2]}`:String(s).slice(0,10)};
const META={built:now.toISOString().slice(0,10),filings:F.stat.newest,loans:iso(L.stat.asof),total};
fs.writeFileSync(path.join(tmp,'index.js'),`export const NAICS=${JSON.stringify(NAICS)};\nexport const RPE=${JSON.stringify(RPE)};\nexport const RATIO=${JSON.stringify(RATIO)};\nexport const COUNT=${JSON.stringify(COUNT)};\nexport const DEALS=${JSON.stringify(D)};\nexport const META=${JSON.stringify(META)};\n`);
fs.rmSync(OUT,{recursive:true,force:true});fs.renameSync(tmp,OUT);fs.rmSync(TMP,{recursive:true,force:true});fs.writeFileSync(STATE,JSON.stringify({...META,sig},null,1));console.log('Built',META);
