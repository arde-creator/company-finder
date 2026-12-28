// Turns one company's matched records into plain sentences: state registrations, licenses, and answers for the 12 checks.
import * as D from './data.js';
const enc=encodeURIComponent;
export const REG={NY:['New York Department of State','https://apps.dos.ny.gov/publicInquiry/'],CO:['Colorado Secretary of State',i=>'https://www.sos.state.co.us/biz/BusinessEntityDetail.do?masterFileId='+enc(i)],CT:['Connecticut Business Registry','https://data.ct.gov/d/n7gp-d28j'],OR:['Oregon Secretary of State','https://data.oregon.gov/d/tckn-sxa6'],PA:['Pennsylvania Department of State','https://file.dos.pa.gov/search/business'],TX:['Texas Comptroller',i=>'https://comptroller.texas.gov/taxes/franchise/account-status/search/'+enc(i)],DC:['D.C. corporate registry','https://opendata.dc.gov/']};
export const LIC={WA:['Washington Department of Labor and Industries','https://data.wa.gov/d/m8qx-ubtq'],OR:['Oregon Construction Contractors Board','https://data.oregon.gov/d/g77e-6bhs'],IL:['Illinois Department of Financial and Professional Regulation','https://data.illinois.gov/d/pzzh-kp68'],CT:['Connecticut state licenses','https://data.ct.gov/d/ngch-56tr'],CO:['Colorado professional and business licenses','https://data.colorado.gov/d/7s5z-vewr'],DE:['Delaware business licenses','https://data.delaware.gov/d/5zy2-grhr'],NY:['New York public works contractor registry','https://data.ny.gov/d/i4jv-zkey'],TX:['Texas Department of Licensing and Regulation','https://data.texas.gov/d/7358-krk7']};
const COL={EC:'Electrical contractor',PC:'Plumbing contractor',OSP:'Out-of-state pharmacy',WHO:'Drug wholesaler',PDO:'Pharmacy'},ACR=/\b(hvac|llc|pc|llp|cpas?)\b/gi;
const low=s=>{s=String(s||'').trim();if(s==s.toUpperCase())s=s.toLowerCase();return(s.charAt(0).toUpperCase()+s.slice(1)).replace(ACR,m=>m.toUpperCase())};
const iso=s=>{const b=/^(\d\d)\/(\d\d)\/(\d{4})/.exec(s||''),t=b?`${b[3]}-${b[1]}-${b[2]}`:String(s||'').slice(0,10),y=+t.slice(0,4);return/^\d{4}-\d\d-\d\d$/.test(t)&&y>=1800&&y<=2100?t:''};
const at=(x,i)=>typeof x=='function'?x(i):x,ST=s=>D.STATES[s]||s;
export const regs=d=>(d.b||[]).filter(b=>REG[b[0]]).map(b=>{const j=String(b[6]||'').trim(),js=j.length==2?j.toUpperCase():Object.keys(D.STATES).find(k=>D.STATES[k].toLowerCase()==j.toLowerCase())||'',out=/^foreign/i.test(b[5]||'')||(js&&js!=b[0])||!b[7];return{st:b[0],state:ST(b[0]),id:b[1],date:iso(b[2]),ok:b[3],status:b[4]||'',type:low(String(b[5]||'').replace(/^(domestic|foreign) /i,'')),from:out&&js&&js!=b[0]?ST(js):'',out,home:!!b[7],office:REG[b[0]][0],url:at(REG[b[0]][1],b[1])}});
const NY={W:'unpaid wage assessments',B:'a ban from public work',L:'a labor or tax law violation',S:'a safety standard violation'};
export const lics=d=>(d.i||[]).filter(i=>LIC[i[0]]).map(i=>{const f=[...(i[7]||'')];return{st:i[0],state:ST(i[0]),no:i[1],type:i[0]=='CO'&&/^[A-Z.]{2,5}$/.test(i[2])?COL[i[2]]||`License type ${i[2]}`:i[0]=='DE'?`Business license, ${low(i[2]).toLowerCase()}`:low(i[2]).replace(/^Licensed /,'').replace(/^./,m=>m.toUpperCase()),since:iso(i[3]),until:iso(i[4]),ok:!!i[5],status:low(i[6]),flag:i[0]=='NY'?f.map(x=>NY[x]).filter(Boolean).join(' and '):f.includes('D')?'past discipline':'',office:LIC[i[0]][0],url:LIC[i[0]][1]}});
// the entity in its own state's registry, if it was formed there
const formed=R=>R.find(r=>r.home&&!r.out&&r.date&&r.ok);
export const newer=d=>{const r=formed(regs(d)),s=d.c.since;return r&&s&&+r.date.slice(0,4)>=s+3?r:null};
const usd=x=>x>=1e6?'$'+(x/1e6).toFixed(1).replace('.0','')+'M':x>=1e4?'$'+Math.round(x/1e3)+'K':'$'+Math.round(x).toLocaleString('en-US'),yr=s=>s.slice(0,4),list=a=>a.length<3?a.join(' and '):a.slice(0,-1).join(', ')+' and '+a[a.length-1];
// Answers the checks that records can answer. Anything the visitor typed, or a sourced answer already there, stays.
export function fill(p,d){const c=d.c,R=regs(d),L=lics(d),own=R.find(r=>r.home),act=R.find(r=>r.home&&r.ok==1)||R.find(r=>r.ok==1),put=(k,status,finding,url,title)=>{const o=p.checks[k];if(o.by=='you'||(o.status=='found'&&o.by!='rec'))return;p.checks[k]={status,finding,source:url,by:'rec'};if(title)p.titles[url]=title},reg=r=>[r.url,`${r.office}, record ${r.id}`];
const risk=t=>{if(!p.risks.includes(t))p.risks.unshift(t)},filed=`It filed benefit plan paperwork for ${c.yr}.`;
// operating status
if(own&&own.ok==0){put('open','unclear',`${own.state} lists an entity with this name as ${own.status.toLowerCase()}. ${filed} The business may now run under a different entity, so ask which one.`,...reg(own));risk(`${own.state} lists an entity with this name as ${own.status.toLowerCase()}.`)}
else if(own&&own.ok==2){put('open','unclear',own.st=='TX'?`Texas doesn't show it as active to do business there. Often that means a missed franchise tax report, which the owner can fix. ${filed}`:`${own.state} lists it as ${own.status.toLowerCase()}, which often means a late report. ${filed}`,...reg(own));risk(`Its ${own.state} registration isn't in good standing.`)}
else if(act&&!c.out&&!d.s?.o){put('open','found',`Active in the ${act.state} business registry${act.home?'':' as an out-of-state company'}. ${filed}`,...reg(act));if(p.operating=='unknown')p.operating='yes'}
// history
const f=formed(R),n=newer(d),old=R.filter(r=>r.date&&(r.ok||!r.home)).sort((a,b)=>a.date<b.date?-1:1)[0];
if(n)put('age','found',`This legal entity was registered in ${n.state} in ${yr(n.date)}, but its oldest benefit plan dates from ${c.since}. A newer entity can follow a sale, a restructuring or a change of legal form, so ask.`,...reg(n));
else if(f)put('age','found',`Registered in ${f.state} on ${D.day(f.date)}.${c.since&&c.since>+yr(f.date)?` Its oldest benefit plan dates from ${c.since}.`:''}`,...reg(f));
else if(old&&(!c.since||+yr(old.date)<=c.since))put('age','found',`In business since at least ${yr(old.date)}, when it registered in ${old.state}${old.from?` as a company formed in ${old.from}`:''}.`,...reg(old));
else if(c.since)put('age','found',`In business since at least ${c.since}, the date of its oldest benefit plan${D.META.filings&&c.since>=+D.META.filings.slice(0,4)-3?'. It may be older':''}.`,D.DOL_U);
// ownership
const buy=(d.l||[]).find(l=>l[8]);
if(!c.sold&&!c.esop&&p.checks.owner.status=='missing'||p.checks.owner.by=='rec'){if(n)put('owner','unclear',`Its legal entity (${yr(n.date)}) is newer than its oldest benefit plan (${c.since}). That can mean it was sold or restructured.`,...reg(n));else if(!buy)put('owner','unclear','No SBA loan to buy it since 2010, and no employee ownership plan in its filings. A buyer who paid another way would not show here.',D.LOAN_U)}
// licenses
const good=L.filter(l=>l.ok);
if(good.length){const seen=new Set(),g=good.filter(l=>!seen.has(l.st+l.type)&&seen.add(l.st+l.type)).slice(0,3);put('license','found',g.map(l=>`${l.type} in ${l.state}${l.until?`, valid to ${D.day(l.until)}`:''}`).join('. ')+`.${good.length>g.length?` ${good.length-g.length} more on its details page.`:''}`,g[0].url,g[0].office)}
// legal and safety
const pen=(d.v||[]).reduce((a,v)=>a+(v[7]||0),0),late=(d.p||[]).filter(x=>x[8]),off=(d.l||[]).filter(l=>l[6]=='CHGOFF'),fl=L.filter(l=>l.flag),bad=[pen&&`EPA penalties of ${usd(pen)} in five years`,late.length&&`workers' plan contributions paid in late (${late[0][2]})`,off.length&&'an SBA loan that was not fully repaid',...new Set(fl.map(l=>`${l.flag} noted by ${l.state}`))].filter(Boolean);
if(bad.length){put('legal','unclear',`On record: ${list(bad)}. Courts and OSHA aren't covered here.`.slice(0,299),pen?'https://echo.epa.gov/detailed-facility-report?fid='+enc(d.v.find(v=>v[7])[0]):fl.length&&!late.length&&!off.length?fl[0].url:late.length?D.DOL_U:D.LOAN_U,pen?'EPA facility report':undefined);risk(`Its records show ${list(bad)}.`.slice(0,219))}
else put('legal','unclear',`Nothing found under this name: no EPA penalties, unpaid SBA loans or late plan contributions. Courts and OSHA aren't covered here.`,D.DOL_U);
if(d.s?.o)risk('Its map listing says permanently closed. These are sometimes wrong.');p.risks=p.risks.slice(0,5);
const since=old&&(!c.since||+yr(old.date)<c.since)?+yr(old.date):c.since;if(since&&!n)p.since=since;else if(n)p.since=c.since;return p}
