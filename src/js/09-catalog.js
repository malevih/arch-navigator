/* ---------- business product catalogue ---------- */
{
const BC=/*@json business-catalog*/null;
const root=el("bc-root"), products=BC.projects, groups=BC.groups, domains=BC.domains;
const byId=new Map(products.map(p=>[p.id,p])), byDomain=new Map(domains.map(d=>[d.id,d]));
const key="archnav-catalog-v1", E=esc;
let raw={};try{raw=JSON.parse(localStorage.getItem(key)||"{}")||{}}catch(e){}
const selected=new Set(raw.version===BC.version&&Array.isArray(raw.selected)?raw.selected.filter(x=>byId.has(x)):[]);
let category="all", domain="", query="", failed=false;
function persist(){try{localStorage.setItem(key,JSON.stringify({version:BC.version,selected:[...selected]}));failed=false}catch(e){failed=true}}
const labels={all:"Все продукты",selected:"Мой набор"};
const categoryName=id=>groups.find(g=>g.id===id)?.name||labels[id]||"";
const counts=()=>domains.map(d=>({...d,count:products.filter(p=>selected.has(p.id)&&p.domains.includes(d.id)).length}));
function visible(){
 const terms=query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
 return products.filter(p=>(category==="all"||category==="selected"&&selected.has(p.id)||p.group===category)&&
  (!domain||p.domains.includes(domain))&&terms.every(t=>[p.title,p.problem,p.question,...p.domains.map(id=>byDomain.get(id).name)].join(" ").toLocaleLowerCase().includes(t)));
}
function renderTabs(){
 el("bc-tabs").innerHTML=[{id:"all",name:labels.all},...groups,{id:"selected",name:labels.selected}].map(g=>{
 const count=g.id==="all"?products.length:g.id==="selected"?selected.size:products.filter(p=>p.group===g.id).length;
 return `<button type="button" data-bc-cat="${g.id}" aria-pressed="${category===g.id}">${E(g.name)} <span>${count}</span></button>`
 }).join("");
}
function renderSummary(){
 const cs=counts(), covered=cs.filter(d=>d.count>0).length;
 el("bc-summary").innerHTML=`<div><span class="lbl">Выбрано проектов</span><b>${selected.size}/${products.length}</b></div>
 <div><span class="lbl">Области знаний в выбранных проектах</span><b data-bc-coverage>${covered}/${domains.length}</b></div>
 <button type="button" class="bc-primary" data-bc-cat="selected">${E(labels.selected)}</button>
 ${failed?`<p class="bc-error">Не удалось сохранить выбор в браузере.</p>`:""}`;
}
function renderCoverage(){
 const div=el("bc-coverage");
 div.hidden=category!=="selected";
 if(div.hidden){div.innerHTML="";return}
 const cs=counts();
 div.innerHTML=`<div class="bc-coverage-head"><h3>Карта покрытия</h3><button type="button" data-bc-reset ${selected.size?"":"disabled"}>Очистить выбор</button></div>
 <p class="mut">Число выбранных проектов, в которых возникает эта инженерная область. Это не оценка освоения темы.</p>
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
 <div class="bc-tags" aria-label="Области знаний">${p.domains.map(id=>`<button type="button" data-bc-domain="${id}" aria-pressed="${domain===id}">${E(byDomain.get(id).name)}</button>`).join("")}</div>
 ${p.id==="inference"?`<p class="bc-ref"><a href="#learning">Открыть существующий пилот по транскрипции</a></p>`:""}
 </article>`).join("");
}
function render(){
 renderTabs();renderSummary();renderCoverage();renderCards();el("bc-domain").value=domain;
}
function open(cat){
 category=cat;domain="";query="";el("bc-search").value="";render();
}
root.innerHTML=`<div id="bc-summary" class="bc-summary" aria-live="polite"></div>
 <nav id="bc-tabs" class="bc-tabs" aria-label="Категории продуктов"></nav>
 <section id="bc-coverage" class="bc-coverage" hidden></section>
 <div class="bc-filters"><label><span class="lbl">Поиск по каталогу</span><input id="bc-search" type="search" placeholder="Название или инженерная проблема"></label>
 <label><span class="lbl">Область знаний</span><select id="bc-domain"><option value="">Все области</option>${domains.map(d=>`<option value="${d.id}">${E(d.name)}</option>`).join("")}</select></label>
 <span class="lbl" id="bc-count" aria-live="polite"></span></div>
 <div class="bc-grid" id="bc-list"></div>`;
root.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b)return;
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
 const p=byId.get(String(id).replace(/^bc-/,""));if(!p)return;
 open(p.group);el("bc-"+p.id)?.focus({preventScroll:true});el("bc-"+p.id)?.scrollIntoView({block:"start"});
};
for(const p of products){
 const x=p.title+" "+p.problem+" "+p.question+" "+p.domains.map(d=>byDomain.get(d).name).join(" ");
 IX.push({t:"catalog",id:"bc-"+p.id,n:p.title,x,lx:x.toLowerCase()});
}
render();
}
