// Prints a short quality report on the newest build, so odd data is easy to spot in the run's log.
import * as D from '../site/data.js';
const L=(...a)=>console.log('REPORT',...a);L(JSON.stringify(D.META),Object.keys(D.COUNT).length,'states');
const o=await D.load('OH'),pc=(k,f)=>L(k,(100*o.filter(f).length/o.length).toFixed(1)+'%');L('Ohio',o.length);
pc('plan emptied',c=>c.out);pc('purchase loan',c=>c.sold);pc('sized from 2020 payroll',c=>D.size(c).by=='loan');pc('has phone',c=>c.ph);pc('filed for the last full year',c=>c.yr>=+D.META.built.slice(0,4)-1);pc('has earlier headcount',c=>c.p0);
for(const [q,lo,hi] of [['HVAC',5,30],['machine shop',3,20],['fire protection',2,30],['landscaping',2,20],['commercial cleaning',2,20],['plastics',4,8]]){const r=D.search(o,{q,lo,hi});L('--',q,r.out.length,JSON.stringify(r.inds.slice(0,3).map(x=>D.NAICS[x[0]]+' '+x[1])));for(const c of r.out.slice(0,5))L('  ',c.name,'|',c.city,'|',c.jobs,D.grew(c),c.yr,D.span(c),c.sold,c.out?'EMPTIED':'')}
for(const c of (await D.load('KY')).filter(c=>/^consolidated mech/i.test(c.name)))L(c.name,c.city,c.jobs,c.yr,c.out,D.span(c));L('HVAC purchase loans',JSON.stringify(D.DEALS['238220']));

const w=o.filter(c=>c.web);L('Ohio websites',(100*w.length/o.length).toFixed(1)+'%');for(let i=0;i<8;i++){const c=w[Math.floor(i*w.length/8)];L('  ',c.name,'|',c.city,'|',c.web)}
const t=o.find(c=>/^gardiner service/i.test(c.name))||w[0],d=await D.detail(D.cid(t));L('detail',D.cid(t),JSON.stringify(d).slice(0,900));if(!d)throw new Error('Company details are missing.');
for(const f of ['company.html','company.js','records.js','public.html','public.js'])(await import('node:fs')).accessSync(new URL('../site/'+f,import.meta.url));
{const m=D.META;L('states',m.reg?.join(' '),'licenses',m.lic?.join(' '),'companies registered',m.nreg,'licensed',m.nlic);L('labor',m.osha,m.nosha,m.wage,m.nwage);if(!(m.nreg>50000))throw new Error('State registry matches are missing.')}
{const p=await import('../site/data/pub/index.js');L('public',JSON.stringify(p.PUB),Object.keys(p.PEERS).length,'industries');if(!(p.PUB.n>4000))throw new Error('Public companies are missing.')}
