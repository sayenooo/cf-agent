const fs=require("node:fs");
const assert=require("node:assert/strict");
const manifest=JSON.parse(fs.readFileSync("benchmarks/practice_v2.json","utf8"));
function oracle(id,input){
  const a=input.trim().split(/\s+/), n=a.map(Number), [x,y,z]=n;
  switch(id){
    case "4A": return Array.from({length:x},(_,i)=>i+1).some(i=>i%2===0&&x-i>0&&(x-i)%2===0)?"YES":"NO";
    case "71A": return a.slice(1).map(w=>w.length>10?w[0]+(w.length-2)+w.at(-1):w).join("\n");
    case "231A": return n.slice(1).filter((_,i)=>i%3===0).reduce((r,_,i)=>r+(n.slice(1+3*i,4+3*i).filter(v=>v===1).length>=2),0);
    case "1A": {const [l,w,s]=a.map(BigInt);return ((l+s-1n)/s)*((w+s-1n)/s)}
    case "50A": return Math.floor(x*y/2);
    case "118A": return [...a[0].toLowerCase()].filter(c=>!"aoyeui".includes(c)).map(c=>"."+c).join("");
    case "112A": {const [p,q]=a.map(s=>s.toLowerCase());return p===q?0:p<q?-1:1}
    case "263A": {const i=n.indexOf(1);return Math.abs(Math.floor(i/5)-2)+Math.abs(i%5-2)}
    case "339A": return a[0].split("+").sort().join("+");
    case "266A": return [...a[1]].filter((c,i)=>i&&c===a[1][i-1]).length;
    case "236A": return new Set(a[0]).size%2?"IGNORE HIM!":"CHAT WITH HER!";
    case "281A": return a[0][0].toUpperCase()+a[0].slice(1);
    case "791A": {let i=0;while(x*3**i<=y*2**i)i++;return i}
    case "617A": return Math.ceil(x/5);
    case "546A": return Math.max(0,x*z*(z+1)/2-y);
    case "266B": {let s=a[2];for(let i=0;i<y;i++)s=s.replace(/BG/g,"GB");return s}
    case "467A": {let c=0;for(let i=1;i<n.length;i+=2)c+=n[i+1]-n[i]>=2;return c}
    case "25A": {let p=n.slice(1).map(v=>v%2);let odd=p.reduce((s,v)=>s+v,0);return p.indexOf(odd===1?1:0)+1}
    case "160A": {let v=n.slice(1).sort((a,b)=>b-a),s=0,total=v.reduce((a,b)=>a+b,0);for(let i=0;i<v.length;i++){s+=v[i];if(s>total-s)return i+1}}
    case "455A": {const counts=new Map();for(const v of n.slice(1))counts.set(v,(counts.get(v)||0)+1);const vals=[...counts.keys()];let best=0;assert(vals.length<=20);for(let mask=0;mask<2**vals.length;mask++){const chosen=vals.filter((_,i)=>mask&(1<<i));if(chosen.some(v=>chosen.includes(v+1)))continue;best=Math.max(best,chosen.reduce((s,v)=>s+v*counts.get(v),0))}return best}
    case "580C": {const g=Array.from({length:x+1},()=>[]);for(let i=x+2;i<n.length;i+=2){g[n[i]].push(n[i+1]);g[n[i+1]].push(n[i])}function visit(u,p,run){run=n[u+1]?run+1:0;if(run>y)return 0;const children=g[u].filter(v=>v!==p);return children.length?children.reduce((s,v)=>s+visit(v,u,run),0):1}return visit(1,0,0)}
    case "474B": {const piles=n.slice(1,x+1);return n.slice(x+2).map(q=>{let i=0;while(q>piles[i])q-=piles[i++];return i+1}).join("\n")}
    case "706B": return n.slice(x+2).map(q=>n.slice(1,x+1).filter(p=>p<=q).length).join("\n");
    case "270A": return n.slice(1).map(v=>360%(180-v)===0?"YES":"NO").join("\n");
    case "230B": return n.slice(1).map(v=>{let r=Math.floor(Math.sqrt(v));if(r<2||r*r!==v)return "NO";for(let i=2;i*i<=r;i++)if(r%i===0)return "NO";return "YES"}).join("\n");
    case "279B": {let best=0;for(let i=2;i<n.length;i++){let sum=0;for(let j=i;j<n.length;j++){sum+=n[j];if(sum<=y)best=Math.max(best,j-i+1)}}return best}
    case "363B": {let sums=[];for(let i=2;i+y<=n.length;i++)sums.push(n.slice(i,i+y).reduce((s,v)=>s+v,0));let min=Math.min(...sums);assert.equal(sums.filter(v=>v===min).length,1);return sums.indexOf(min)+1}
    case "313B": {let out=[];for(let i=2;i<a.length;i+=2){let c=0;for(let j=Number(a[i])-1;j<Number(a[i+1])-1;j++)c+=a[0][j]===a[0][j+1];out.push(c)}return out.join("\n")}
    case "166A": {let p=[];for(let i=2;i<n.length;i+=2)p.push([n[i],n[i+1]]);p.sort((a,b)=>b[0]-a[0]||a[1]-b[1]);return p.filter(v=>v[0]===p[y-1][0]&&v[1]===p[y-1][1]).length}
    case "327A": {let v=n.slice(1),best=0;for(let i=0;i<x;i++)for(let j=i;j<x;j++)best=Math.max(best,v.reduce((s,b,k)=>s+(k>=i&&k<=j?1-b:b),0));return best}
    case "158A": return n.slice(2).filter(v=>v>0&&v>=n[y+1]).length;
    default: throw Error("No oracle: "+id)
  }
}
let count=0,errors=[];
for(const t of manifest.tasks)for(const split of ["dev","holdout"])for(const [i,c] of t[split].entries()){
  const expected=String(oracle(t.id,c.input)).trim().split(/\s+/).join(" ");
  const actual=c.output.trim().split(/\s+/).join(" ");
  if(expected!==actual)errors.push({id:t.id,split,i,input:c.input,actual,expected});
  count++;
}
console.log(JSON.stringify({tasks:manifest.tasks.length,count,errors}));
assert.equal(errors.length,0);
