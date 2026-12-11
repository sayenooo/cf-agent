"use strict";
const $ = id => document.getElementById(id);
let token="", workspace="", loaded=false, busy=false, reviewed=false, configured=false;
const assets=["oracle","generator","validator"];
function text(id,value){$(id).textContent=value}
function notice(s){text("notice",s)}
function sync(){
  for(const id of ["load","manual","refreshTraining","refreshSessions","refreshBench","diagnose"]) $(id).disabled=busy||!token;
  for(const id of ["solve","prepare"]) $(id).disabled=busy||!loaded||!configured;
  $("test").disabled=busy||!loaded||($("backend").value==="wsl"&&!$("trustedCode").checked);
  $("backend").disabled=busy;$("trustedCode").disabled=busy||$("backend").value!=="wsl";
  $("saveDraft").disabled=busy||!loaded;
  $("approve").disabled=busy||!loaded||!$("reviewed").checked;
  $("repair").disabled=busy||!loaded||$("backend").value==="wsl"||!reviewed||(!configured&&Number($("repairs").value)!==0);
  $("language").disabled=busy;
  for(const id of ["code","url","practice","reviewed",...assets]) $(id).disabled=busy;
}
function invalidate(){reviewed=false;$("reviewed").checked=false;text("reviewState","Not reviewed");sync()}
function payload(){return {workspace,practice:$("practice").checked,language:$("language").value,code:$("code").value,
 timeout:Number($("timeout").value),count:Number($("count").value),seed:Number($("seed").value),
 repairs:Number($("repairs").value),backend:$("backend").value,trusted_code:$("trustedCode").checked,reviewed:$("reviewed").checked,
 ...Object.fromEntries(assets.map(k=>[k,$(k).value]))}}
