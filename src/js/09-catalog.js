/* ---------- business product catalogue ---------- */
{
const BC=/*@json business-catalog*/null;
const root=el("bc-root"), products=BC.projects, groups=BC.groups, domains=BC.domains;
const byId=new Map(products.map(p=>[p.id,p])), byDomain=new Map(domains.map(d=>[d.id,d]));
const M=knowledgeModel, productDomains=new Map(products.map(p=>[p.id,M.directDomains(p.id)]));
const key="archnav-catalog-v1", E=esc;
let raw={};try{raw=JSON.parse(localStorage.getItem(key)||"{}")||{}}catch(e){}
const selected=new Set(raw.version===BC.version&&Array.isArray(raw.selected)?raw.selected.filter(x=>byId.has(x)):[]);
let category="all", domain="", query="", failed=false, answerId="";
let kgScope="all", kgDomain="", kgLevel="", kgQuery="", kgDirect=false, kgActive="";
function persist(){try{localStorage.setItem(key,JSON.stringify({version:BC.version,selected:[...selected]}));failed=false}catch(e){failed=true}}
const labels={all:"Все продукты",selected:"Мой набор",knowledge:"Все темы"};
const levelNames={foundation:"Основы",mechanism:"Механизмы",engineering:"Инженерия"};
const categoryName=id=>groups.find(g=>g.id===id)?.name||labels[id]||"";
const counts=()=>domains.map(d=>({...d,count:products.filter(p=>selected.has(p.id)&&productDomains.get(p.id).includes(d.id)).length}));
function visible(){
 const terms=query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
 return products.filter(p=>(category==="all"||category==="selected"&&selected.has(p.id)||p.group===category)&&
  (!domain||productDomains.get(p.id).includes(domain))&&terms.every(t=>[p.title,p.problem,p.question,...productDomains.get(p.id).map(id=>byDomain.get(id).name)].join(" ").toLocaleLowerCase().includes(t)));
}
function renderTabs(){
 el("bc-tabs").innerHTML=[{id:"all",name:labels.all},...groups,{id:"selected",name:labels.selected},{id:"knowledge",name:labels.knowledge}].map(g=>{
 const count=g.id==="all"?products.length:g.id==="selected"?selected.size:g.id==="knowledge"?M.topics.size:products.filter(p=>p.group===g.id).length;
 return `<button type="button" data-bc-cat="${g.id}" aria-pressed="${category===g.id}">${E(g.name)} <span>${count}</span></button>`
 }).join("");
}
function renderSummary(){
 const cs=counts(), covered=cs.filter(d=>d.count>0).length;
 el("bc-summary").innerHTML=`<div><span class="lbl">Выбрано проектов</span><b>${selected.size}/${products.length}</b></div>
 <div><span class="lbl">Области знаний в выбранных проектах</span><b data-bc-coverage>${covered}/${domains.length}</b></div>
 <div class="bc-summary-actions"><button type="button" class="bc-primary" data-bc-cat="selected">${E(labels.selected)}</button><button type="button" data-kg-scope="all">${E(labels.knowledge)}</button><button type="button" data-kg-foundations>${E(levelNames.foundation)} · ${M.order.filter(t=>t.level==="foundation").length}</button></div>
 ${failed?`<p class="bc-error">Не удалось сохранить выбор в браузере.</p>`:""}`;
}
function renderCoverage(){
 const div=el("bc-coverage");
 div.hidden=category!=="selected";
 if(div.hidden){div.innerHTML="";return}
 const cs=counts();
 div.innerHTML=`<div class="bc-coverage-head"><h3>Карта покрытия</h3><div class="bc-summary-actions"><button type="button" data-kg-scope="selected">Темы набора · ${M.scope([...selected]).all.size}</button><button type="button" data-bc-reset ${selected.size?"":"disabled"}>Очистить выбор</button></div></div>
 <p class="mut">Число проектов с прямыми связями в этой области. Зависимости и освоение не учитываются.</p>
 <div class="bc-domain-grid">${cs.map(d=>`<button type="button" data-bc-domain="${d.id}" aria-pressed="${domain===d.id}" class="${d.count?"bc-covered":"bc-missing"}"><span>${E(d.name)}</span><b>${d.count}</b></button>`).join("")}</div>
 ${domain?`<button type="button" data-bc-domain="">Сбросить фильтр области</button>`:""}`;
}
function renderCards(){
 const items=visible(), list=el("bc-list");
 el("bc-count").textContent=items.length+" / "+products.length;
 if(!items.length){
  list.innerHTML=`<div class="bc-empty"><p>${category==="selected"&&!selected.size?"Ничего не выбрано. Добавь проекты из каталога.":"Нет проектов с такими фильтрами."}</p><button type="button" data-bc-clear>Вернуться ко всем продуктам</button></div>`;return;
 }
 list.innerHTML=items.map(p=>`<article class="bc-card" id="bc-${p.id}" tabindex="-1">
 <div class="bc-card-top"><span class="lbl">${E(categoryName(p.group))}</span><button type="button" class="bc-select" data-bc-select="${p.id}" aria-pressed="${selected.has(p.id)}">${selected.has(p.id)?"✓ В наборе":"+ Выбрать"}</button></div>
 <h3>${E(p.title)}</h3><p>${E(p.problem)}</p>
 <div class="bc-question"><span class="lbl">Инженерный вопрос</span><p>${E(p.question)}</p></div>
 <div class="bc-tags" aria-label="Области знаний">${productDomains.get(p.id).map(id=>`<button type="button" data-bc-domain="${id}" aria-pressed="${domain===id}">${E(byDomain.get(id).name)}</button>`).join("")}</div>
 ${productAnswers.has(p.id)?`<p class="bc-ref"><a href="#catalog/product-${p.id}" data-go-tab="catalog" data-go-id="pa-${p.id}">Ответ на этот вопрос по шагам</a></p>`:""}
 <button type="button" class="bc-topic-open" data-kg-scope="${p.id}">Темы проекта · ${M.scope([p.id]).all.size}</button>
 ${p.id==="inference"?`<p class="bc-ref"><a href="#learning">Открыть существующий пилот по транскрипции</a></p>`:""}
 ${p.id==="bank"?`<p class="bc-ref"><a href="#learning/bank" data-go-tab="learning" data-go-id="bp-start">Пройти учебный банковский перевод</a></p>`:""}
 </article>`).join("");
}
function render(){
 renderTabs();renderSummary();renderCoverage();
 el("bc-product-view").hidden=category==="knowledge"||category==="answer";el("kg-view").hidden=category!=="knowledge";el("pa-view").hidden=category!=="answer";
 if(category==="answer"){el("pa-view").innerHTML=productAnswerHTML(byId.get(answerId));return}
 if(category==="knowledge")renderKnowledge(true);else{renderCards();el("bc-domain").value=domain}
}
function open(cat){
 if(tabOf()==="catalog")history.replaceState(null,"","#catalog");
 if(cat==="knowledge"){openKnowledge("all");return}category=cat;domain="";query="";el("bc-search").value="";
render();
}
root.innerHTML=`<div id="bc-summary" class="bc-summary" aria-live="polite"></div>
 <nav id="bc-tabs" class="bc-tabs" aria-label="Категории продуктов"></nav>
 <section id="bc-coverage" class="bc-coverage" hidden></section>
 <div id="bc-product-view"><div class="bc-filters"><label><span class="lbl">Поиск по каталогу</span><input id="bc-search" type="search" placeholder="Название или инженерная проблема"></label>
 <label><span class="lbl">Область знаний</span><select id="bc-domain"><option value="">Все области</option>${domains.map(d=>`<option value="${d.id}">${E(d.name)}</option>`).join("")}</select></label>
 <span class="lbl" id="bc-count" aria-live="polite"></span></div>
 <div class="bc-grid" id="bc-list"></div></div><section id="kg-view" hidden></section><section id="pa-view" hidden></section>`;
const kgIds=()=>kgScope==="all"?products.map(p=>p.id):kgScope==="selected"?[...selected]:[kgScope];
const kgScopeLabel=()=>kgScope==="all"?labels.knowledge:kgScope==="selected"?labels.selected:byId.get(kgScope)?.title||"";
function kgVisible(){
 const {direct,all}=M.scope(kgIds()), allowed=kgDirect?direct:all;
 const terms=kgQuery.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
 return {direct,all,items:M.order.filter(t=>allowed.has(t.id)&&(!kgDomain||kgDomain===t.domain)&&(!kgLevel||kgLevel===t.level)&&terms.every(x=>[t.title,t.summary,t.outcome,byDomain.get(t.domain).name].join(" ").toLocaleLowerCase().includes(x)))};
}
const kgButton=(id,label=M.topics.get(id).title)=>`<button type="button" data-kg-topic="${id}">${E(label)}</button>`;
function relatedRows(edges,kind,id){
 return edges.length?`<ul class="kg-rel-list">${edges.map(e=>{const other=e.source===id?e.target:e.source;const type=e.type==="tradeoff"?"Компромисс":e.type==="complements"?"Дополняет":"";
 return `<li>${kgButton(other)}${kind==="semantic"?`<span class="kg-type">${E(type)}</span>`:""}<p>${E(e.reason)}</p></li>`
 }).join("")}</ul>`:`<p class="mut">Нет прямых связей</p>`;
}
function refLinks(t){
 return t.references.map(id=>{
  const s=el(id);if(!s)return "";
  if(id.startsWith("lp-"))return `<a href="#learning" data-go-tab="learning" data-go-id="${id}">${E(s.querySelector("b")?.textContent||s.textContent.trim())}</a>`;
  const h=s.querySelector("h3,h2");if(!h)return "";const copy=h.cloneNode(true);copy.querySelectorAll("button").forEach(b=>b.remove());
  return `<a href="#${s.closest(".tp").id.slice(4)}" data-go-tab="${s.closest(".tp").id.slice(4)}" data-go-id="${id}">${E(copy.textContent.trim())}</a>`;
 }).filter(Boolean).join(" · ");
}
function sourceRows(t){
 return `<ul class="kg-sources">${t.sourceIds.map(id=>{const s=M.sources.get(id);return `<li><a href="${E(s.url)}" target="_blank" rel="noopener noreferrer">${E(s.title)}</a><small>${s.kind==="framework"?"Ориентир программы":"Материал для чтения"}</small></li>`}).join("")}</ul>`;
}
function renderKnowledgeDetail(){
 const t=M.topics.get(kgActive), pane=el("kg-detail");if(!t){pane.innerHTML=`<p class="mut">Выбери тему для просмотра связей.</p>`;return}
 const ids=new Set(kgIds()), uses=M.byTopic.get(t.id), current=uses.filter(l=>ids.has(l.project)), other=uses.filter(l=>!ids.has(l.project));
 const pilot=bankPilot.lessons.filter(l=>l.topics.some(x=>x.id===t.id));
 const rows=ls=>`<ul class="kg-rel-list">${ls.map(l=>`<li><button type="button" data-kg-project="${l.project}">${E(byId.get(l.project).title)}</button><p>${E(l.reason)}</p></li>`).join("")}</ul>`;
 pane.innerHTML=`<span class="lbl">${E(byDomain.get(t.domain).name)} · ${E(levelNames[t.level])}</span><h3>${E(t.title)}</h3>
 <p class="kg-description">${E(t.summary)}</p>
 ${dictionaryTopicTermsHTML(t.id)}
 ${renderTopicLesson(t)}
 <div class="kg-outcome"><b>Что нужно уметь после темы</b><p>${E(t.outcome)}</p></div>
 ${M.incoming.get(t.id).length?`<details class="kg-part" open><summary>Обязательные темы · ${M.incoming.get(t.id).length}</summary>${relatedRows(M.incoming.get(t.id),"prereq",t.id)}</details>`:`<p class="kg-root">Можно начать с этой темы.</p>`}
 ${M.outgoing.get(t.id).length?`<details class="kg-part"><summary>Какие темы опираются на неё · ${M.outgoing.get(t.id).length}</summary>${relatedRows(M.outgoing.get(t.id),"next",t.id)}</details>`:""}
 ${M.semantic.get(t.id).length?`<details class="kg-part"><summary>Полезные связи и компромиссы · ${M.semantic.get(t.id).length}</summary>${relatedRows(M.semantic.get(t.id),"semantic",t.id)}</details>`:""}
 <details class="kg-part" open><summary>Прямое применение в проектах · ${current.length}</summary>${current.length?rows(current):`<p class="mut">В этом наборе тема нужна как предварительное знание.</p>`}</details>
 ${other.length?`<details class="kg-part"><summary>Применение в других проектах · ${other.length}</summary>${rows(other)}</details>`:""}
 ${pilot.length?`<details class="kg-part" open><summary>Разбор на банковском переводе</summary><ul class="kg-rel-list">${pilot.map(l=>`<li><a href="#learning/bank/${l.id}" data-go-tab="learning" data-go-id="bp-${l.id}">${E(l.title)}</a><p>${E(l.topics.find(x=>x.id===t.id).reason)}</p></li>`).join("")}</ul></details>`:""}
 ${t.references.length?`<p class="kg-ref"><b>Связанные материалы справочника:</b> ${refLinks(t)}</p>`:""}
 <details class="kg-part kg-resources"><summary>Общие источники и справка · ${t.sourceIds.length}</summary>${sourceRows(t)}</details>`;
}
function renderKnowledgeList(){
 const {direct,all,items}=kgVisible();
 el("kg-totals").innerHTML=`<b>${E(kgScopeLabel())}</b><span>${"Прямое применение:"} ${direct.size} · ${"Предварительные темы:"} ${all.size-direct.size}</span><span>${"Найдено:"} ${items.length}</span>`;
 if(!items.some(t=>t.id===kgActive))kgActive=items[0]?.id||"";
 el("kg-list").innerHTML=items.length?items.map((t,i)=>`<button type="button" id="kg-${t.id}" data-kg-topic="${t.id}" aria-current="${t.id===kgActive?"true":"false"}"><span class="kg-order">${i+1}</span><span><b>${E(t.title)}</b><small>${E(levelNames[t.level])} · ${direct.has(t.id)?"Прямая тема":"Зависимость"}</small></span></button>`).join(""):`<p class="mut">${kgScope==="selected"&&!selected.size?"Выбери проекты в каталоге.":"Нет тем с такими фильтрами."}</p>`;
 renderKnowledgeDetail();
 const list=el("kg-list"), current=list.querySelector('[aria-current="true"]');
 if(current){const a=current.getBoundingClientRect(),b=list.getBoundingClientRect();if(a.bottom>b.bottom)list.scrollTop+=a.bottom-b.bottom;else if(a.top<b.top)list.scrollTop-=b.top-a.top}
}
function renderKnowledge(init){
 const view=el("kg-view");
 if(init){
  view.innerHTML=`<div class="kg-controls"><label><span class="lbl">Проект или набор</span><select id="kg-scope"><option value="all">Все проекты</option><option value="selected">${E(labels.selected)}</option>${products.map(p=>`<option value="${p.id}">${E(p.title)}</option>`).join("")}</select></label>
  <label><span class="lbl">Область знаний</span><select id="kg-domain"><option value="">Все области</option>${domains.map(d=>`<option value="${d.id}">${E(d.name)}</option>`).join("")}</select></label>
  <label><span class="lbl">Уровень темы</span><select id="kg-level"><option value="">Все уровни</option>${Object.entries(levelNames).map(([id,n])=>`<option value="${id}">${E(n)}</option>`).join("")}</select></label>
  <label><span class="lbl">Найти тему</span><input type="search" id="kg-query" placeholder="Например, транзакции"></label>
  <label class="kg-check"><input type="checkbox" id="kg-direct">Только темы прямого применения</label></div>
  <div class="kg-totals" id="kg-totals" aria-live="polite"></div><div class="kg-layout"><nav class="kg-list" id="kg-list" aria-label="Темы в порядке зависимостей"></nav><article class="kg-detail" id="kg-detail" tabindex="-1"></article></div>`;
  el("kg-scope").value=kgScope;el("kg-domain").value=kgDomain;el("kg-level").value=kgLevel;el("kg-query").value=kgQuery;el("kg-direct").checked=kgDirect;
 }
 renderKnowledgeList();
}
function openKnowledge(scope="all",topic="",level=""){
 if(!topic&&tabOf()==="catalog")history.replaceState(null,"","#catalog");
 category="knowledge";kgScope=scope==="selected"||byId.has(scope)?scope:"all";kgDomain="";kgLevel=level;kgQuery="";kgDirect=false;kgActive=M.topics.has(topic)?topic:"";render();
 if(topic)el("kg-detail")?.scrollIntoView({block:"start"});
}
function focusTopic(id){
 if(!M.topics.has(id))return;
 history.replaceState(null,"","#catalog/"+id);
 if(!kgVisible().items.some(t=>t.id===id)){
  if(!M.scope(kgIds()).all.has(id))kgScope="all";
  kgDomain="";kgLevel="";kgQuery="";kgDirect=false;
  kgActive=id;renderKnowledge(true);
 }else{kgActive=id;renderKnowledgeList()}
 el("kg-detail")?.focus({preventScroll:true});
 if(innerWidth<800)el("kg-detail")?.scrollIntoView({block:"start"});
}
function openProject(id){
 const p=byId.get(id);if(!p)return;open(p.group);
 el("bc-"+id)?.focus({preventScroll:true});el("bc-"+id)?.scrollIntoView({block:"start"});
}
root.addEventListener("input",e=>{if(e.target.id==="kg-query"){kgQuery=e.target.value;renderKnowledgeList()}});
root.addEventListener("change",e=>{
 const x=e.target;
 if(x.id==="kg-scope"){kgScope=x.value;kgActive="";renderKnowledgeList()}
 if(x.id==="kg-domain"){kgDomain=x.value;renderKnowledgeList()}
 if(x.id==="kg-level"){kgLevel=x.value;renderKnowledgeList()}
 if(x.id==="kg-direct"){kgDirect=x.checked;renderKnowledgeList()}
});
root.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b)return;
 if(b.hasAttribute("data-kg-foundations")){openKnowledge("all","","foundation");el("kg-view")?.scrollIntoView({block:"start"});return}
 if(b.hasAttribute("data-kg-scope")){openKnowledge(b.dataset.kgScope);el("kg-view")?.scrollIntoView({block:"start"});return}
 if(b.hasAttribute("data-kg-topic")){focusTopic(b.dataset.kgTopic);return}
 if(b.hasAttribute("data-kg-project")){openProject(b.dataset.kgProject);return}
 if(b.hasAttribute("data-bc-cat")){open(b.dataset.bcCat);root.querySelector('[data-bc-cat="'+category+'"]')?.focus({preventScroll:true});return}
 if(b.hasAttribute("data-bc-clear")){open("all");return}
 if(b.hasAttribute("data-bc-reset")){
  if(selected.size&&!confirm("Убрать все проекты из выбранного набора?"))return;
  selected.clear();persist();render();return;
 }
 if(b.hasAttribute("data-bc-domain")){
  const d=b.dataset.bcDomain;domain=domain===d?"":d;render();el("bc-domain").focus({preventScroll:true});return;
 }
 if(b.hasAttribute("data-bc-select")){
  const id=b.dataset.bcSelect;if(!byId.has(id))return;
  selected.has(id)?selected.delete(id):selected.add(id);persist();render();
  (root.querySelector('[data-bc-select="'+id+'"]')||el("bc-summary")?.querySelector("button"))?.focus({preventScroll:true});
 }
});
el("bc-search").addEventListener("input",e=>{query=e.target.value;renderCards()});
el("bc-domain").addEventListener("change",e=>{domain=e.target.value;renderCoverage();renderCards()});
catalogOpen=id=>{
 const product=String(id).match(/^pa-(.+)$/)?.[1];
 if(product){if(!productAnswers.has(product))return;history.replaceState(null,"","#catalog/product-"+product);answerId=product;category="answer";render();el("pa-"+product).focus({preventScroll:true});el("pa-"+product).scrollIntoView({block:"start"});return}
 if(String(id).startsWith("kg-")){const [topic,q]=String(id).slice(3).split("--");if(!M.topics.has(topic))return;history.replaceState(null,"","#catalog/"+topic+(q?"/"+q:""));openKnowledge("all",topic);if(q)focusTopicQuestion(topic,q);return}
 openProject(String(id).replace(/^bc-/,""));
};
for(const p of products){
 const x=p.title+" "+p.problem+" "+p.question+" "+productDomains.get(p.id).map(d=>byDomain.get(d).name).join(" ");
 IX.push({t:"catalog",id:"bc-"+p.id,n:p.title,x,lx:x.toLowerCase()});
}
for(const [id,a] of productAnswers){
 const p=byId.get(id),x=[p.title,p.question,a.scenario,...a.answer,...a.steps.flatMap(s=>[s.title,s.text,s.breaks,s.guard]),...a.failures.flatMap(f=>[f.symptom,f.cause,f.guard]),...a.asks.flatMap(q=>[q.question,q.answer])].join(" ");
 IX.push({t:"catalog",id:"pa-"+id,n:p.title+": "+p.question,x,lx:x.toLowerCase()});
}
for(const t of M.order){const x=t.title+" "+t.summary+" "+byDomain.get(t.domain).name;IX.push({t:"catalog",id:"kg-"+t.id,n:t.title,x,lx:x.toLowerCase()})}
render();
catalogRouteSync=()=>{const match=location.hash.match(/^#catalog\/([a-z0-9-]+)(?:\/([a-z0-9-]+))?$/);if(match?.[1].startsWith("product-")&&productAnswers.has(match[1].slice(8))){catalogOpen("pa-"+match[1].slice(8));return true}if(!match||!M.topics.has(match[1]))return false;catalogOpen("kg-"+match[1]+(match[2]?"--"+match[2]:""));return true};
if(tabOf()==="catalog")catalogRouteSync();
}
