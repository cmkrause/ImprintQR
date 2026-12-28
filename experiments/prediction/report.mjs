import {readFileSync, writeFileSync} from 'node:fs';

function summarize(csv) {
  const lines = csv.trim().split(/\r?\n/).slice(1).map(s=>s.split(','));
  if (lines.length!==240 || new Set(lines.map(r=>r[0])).size!==240) throw Error("case count");
  const output=['group,sdk,condition,n,current,challenger,gains,losses,wrong_current,wrong_challenger,p'];
  for(const group of ['all','long','attendance']){
    const cases=lines.filter(r=>group==='all'||r[1]===group);
    if(cases.length!==({all:240,long:180,attendance:60})[group]) throw Error("family count");
    for (const [sdk,j] of [['google',7],['apple',9]]) {
      for (const [t,condition] of ['upright','halfturn','blur144','blur192'].entries()) {
        let current=0, next=0, gain=0, loss=0, x=0, y=0;
        for(const row of cases) {
          if(!row.slice(7).every(s=>/^[10X]{4}$/.test(s))||row.length!==11) throw Error("status");
          if(row[4]===row[5] && row[j]!==row[j+1]) throw Error("shared scan");
          const a=row[j][t], b=row[j+1][t];
          current+=a==='1'; next+=b==='1';
          x+=a==='X'; y+=b==='X';
          gain+=a!=='1'&&b==='1'; loss+=a==='1'&&b!=='1';
        }
        const n=gain+loss;
        let term=2**(-n), sum=term;
        for(let i=1;i<=Math.min(gain,loss);i++){
          term*=(n-i+1)/i;
          sum+=term;
        }
        output.push([group,sdk,condition,cases.length,current,next,gain,loss,x,y,Math.min(1,2*sum)].join(','));
      }
    }
  }
  return output.join('\n')+'\n';
}

const paired = readFileSync(new URL('paired.csv', import.meta.url),'utf8');
writeFileSync(new URL('summary.csv', import.meta.url),summarize(paired));
