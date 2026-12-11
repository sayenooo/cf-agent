"use strict";
const $ = id => document.getElementById(id);
let token="", workspace="", loaded=false, busy=false, reviewed=false, configured=false;
const assets=["oracle","generator","validator"];
function text(id,value){$(id).textContent=value}
function notice(s){text("notice",s)}
function sync(){
  for(const id of ["load","manual"]) $(id).disabled=busy||!token;
  for(const id of ["solve","prepare"]) $(id).disabled=busy||!loaded||!configured;
  $("test").disabled=busy||!loaded;
  $("approve").disabled=busy||!loaded||!$("reviewed").checked;
  $("repair").disabled=busy||!loaded||!reviewed||(!configured&&Number($("repairs").value)!==0);
  $("language").disabled=busy;
  for(const id of ["code","url","practice","reviewed",...assets]) $(id).disabled=busy;
}
function invalidate(){reviewed=false;$("reviewed").checked=false;text("reviewState","Not reviewed");sync()}
function payload(){return {workspace,practice:$("practice").checked,language:$("language").value,code:$("code").value,
 timeout:Number($("timeout").value),count:Number($("count").value),seed:Number($("seed").value),
 repairs:Number($("repairs").value),reviewed:$("reviewed").checked,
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
  const out=await call("load",data);if(!out)return;
  workspace=out.workspace;loaded=true;text("workspaceId",out.workspace.slice(0,8));text("statement",out.statement);
  text("samples",JSON.stringify(out.samples,null,2));$("problemView").open=true;
  $("code").value="";assets.forEach(k=>$(k).value="");invalidate();
  text("explanation","Generate a solution to see reasoning here.");text("rationale","");
  text("verdict","Not tested");text("passed","—");text("testResults","");text("history","");text("failures","");sync();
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
$("language").onchange=()=>{text("langMetric",$("language").value==="kotlin"?"Kotlin":"C++17");text("verdict","Not tested");text("passed","—")};
$("code").oninput=()=>{text("verdict","Not tested");text("passed","—")};
$("solve").onclick=async()=>{const out=await call("solve",payload());if(out){$("code").value=out.code;text("explanation",out.explanation+"\n\nProof\n"+out.proof+"\n\nComplexity\n"+out.complexity);text("verdict","Not tested");text("passed","—")}};
$("test").onclick=async()=>{const out=await call("samples",payload());if(out)show(out)};
$("prepare").onclick=async()=>{const out=await call("prepare",payload());if(out){assets.forEach(k=>$(k).value=out[k]);text("rationale",out.rationale);invalidate()}};
assets.forEach(k=>$(k).oninput=invalidate);
$("repairs").oninput=sync;
$("reviewed").onchange=()=>{if(!$("reviewed").checked)reviewed=false;text("reviewState",reviewed?"Reviewed":"Not reviewed");sync()};
$("approve").onclick=async()=>{const out=await call("review",payload());if(out){reviewed=true;text("reviewState","Reviewed");sync()}};
$("repair").onclick=async()=>{const out=await call("repair",payload());if(out){$("code").value=out.code;show(out)}};
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("code").value);notice("Code copied")}catch(e){notice("Clipboard unavailable; select and copy the source manually")}};
$("save").onclick=()=>{const a=document.createElement("a"),url=URL.createObjectURL(new Blob([$("code").value],{type:"text/plain"}));a.href=url;a.download=$("language").value==="kotlin"?"Main.kt":"main.cpp";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
fetch("/api/config").then(r=>r.json()).then(c=>{token=c.token;configured=c.model_configured;if(!configured)$("repairs").value="0";text("apiState",configured?"AI configured":"Manual mode · API not configured");sync()}).catch(()=>notice("Local server unavailable"));
sync();
