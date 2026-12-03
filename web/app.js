"use strict";
const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
const labels = {applicable:"适用",not_applicable:"不适用",unconfirmed:"待核实",available:"已具备",missing:"缺失",yes:"是",no:"否"};
const comparisonNames = {functional_equivalence:"功能与服务",reference_period:"参考研究期",system_boundary:"系统边界",calculation_method:"计算方法"};
const statuses = {eligible_for_comparison:"可进入比较",additional_information_required:"须补充信息",not_directly_comparable:"不宜直接比较",not_assessed:"未开展CCER预筛",not_applicable_to_methodology:"不适用所选方法学",evidence_incomplete:"证据尚不完整",proceed_to_documentation:"可继续编制申报材料"};
const triggerNames = {core:"确定性要求",conditional_confirmed:"条件已触发",conditional_unconfirmed:"工程活动待确认"};
let metadata, latestResult = null;
let dataEvidence = {};
let revision = 0;
let latestRequest = 0;
const esc = (v) => String(v ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const options = (values, selected="unconfirmed", names=labels) => values.map(v=>`<option value="${v}" ${v===selected?"selected":""}>${esc(names[v]||v)}</option>`).join("");
function markDirty() {
  revision++;
  latestResult=null;
  $("#dirty").textContent="输入已更新，待重新判定";
  $("#report").hidden=true;
  $("#message").textContent="";
  Language.render($("#dirty"));
}
function factorsHtml() {
  const groups={};
  metadata.factors.forEach(f=>(groups[f.group] ||= []).push(f));
  $("#factor-groups").innerHTML=Object.entries(groups).map(([group,rows])=>`<h3>${esc(group)}</h3>${rows.map(f=>`
    <div class="factor-row" data-code="${f.code}" data-state="unconfirmed">
      <span class="factor-code">${f.code}</span><div><div class="factor-name">${esc(f.name)}</div><div class="trigger">${esc(f.trigger)}</div></div>
      <select class="factor-state" aria-label="${esc(f.name)}适用性">${options(["applicable","not_applicable","unconfirmed"],"unconfirmed",{...labels,unconfirmed:"待确认"})}</select>
      <input class="factor-note" aria-label="${esc(f.name)}判定依据" placeholder="判定依据或待核实事项">
    </div>`).join("")}`).join("");
}
function checksHtml() {
  $("#comparison-checks").innerHTML=metadata.comparison_checks.map(c=>`<label class="check-row"><strong>${comparisonNames[c.id]}相容性</strong><select data-comparison="${c.id}">${options(["yes","no","unconfirmed"],"unconfirmed",{yes:"相容",no:"存在冲突",unconfirmed:"待核实"})}</select></label>`).join("");
  $("#method-checks").innerHTML=metadata.methods[1].checks.map(c=>`<label class="check-row"><strong>${esc(c.clause)} ${esc(c.label_zh)}</strong><select data-method="${c.id}">${options(["yes","no","unconfirmed"],"unconfirmed",{yes:"满足",no:"不满足",unconfirmed:"待核实"})}</select></label>`).join("");
  $("#measure-list").insertAdjacentHTML("beforeend",metadata.measures.map(m=>`<label class="measure-row"><input type="checkbox" value="${m.id}" class="measure-id"><span>${m.id}. ${esc(m.name)}<small>${esc(m.proportion)} · ${esc(m.performance)}</small></span></label>`).join(""));
  $("#activity-checks").innerHTML=Object.entries({demolition:"实际发生拆除",waste:"产生需处理的废物流",reuse:"主张再利用或回收收益"}).map(([k,v])=>`<label class="check-row"><strong>${v}</strong><select data-activity="${k}">${options(["yes","no","unconfirmed"])}</select></label>`).join("");
  $("#standard-table").innerHTML=`<div class="table-wrap"><table class="standard-table"><thead><tr><th>模块</th><th>核算类别</th><th>对应规则</th><th>覆盖方式</th><th>条款</th></tr></thead><tbody>${metadata.standard_coverage.map(r=>`<tr><td>${esc(r.module)}</td><td>${esc(r.category)}</td><td>${esc(r.rules.join("、"))}</td><td>${esc(r.basis)}</td><td>${esc(r.clause)}</td></tr>`).join("")}</tbody></table></div>`;
}
function saveEvidence() {
  $$("[data-data-id]").forEach(row=>{dataEvidence[row.dataset.dataId]={state:row.querySelector("select").value,source:row.querySelector("input").value,note:dataEvidence[row.dataset.dataId]?.note||""};});
}
function payload() {
  saveEvidence();
  const project={};
  $$("#task input").forEach(el=>project[el.id]=el.value);
  return {project,methodology:$("#methodology").value,
    factors:$$(".factor-row").map(r=>({code:r.dataset.code,state:r.querySelector("select").value,note:r.querySelector("input").value})),
    comparison:Object.fromEntries($$("[data-comparison]").map(s=>[s.dataset.comparison,s.value])),
    data_evidence:dataEvidence,
    method_answers:Object.fromEntries($$("[data-method]").map(s=>[s.dataset.method,s.value])),
    measure_ids:$$(".measure-id:checked").map(c=>Number(c.value)),measure_scope:$("#measure-scope").value,
    activities:Object.fromEntries($$("[data-activity]").map(s=>[s.dataset.activity,s.value]))};
}
function inventory(rows) {
  if(!rows.length) {$("#data-requests").innerHTML='<p class="empty">尚无适用规则形成数据要求</p>';return;}
  $("#data-requests").innerHTML=`<div class="table-wrap"><table class="inventory-table"><thead><tr><th>数据项与规则</th><th>支持的核算判断</th><th>候选提供方与材料</th><th>信息状态</th><th>数据来源或代理值依据</th></tr></thead><tbody>${rows.map(r=>`<tr data-data-id="${r.id}"><td>${esc(r.label)}<small>${esc(r.rules.join("、"))}</small></td><td>${r.supported_judgements.map(esc).join("<br>")}</td><td>${r.providers.map(esc).join("<br>")}</td><td><select aria-label="${esc(r.label)}信息状态">${options(["available","missing","unconfirmed"],r.state)}</select></td><td><input aria-label="${esc(r.label)}来源" value="${esc(r.source)}" placeholder="来源、范围或待补事项"></td></tr>`).join("")}</tbody></table></div>`;
  filterData();
}
function filterData() {
  const gaps=$("#data-filter").value==="gaps";
  $$("[data-data-id]").forEach(row=>row.hidden=gaps&&row.querySelector("select").value==="available");
}
function statusPanel(id,heading,obj) {
  const el=$(id);el.className=["not_directly_comparable","not_applicable_to_methodology"].includes(obj.status)?"stop":["eligible_for_comparison","proceed_to_documentation"].includes(obj.status)?"":"warn";
  el.innerHTML=`<h3>${heading}</h3><div class="status-label">${statuses[obj.status]}</div><ul>${obj.reasons.map(r=>`<li>${esc(r)}</li>`).join("")}</ul>`;
}
function results(r) {
  latestResult=r;
  statusPanel("#comparison-status","生命周期方案比较",r.comparison);
  statusPanel("#application-status","CCER准入预筛",r.application);
  $("#metrics").innerHTML=[[r.summary.applicable,"适用规则"],[r.summary.pending,"待确认规则"],[r.summary.data_items,"去重数据项"],[r.summary.missing,"信息缺口"]].map(([n,l])=>`<div class="metric"><strong>${n}</strong><span>${l}</span></div>`).join("");
  for (const [id,items] of [["#joint-results",r.requirements.joint_results],["#rule-conditions",r.requirements.conditions]]) $(id).innerHTML=`<ul>${items.map(s=>`<li>${esc(s)}</li>`).join("")}</ul>`;
  const route=r.ccer_routing;
  $("#routes").innerHTML=route.items.length?`<p class="source-note">确定性信息 ${route.core_count} 类 · 条件信息 ${route.conditional_count} 类 · CCER-06-001-V01</p><div class="table-wrap"><table class="routes-table"><thead><tr><th>信息项</th><th>路径与触发</th><th>生命周期用途</th><th>CCER用途与处理</th><th>提供方与取得阶段</th><th>条款</th></tr></thead><tbody>${route.items.map(i=>`<tr><td>${i.id} ${esc(i.label)}</td><td><span class="route-chip">${esc(i.route)}</span><small>${triggerNames[i.trigger]}</small></td><td>${esc(i.comparison_use)}</td><td>${esc(i.ccer_use)}<small>${esc(i.basis)}</small></td><td>${esc(i.providers.join("、"))}<small>${esc(i.needed_by)}</small></td><td>${esc(i.clause)}</td></tr>`).join("")}</tbody></table></div>`:'<p class="empty">未选择附录A技术措施，无标准化措施信息清单。</p>';
  $("#traces").innerHTML=r.rules.map(rule=>`<div class="trace"><strong>${rule.code} ${esc(rule.name)} · ${rule.state==="unconfirmed"?"待确认":labels[rule.state]}</strong><dl>${[["触发条件",rule.trigger],["联合碳结果",rule.joint_results],["比较条件",rule.conditions],["数据要求",rule.data],["候选提供方",rule.providers],["项目判定依据",rule.note]].map(([k,v])=>`<dt>${k}</dt><dd ${k==="项目判定依据"?"data-verbatim":""}>${esc(v)}</dd>`).join("")}</dl></div>`).join("");
  $("#report").hidden=false;$("#dirty").textContent="";
}
async function evaluate(scroll=false) {
  const currentRevision = revision;
  const request = ++latestRequest;
  const controls=[$("#generate"),$("#evaluate")];controls.forEach(b=>b.disabled=true);
  $("#message").className="";$("#message").textContent="正在判定…";
  Language.render($("#message"));
  try {
    const response=await fetch("/api/evaluate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload())});
    const report=await response.json();
    if (revision !== currentRevision || request !== latestRequest) return;
    if(!response.ok)throw new Error(report.error||"判定失败");
    inventory(report.data_requests);results(report);$("#message").textContent="信息清单已更新";
    Language.render();
    if(scroll)$("#inventory").scrollIntoView({behavior:"smooth"});
  } catch(error) {if (currentRevision===revision && request===latestRequest) {$("#message").className="error";$("#message").textContent=Language.translate(error.message);}}
  finally {if(request===latestRequest) controls.forEach(b=>b.disabled=false);}
}
function applyPreset() {
  const p=metadata.presets[0];dataEvidence={};
  clearFilters();
  $$("#task input").forEach(el=>el.value=p.project[el.id]||"");
  p.factors.forEach(f=>{const row=$(`[data-code="${f.code}"]`);row.querySelector("select").value=f.state;row.dataset.state=f.state;row.querySelector("input").value=f.note;});
  Object.entries(p.comparison).forEach(([k,v])=>$(`[data-comparison="${k}"]`).value=v);
  $("#methodology").value=p.methodology;$("#method-panel").hidden=false;$("#measure-scope").value=p.measure_scope;
  $$(".measure-id").forEach(c=>c.checked=false);
  Object.entries(p.method_answers).forEach(([k,v])=>$(`[data-method="${k}"]`).value=v);
  $$("[data-activity]").forEach(s=>s.value="unconfirmed");
  $("#data-requests").innerHTML="";markDirty();evaluate(false);
}
function clearFilters() {
  $("#factor-search").value="";
  $$(".factor-row").forEach(row=>row.hidden=false);
  $("#data-filter").value="all";
}
function reset() {
  clearFilters();
  dataEvidence={};$$("#task input").forEach(i=>i.value="");
  $$(".factor-row").forEach(r=>{r.dataset.state="unconfirmed";r.querySelector("select").value="unconfirmed";r.querySelector("input").value="";});
  $$("[data-comparison],[data-method],[data-activity]").forEach(s=>s.value="unconfirmed");
  $$(".measure-id").forEach(c=>c.checked=false);$("#measure-scope").value="unconfirmed";$("#methodology").value="none";$("#method-panel").hidden=true;
  $("#data-requests").innerHTML='<p class="empty">尚未形成信息清单</p>';$("#message").textContent="";markDirty();Language.render();
}
function download(name,content,type) {
  const url=URL.createObjectURL(new Blob([content],{type}));const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function csvCell(value) {
  const s=String(value??"");return `"${(/^[\s]*[=+\-@]|^[\t\r]/.test(s)?"'":"")+s.replaceAll('"','""')}"`;
}
function exportCsv() {
  if(!latestResult)return;
  const rows=[["类型","编号","信息项","状态或路径","关联规则","核算判断或CCER处理","提供方","来源或取得阶段"]];
  rows.push(["比较状态","","",statuses[latestResult.comparison.status],"","","",""]);
  rows.push(["CCER状态","","",statuses[latestResult.application.status],"","","",""]);
  latestResult.data_requests.forEach(r=>rows.push(["数据",r.id,r.label,labels[r.state],r.rules.join("|"),r.supported_judgements.join("|"),r.providers.join("|"),r.source]));
  latestResult.ccer_routing.items.forEach(r=>rows.push(["CCER路由",r.id,r.label,r.route,r.rules,r.ccer_use,r.providers.join("|"),r.needed_by]));
  const localized=rows.map(row=>row.map((v,i)=>{
    if(row[0]==="数据" && i===7) return v;
    return String(v).split("|").map(part=>Language.translate(part)).join("|");
  }));
  download("carbon-evidence-report.csv","\uFEFF"+localized.map(r=>r.map(csvCell).join(",")).join("\r\n"),"text/csv;charset=utf-8");
}
document.addEventListener("DOMContentLoaded",async()=>{
  try {
    const response=await fetch("/api/metadata");if(!response.ok)throw new Error("规则数据加载失败");metadata=await response.json();
    $("#version").textContent=metadata.version;$("#rules-hash").textContent="rules "+metadata.data_hashes["rules-current.json"].slice(0,12);
    await Language.load();
    factorsHtml();checksHtml();setupRankingReference();lucide.createIcons();Language.render();
    $$("[data-language]").forEach(b=>b.addEventListener("click",()=>Language.set(b.dataset.language)));
    $("#preset").addEventListener("click",applyPreset);$("#reset").addEventListener("click",reset);
    $("#generate").addEventListener("click",()=>evaluate(true));$("#evaluate").addEventListener("click",()=>evaluate(false));
    $("#methodology").addEventListener("change",()=>$("#method-panel").hidden=$("#methodology").value==="none");
    $("#measure-scope").addEventListener("change",()=>{if($("#measure-scope").value!=="appendix_a")$$(".measure-id").forEach(c=>c.checked=false);});
    $$(".measure-id").forEach(c=>c.addEventListener("change",()=>{if(c.checked)$("#measure-scope").value="appendix_a";}));
    $("#factor-search").addEventListener("input",e=>{const q=e.target.value.trim().toLowerCase();$$(".factor-row").forEach(r=>r.hidden=![r.dataset.code,r.querySelector(".factor-name").textContent,r.querySelector(".trigger").textContent].join(" ").toLowerCase().includes(q));});
    $("#data-filter").addEventListener("change",filterData);
    document.querySelector("main").addEventListener("input",e=>{if(!e.target.closest("#references") && !["factor-search","data-filter"].includes(e.target.id))markDirty();});
    document.querySelector("main").addEventListener("change",e=>{if(!e.target.closest("#references") && !["factor-search","data-filter"].includes(e.target.id))markDirty();if(e.target.matches(".factor-state"))e.target.closest(".factor-row").dataset.state=e.target.value;filterData();});
    $("#export-json").addEventListener("click",()=>latestResult&&download("carbon-evidence-report.json",JSON.stringify(latestResult,null,2),"application/json"));
    $("#export-csv").addEventListener("click",exportCsv);$("#print").addEventListener("click",()=>window.print());
  } catch(e) {$("#message").className="error";$("#message").textContent=e.message;}
});