async function call(action,data){
  if(busy)return;
  busy=true;sync();notice("Running "+action+"…");
  try{
    const r=await fetch("/api/"+action,{method:"POST",headers:{"Content-Type":"application/json","X-CF-Token":token},body:JSON.stringify(data)});
    const out=await r.json();
    if(!r.ok)throw Error(out.error||"Request failed");
    notice(action+" completed");return out;
  }catch(e){notice(e.message);return null}
  finally{busy=false;sync()}
}
async function load(manual){
  let data={...payload(),url:$("url").value,manual};
  if(manual){try{data.statement=$("manualStatement").value;data.samples=JSON.parse($("manualSamples").value)}catch(e){notice("Invalid samples JSON");return}}
  if(loaded&&!await persistDraft())return;
  const out=await call("load",data);if(!out)return;
  workspace=out.workspace;loaded=true;$("trustedCode").checked=false;text("workspaceId",out.workspace.slice(0,8));text("statement",out.statement);
  text("samples",JSON.stringify(out.samples,null,2));$("problemView").open=true;
  $("code").value="";assets.forEach(k=>$(k).value="");invalidate();
  text("explanation","Generate a solution to see reasoning here.");text("rationale","");
  text("verdict","Not tested");text("passed","—");text("testResults","");text("history","");text("failures","");sync();await refreshLibrary();
}
function line(parent,left,right,ok){
  const row=document.createElement("div"),a=document.createElement("span"),b=document.createElement("strong");
  row.className="result";a.textContent=left;b.textContent=right;b.className=ok?"pass":"fail";row.append(a,b);parent.append(row)
}
function show(out){
  text("verdict",out.status);const target=$("testResults");target.replaceChildren();
  if(out.results){let n=0;out.results.forEach((r,i)=>{if(r.verdict==="PASS")n++;line(target,"Sample "+(i+1),r.verdict+" · "+r.elapsed_ms+" ms",r.verdict==="PASS")});text("passed",n+"/"+out.results.length)}
  if(out.summary)text("passed",out.summary.passed+"/"+out.summary.total);
  if(out.diagnostic){const p=document.createElement("pre");p.textContent=out.diagnostic;target.append(p)}
  const hist=$("history");hist.replaceChildren();(out.history||[]).forEach(h=>line(hist,"Attempt "+h.attempt,h.status+" · "+h.passed+"/"+h.total,h.status==="LOCAL_PASS"));
  const failures=$("failures");failures.replaceChildren();
  (out.counterexamples||[]).forEach(f=>{
    const det=document.createElement("details"),sum=document.createElement("summary"),grid=document.createElement("div");grid.className="evidence-grid";
    sum.textContent=(f.attempt!==undefined?"Attempt "+f.attempt+" / ":"")+f.label+" · "+f.report.verdict;det.append(sum);
    for(const k of ["input","expected","actual"]){const box=document.createElement("div"),lab=document.createElement("small"),pre=document.createElement("pre");lab.textContent=k.toUpperCase();pre.textContent=f[k];box.append(lab,pre);grid.append(box)}
    det.append(grid);failures.append(det)
  });
  if(!failures.children.length)text("failures","No counterexamples in this report.");
}
$("load").onclick=()=>load(false);$("manual").onclick=()=>load(true);
$("language").onchange=()=>{$("trustedCode").checked=false;sync();text("langMetric",$("language").value==="kotlin"?"Kotlin":"C++17");text("verdict","Not tested");text("passed","—")};
$("code").oninput=()=>{$("trustedCode").checked=false;sync();text("verdict","Not tested");text("passed","—")};
$("solve").onclick=async()=>{const out=await call("solve",payload());if(out){$("trustedCode").checked=false;$("code").value=out.code;sync();text("explanation",out.explanation+"\n\nProof\n"+out.proof+"\n\nComplexity\n"+out.complexity);text("verdict","Not tested");text("passed","—");await refreshRuns()}};
$("test").onclick=async()=>{const data=payload();$("trustedCode").checked=false;sync();const out=await call("samples",data);if(out){show(out);await refreshRuns()}};
$("prepare").onclick=async()=>{const out=await call("prepare",payload());if(out){assets.forEach(k=>$(k).value=out[k]);text("rationale",out.rationale);invalidate()}};
assets.forEach(k=>$(k).oninput=invalidate);
$("repairs").oninput=sync;
$("reviewed").onchange=()=>{if(!$("reviewed").checked)reviewed=false;text("reviewState",reviewed?"Reviewed":"Not reviewed");sync()};
$("approve").onclick=async()=>{const out=await call("review",payload());if(out){reviewed=true;text("reviewState","Reviewed");sync()}};
$("repair").onclick=async()=>{const out=await call("repair",payload());if(out){$("trustedCode").checked=false;$("code").value=out.code;sync();show(out);await refreshRuns()}};
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("code").value);notice("Code copied")}catch(e){notice("Clipboard unavailable; select and copy the source manually")}};
$("save").onclick=()=>{const a=document.createElement("a"),url=URL.createObjectURL(new Blob([$("code").value],{type:"text/plain"}));a.href=url;a.download=$("language").value==="kotlin"?"Main.kt":"main.cpp";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
fetch("/api/config").then(r=>r.json()).then(c=>{token=c.token;configured=c.model_configured;if(!configured)$("repairs").value="0";text("apiState",configured?"AI configured":"Manual mode · API not configured");$("backend").value=c.default_backend||"docker";$("backend").onchange();sync();return refreshLibrary(true).then(()=>{if(c.auto_diagnose)return $("diagnose").onclick()})}).catch(()=>notice("Local server unavailable"));
sync();

function el(tag,value,cls){const x=document.createElement(tag);if(value!==undefined)x.textContent=value;if(cls)x.className=cls;return x}
function renderTraining(r){
  text("trainingStatus",r.handle+" · "+(r.history_complete?"History fetched":"History capped; totals are partial")+" · "+new Date(r.generated_at).toLocaleString());
  text("rating",r.rating===null?"Unrated":r.rating);text("uniqueSolved",r.distinct_solved);
  text("attempted",r.distinct_attempted);text("submissions",r.submissions);
  text("focusTopics",r.focus_topics.length?"Focus: "+r.focus_topics.join(", "):"No strong weakness signal yet. Build a broad foundation.");
  const topics=$("topics");topics.replaceChildren();
  r.topics.slice(0,12).forEach(t=>{
    const row=el("div",undefined,"topic-row");row.append(el("span",t.tag+" · "+t.solved+"/"+t.attempted+" solved"));
    const bar=document.createElement("progress");bar.max=t.attempted;bar.value=t.solved;
    row.append(bar,el("small",t.unresolved+" unresolved / "+t.failed_submissions+" failed submissions"));topics.append(row)
  });
  if(!r.topics.length)topics.append(el("p","No completed attempts in the retrieved history.","muted"));
  const chart=$("ratingChart");chart.replaceChildren();
  if(r.ratings.length){
    const ns="http://www.w3.org/2000/svg", vals=r.ratings.map(x=>x.rating);
    const lo=Math.min(...vals)-50,hi=Math.max(...vals)+50;
    const xy=vals.map((v,i)=>[15+i*330/Math.max(1,vals.length-1),145-(v-lo)*130/(hi-lo)]);
    const poly=document.createElementNS(ns,"polyline");
    poly.setAttribute("points",xy.map(p=>p.join(",")).join(" "));poly.setAttribute("fill","none");poly.setAttribute("stroke","#d7fa64");poly.setAttribute("stroke-width","2");chart.append(poly);
    const dot=document.createElementNS(ns,"circle");dot.setAttribute("cx",xy.at(-1)[0]);dot.setAttribute("cy",xy.at(-1)[1]);dot.setAttribute("r","4");dot.setAttribute("fill","#d7fa64");chart.append(dot);
    text("ratingNote",vals[0]+" → "+vals.at(-1)+" · "+vals.length+" rating updates");
  }else{text("ratingNote","No rated contests in public history.")}
  const verdicts=$("verdicts");verdicts.replaceChildren();
  Object.entries(r.verdicts).sort((a,b)=>b[1]-a[1]).forEach(([k,v])=>line(verdicts,k,String(v),k==="OK"));
  text("recommendNote","Target "+r.target_rating+" · "+r.recommendation_note+" Only completed contests.");
  const rec=$("recommendations");rec.replaceChildren();
  for(const p of r.recommendations){
    const row=el("div",undefined,"practice-row"),left=el("div");
    left.append(el("strong",p.id+" · "+p.name),el("p",p.reason+" · "+p.tags.join(", "),"muted"));
    const right=el("div",undefined,"practice-actions"),rating=el("span",String(p.rating),"pill"),button=el("button","Use in workspace","secondary");
    button.onclick=()=>{if(busy)return;$("url").value=p.url;$("workspace").scrollIntoView({behavior:"smooth"});notice("Confirm independent practice and load the task.")};
    right.append(rating,button);row.append(left,right);rec.append(row)
  }
  if(!r.recommendations.length)rec.append(el("p","No matching tasks. Try a different topic or target rating.","muted"));
  const recent=$("recentSubmissions");recent.replaceChildren();
  r.recent.forEach(s=>line(recent,s.problem+" · "+s.language,s.verdict,s.verdict==="OK"))
}
$("refreshTraining").onclick=async()=>{
  const target=$("targetRating").value.trim(),r=await call("training",{handle:$("handle").value.trim(),target:target?Number(target):null,topic:$("topic").value.trim()});
  if(r)renderTraining(r)
};

async function persistDraft(){
  if(!loaded)return true;
  const r=await call("save-draft",payload());
  if(r)text("sessionNote","Workspace saved locally.");
  return !!r
}
$("saveDraft").onclick=()=>persistDraft();
async function refreshRuns(){
  if(!loaded)return;
  const r=await call("runs",{workspace});
  if(r)renderRuns(r.runs)
}
function renderRuns(runs){
  const list=$("runList");list.replaceChildren();
  $("historicalCode").hidden=true;$("historicalResult").hidden=true;
  for(const r of runs){
    const row=el("div",undefined,"practice-row"),left=el("div");
    left.append(el("strong",r.kind+" · "+r.status),el("p",r.language+" · "+new Date(r.created).toLocaleString(),"muted"));
    const btn=el("button","View record","secondary");
    btn.onclick=async()=>{const out=await call("execution",{workspace,id:r.id});if(out){
      $("historicalCode").hidden=false;text("historicalCode",out.source);
      $("historicalResult").hidden=false;text("historicalResult",JSON.stringify(out.result,null,2));notice("Historical record opened. Current editor and verdict unchanged.");
    }};
    row.append(left,btn);list.append(row)
  }
  if(!runs.length)list.append(el("p","No saved executions.","muted"))
}
async function restoreSession(id,save=true){
  if(busy)return;
  if(save&&loaded&&!await persistDraft())return;
  const out=await call("restore",{id});if(!out)return;
  workspace=out.workspace;loaded=true;$("trustedCode").checked=false;$("url").value=out.url;
  $("practice").checked=false;text("workspaceId",workspace.slice(0,8));
  text("statement",out.statement);text("samples",JSON.stringify(out.samples,null,2));
  $("problemView").open=true;
  const d=out.draft||{};
  $("language").value=d.language||"kotlin";$("language").onchange();
  $("code").value=d.code||"";
  assets.forEach(k=>$(k).value=d[k]||"");
  for(const k of ["timeout","count","seed","repairs"])if(d[k]!==undefined)$(k).value=d[k];
  if(!configured)$("repairs").value=0;
  invalidate();text("explanation","Restore historical generated source through the execution library.");
  text("rationale","");text("history","");text("failures","");text("testResults","");renderRuns(out.runs);sync();
  notice("Workspace restored. Confirm practice before running tools.")
}
async function refreshLibrary(auto=false){
  const out=await call("sessions",{});if(!out)return;
  const list=$("sessionList");list.replaceChildren();
  for(const s of out.sessions){
    const row=el("div",undefined,"practice-row"),left=el("div");
    left.append(el("strong",s.url),el("p",s.runs+" saved executions · "+new Date(s.updated).toLocaleString(),"muted"));
    const btn=el("button","Resume","secondary");btn.onclick=()=>restoreSession(s.id);
    row.append(left,btn);list.append(row)
  }
  if(!out.sessions.length)list.append(el("p","No saved workspaces yet.","muted"));
  if(auto&&out.training){renderTraining(out.training);text("trainingStatus","Cached snapshot · "+out.training.generated_at+" · Refresh for current data")}
  if(auto&&out.active)await restoreSession(out.active,false)
}
$("refreshSessions").onclick=()=>refreshLibrary();

let benchmarkReports=[];
function pct(x){return typeof x==="number"?(100*x).toFixed(1)+"%":"—"}
function pairedBars(parent,name,r){
  const box=el("div",undefined,"topic-row");
  box.append(el("strong",name),el("small",r.tasks+" tasks · "+r.candidates+" candidates"));
  for(const [label,v] of [["Baseline",r.baseline_rate],["After repair",r.repaired_rate]]){
    const row=el("div",undefined,"bench-bar"),bar=document.createElement("progress");
    bar.max=1;bar.value=v||0;row.append(el("span",label),bar,el("span",pct(v)));box.append(row)
  }
  box.append(el("small","Gains "+r.gains+" · regressions "+r.regressions+" · "+(r.delta_pp===null?"—":r.delta_pp.toFixed(1)+" pp")));
  parent.append(box)
}
function showBenchmark(index){
  const report=benchmarkReports[index];if(!report)return;
  const m=report.metrics,s=report.ablation,c=report.config;
  text("benchNote",c.mode==="fixture"?"FIXTURE ONLY — scripted engineering check, not AI capability.": "LIVE MODEL — "+c.model+" · finite local tests.");
  text("benchP1",pct(m.pass_at_1));text("benchPk",pct(m.pass_at_k)+" (k="+m.k+")");
  text("benchFinal",pct(m.end_to_end_success));text("benchDelta",s.overall.delta_pp===null?"—":s.overall.delta_pp.toFixed(1)+" pp");
  for(const id of ["benchPair","benchTopics","benchDifficulty","benchCost"])$(id).replaceChildren();
  pairedBars($("benchPair"),"All candidates",s.overall);
  for(const [k,v] of Object.entries(s.by_topic))pairedBars($("benchTopics"),k,v);
  for(const [k,v] of Object.entries(s.by_difficulty))pairedBars($("benchDifficulty"),k,v);
  line($("benchCost"),"Repair calls",String(s.overall.repair_calls),true);
  line($("benchCost"),"Additional model latency",Math.round(s.overall.extra_model_ms)+" ms",true);
  line($("benchCost"),"Additional reported tokens",s.overall.extra_tokens===null?"Unavailable":String(s.overall.extra_tokens),true);
  line($("benchCost"),"End-to-end median",m.end_to_end_latency?Math.round(m.end_to_end_latency.median_ms)+" ms":"—",true)
}
$("refreshBench").onclick=async()=>{
  const r=await call("benchmarks",{});if(!r)return;
  renderStudies(r.studies||[]);benchmarkReports=r.reports;$("benchSelect").replaceChildren();
  if(!r.reports.length){$("benchSelect").append(el("option","No completed reports"));text("benchNote","No completed benchmark reports under runs/benchmarks.");for(const id of ["benchP1","benchPk","benchFinal","benchDelta"])text(id,"—");for(const id of ["benchPair","benchTopics","benchDifficulty","benchCost"])$(id).replaceChildren();return}
  r.reports.forEach((x,i)=>{const o=el("option",x.id+" · "+x.config.mode);o.value=i;$("benchSelect").append(o)});showBenchmark(0)
};
$("benchSelect").onchange=()=>showBenchmark(Number($("benchSelect").value));

function renderStudies(studies){
  const host=$("modelStudies");host.replaceChildren();
  if(!studies.length){host.append(el("p","No completed live model studies. Run the budget-controlled CLI to collect evidence.","muted"));return}
  for(const s of studies){
    const details=el("details"),summary=el("summary",s.id+" · "+Object.keys(s.models).length+" models");
    details.append(summary);
    for(const [model,r] of Object.entries(s.models)){
      const group=el("div",undefined,"topic-row");group.append(el("strong",model));
      for(const [k,v] of Object.entries(r.confidence)){
        const label=k.replaceAll("_"," ");
        const bounds=v.low===null?"CI unavailable":pct(v.low)+" to "+pct(v.high)+(v.degenerate?" (degenerate)":"");
        group.append(el("small",label+": "+pct(v.estimate)+" · "+bounds))
      }
      details.append(group)
    }
    details.append(el("p","Accounted calls: "+s.budget.calls+" · estimated USD: "+s.budget.estimated_usd,"muted"));
    for(const c of s.comparisons){
      const v=c.confidence.final_pass;details.append(el("p",c.second+" − "+c.first+" final pass: "+pct(v.estimate)+" · "+(v.low===null?"CI unavailable":pct(v.low)+" to "+pct(v.high)),"muted"))
    }
    host.append(details)
  }
}

$("backend").onchange=()=>{$("trustedCode").checked=false;text("backendState",$("backend").value==="wsl"?"WSL · NOT isolated":"Docker · isolated");sync()};
$("trustedCode").onchange=sync;
$("diagnose").onclick=async()=>{
  const d=await call("diagnostics",{});if(!d)return;
  text("environmentNote",["Docker: "+(d.docker?"ready":"not ready"),"WSL/Python: "+(d.wsl&&d.python?"ready":"not ready"),"C++: "+(d.cpp?"ready":"install g++"),"Kotlin: "+(d.kotlin?"ready":"install Kotlin/JDK")].join(" · "));
  if(!d.docker&&d.wsl){$("backend").value="wsl";$("backend").onchange();if(d.cpp&&!d.kotlin){$("language").value="cpp";$("language").onchange()}}
};

let nightActive=false;
function paintNight(s){
  nightActive=["running","stopping"].includes(s.status);
  text("nightState",s.status);
  text("nightProgress",(s.results||[]).length+"/"+(s.total||0)+" drafts · "+(s.current?"Current: "+s.current+" · ":"")+(s.budget?"Estimated USD "+s.budget.estimated_usd+" · ":"")+(s.error||"")+" Drafts are NOT tested or accepted.");
  $("nightStart").disabled=nightActive;
  $("nightStop").disabled=!nightActive||s.status==="stopping";
  const host=$("nightResults");host.replaceChildren();
  for(const r of (s.results||[])){
    const row=el("div",undefined,"practice-row"),left=el("div");
    left.append(el("strong",r.task+" · UNTESTED DRAFT"),el("p",r.url,"muted"));
    const button=el("button","View solution","secondary");
    button.onclick=async()=>{const sol=await call("night-result",{task:r.task});if(sol){$("nightDetail").hidden=false;text("nightDetail",sol.explanation+"\n\nProof\n"+sol.proof+"\n\nComplexity\n"+sol.complexity+"\n\n"+sol.code)}};
    row.append(left,button);host.append(row)
  }
}
$("nightStart").onclick=async()=>{
  const data={count:Number($("nightCount").value),language:$("nightLanguage").value,model:$("nightModel").value.trim(),
    max_usd:$("nightBudget").value,input_rate:$("nightInputRate").value,output_rate:$("nightOutputRate").value,
    api_key:$("nightKey").value,practice:$("nightPractice").checked,authorize_paid:$("nightPaid").checked};
  $("nightKey").value="";$("nightPaid").checked=false;
  const s=await call("night-start",data);if(s)paintNight(s)
};
$("nightStop").onclick=async()=>{const s=await call("night-stop",{});if(s)paintNight(s)};
async function refreshNight(){
  if(!token||busy)return;
  try{
    const r=await fetch("/api/night-status",{method:"POST",headers:{"Content-Type":"application/json","X-CF-Token":token},body:"{}"});
    if(r.ok)paintNight(await r.json())
  }catch(e){}
}
$("nightRefresh").onclick=refreshNight;
setInterval(refreshNight,5000);
