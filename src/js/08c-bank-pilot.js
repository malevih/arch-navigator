/* ---------- bank transfer: canonical topic applications and written self-review ---------- */
const bankPilot=/*@json bank-pilot*/null;
const bankWords=/*@json bank-words*/null;
{
const P=bankPilot, lessons=P.lessons, byId=new Map(lessons.map(l=>[l.id,l])),
 sources=new Map(P.sources.map(s=>[s.id,s])), root=el("bp-root"), audio=el("lp-root"), nav=el("learning-pilots"), audioOpen=learningOpen, E=esc;
const storageKey="archnav-bank-pilot-v1";
const object=v=>v&&typeof v==="object"&&!Array.isArray(v)?v:{};
const text=(v,max=2500)=>typeof v==="string"?v.slice(0,max):"";
const ratings={clear:"Понял",partial:"Частично",unclear:"Не понял"};
const feedbackTypes={shallow:"Не хватает глубины",missing:"Не хватает предпосылки",example:"Нужен пример",question:"Неясный вопрос",verbose:"Слишком много текста",link:"Непонятная связь",other:"Другое"};
const stages={foundation:"Основы",mechanism:"Механизмы",engineering:"Инженерия"};
const questionTypes=["Understand","Explore","Engineer"];
const qid=(l,i)=>l.id+"-"+i;
const level=(q,i)=>q.level??i; /* ID stays positional: saved answers depend on it */
let data={};try{data=object(JSON.parse(localStorage.getItem(storageKey)||"{}"))}catch(e){}
if(data.version!==P.version)data={};
const state={version:P.version,selected:byId.has(data.selected)?data.selected:lessons[0].id,answers:{},feedback:{}};
for(const l of lessons){
 for(let i=0;i<l.questions.length;i++){
  const id=qid(l,i), a=object(object(data.answers)[id]), draft=text(a.draft), first=text(a.first);
  if(draft.trim()||first.trim())state.answers[id]={draft,first,revealed:Boolean(a.revealed===true&&first.trim()&&draft.trim()),rating:typeof a.rating==="string"&&Object.hasOwn(ratings,a.rating)&&a.revealed===true&&first.trim()&&draft.trim()?a.rating:""};
 }
 const f=object(object(data.feedback)[l.id]), kind=typeof f.kind==="string"&&Object.hasOwn(feedbackTypes,f.kind)?f.kind:"", note=text(f.note,1500);
 if(kind||note)state.feedback[l.id]={kind,note};
}
let active=state.selected, failed=false;
function persist(){state.selected=active;try{localStorage.setItem(storageKey,JSON.stringify(state));failed=false}catch(e){failed=true}}
const isReviewed=l=>l.questions.every((_,i)=>Boolean(state.answers[qid(l,i)]?.rating));
const needsReview=l=>l.questions.some((_,i)=>["partial","unclear"].includes(state.answers[qid(l,i)]?.rating));
const status=l=>isReviewed(l)?needsReview(l)?"Есть вопросы":"Самопроверка завершена":l.questions.some((_,i)=>state.answers[qid(l,i)]?.draft.trim())?"В процессе":"Не начато";
function routeHash(){return "#learning/bank/"+active}
function setPilot(bank){root.hidden=!bank;audio.hidden=bank;nav.querySelectorAll("[data-pilot]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.pilot===(bank?"bank":"audio"))))}
function activate(id,scroll=false){
 if(byId.has(id))active=id;
 setPilot(true);persist();
 history.replaceState(null,"",routeHash());render();
 if(scroll){el("bp-lesson").focus({preventScroll:true});el("bp-lesson").scrollIntoView({block:"start"})}
}
learningRouteSync=()=>{
 const match=location.hash.match(/^#learning\/bank(?:\/([a-z-]+))?$/);
 if(match)activate(match[1]);else setPilot(false);
};
learningOpen=id=>{
 if(String(id).startsWith("bp-")){activate(String(id).slice(3),true);return}
 setPilot(false);audioOpen(id);
};
nav.addEventListener("click",e=>{
 const b=e.target.closest("[data-pilot]");if(!b)return;
 if(b.dataset.pilot==="bank")activate(active);else{history.replaceState(null,"","#learning");setPilot(false)}
});
const topicLink=t=>`<a href="#catalog" data-go-tab="catalog" data-go-id="kg-${t.id}">${E(knowledgeModel.topics.get(t.id).title)}</a>`;
/* forms: "проводк*|проводок"; the star allows any ending. An all-caps form (CHECK, POST) must match its case, others allow a capital first letter. */
const wordForm=f=>{
 const safe=t=>t.replace(/[.+?^${}()[\]\\]/g,"\\$&").replace(/\*/g,"[\\p{L}’']*"), first=f[0];
 return f===f.toUpperCase()||first===first.toUpperCase()?safe(f):"["+first+first.toUpperCase()+"]"+safe(f.slice(1));
};
const words=bankWords.words.map(w=>({...w,re:new RegExp("(?<![\\p{L}\\p{N}_])(?:"+w.forms.split("|").map(wordForm).join("|")+")(?![\\p{L}\\p{N}_])","u")})), wordById=new Map(words.map(w=>[w.id,w]));
function linked(s){
 const hits=words.map(w=>[w.re.exec(s),w.id]).filter(h=>h[0]).sort((a,b)=>a[0].index-b[0].index||b[0][0].length-a[0][0].length);
 let html="",at=0;
 for(const [m,id] of hits){
  if(m.index<at)continue;
  html+=E(s.slice(at,m.index))+`<button type="button" class="bp-word" data-bp-word="${id}">${E(m[0])}</button>`;at=m.index+m[0].length;
 }
 return html+E(s.slice(at));
}
function openWord(id){
 const w=wordById.get(id),dlg=el("dlg");
 el("dlg-body").innerHTML=`<p class="cdn">Слово из урока</p><h2 id="dlg-h" tabindex="-1">${E(w.term)}</h2><p>${linked(w.meaning)}</p>${questionRelations(w)}${w.dict?`<p><button type="button" class="dlink" data-dopen="${w.dict}">Подробнее в словаре</button></p>`:""}`;
 if(!dlg.open)dlg.showModal();
 dlg.scrollTop=0;el("dlg-h").focus();
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-bp-word]");if(b)openWord(b.dataset.bpWord)});
function asksHTML(l){
 const asks=bankWords.asks[l.id], main=asks.filter(a=>a.main), rest=asks.filter(a=>!a.main);
 const list=xs=>xs.map(a=>`<details class="tl-question"><summary>${E(a.question)}</summary><div class="tl-answer"><p>${linked(a.answer)}</p>${questionRelations(a)}</div></details>`).join("");
 return `<section class="bp-asks"><h4>Вопросы к тексту: главное</h4><p class="mut">Начни с этих вопросов. Подчёркнутое слово открывает своё значение.</p>${list(main)}<details class="bp-more"><summary>Остальные вопросы: ${rest.length}</summary>${list(rest)}</details></section>`;
}
function questionHTML(l,i){
 const q=l.questions[i],id=qid(l,i),a=state.answers[id]||{},shown=a.revealed&&a.draft?.trim(),rating=a.rating;
 return `<section class="bp-question" id="bp-q-${id}">
 <div class="bp-qheader"><span class="lbl">${questionTypes[level(q,i)]}</span>${rating?`<span class="bp-rating-text">${E(ratings[rating])}</span>`:""}</div>
 <h4 id="bp-prompt-${id}">${linked(q.prompt)}</h4>
 <textarea id="bp-answer-${id}" aria-labelledby="bp-prompt-${id}" data-bp-answer="${id}" maxlength="2500" rows="3" placeholder="Ответь своими словами, не подглядывая.">${E(a.draft||"")}</textarea>
 <button type="button" data-bp-reveal="${id}" ${a.draft?.trim()?"":"disabled"}>${shown?"Эталон открыт":"Сверить ответ"}</button>
 ${shown?`<div class="bp-answer"><b>Критерии ответа</b><p>${linked(q.answer)}</p>
 <p class="mut">Отметь своё понимание, а не совпадение формулировок.</p>
 <div class="bp-ratings" role="group" aria-label="Самооценка">${Object.entries(ratings).map(([k,v])=>`<button type="button" data-bp-rate="${id}" data-rating="${k}" aria-pressed="${rating===k}">${E(v)}</button>`).join("")}</div></div>`:""}
 </section>`;
}
function summaryHTML(){
 const answered=lessons.flatMap(l=>l.questions.map((_,i)=>state.answers[qid(l,i)])).filter(a=>a?.rating).length, total=lessons.reduce((n,l)=>n+l.questions.length,0), reviewed=lessons.filter(isReviewed).length, revisit=lessons.filter(needsReview).length, next=lessons.find(l=>!isReviewed(l))||lessons.find(needsReview);
 return `<div class="bp-summary" aria-live="polite"><div><span class="lbl">Самооценки</span><b data-bp-score>${answered}/${total}</b></div><div><span class="lbl">Темы проверены</span><b>${reviewed}/${lessons.length}</b></div><div><span class="lbl">Требуют повторения</span><b>${revisit}</b></div><div class="bp-summary-actions">${next?`<button type="button" class="bp-primary" data-bp-open="${next.id}">Продолжить</button>`:""}<button type="button" data-bp-export>Экспорт ответов</button></div></div>${failed?`<p class="bp-error">Не удалось сохранить прогресс в браузере. Экспортируй ответы.</p>`:""}`;
}
function mapHTML(){return Object.entries(stages).map(([s,name])=>`<div class="bp-stage"><h3>${E(name)}</h3>${lessons.filter(l=>l.stage===s).map(l=>`<button type="button" data-bp-open="${l.id}" aria-current="${l.id===active?"step":"false"}"><span><b>${E(l.title)}</b><small>${E(status(l))}</small></span><span class="bp-dot ${isReviewed(l)?needsReview(l)?"bp-revisit":"bp-done":""}" aria-hidden="true"></span></button>`).join("")}</div>`).join("")}
function linksHTML(l){
 const next=lessons.filter(x=>x.requires.some(r=>r.id===l.id));
 return `<details class="bp-links"><summary>Связи и источники</summary>
 <h4>Опоры маршрута</h4>${l.requires.length?`<ul>${l.requires.map(r=>`<li><button type="button" data-bp-open="${r.id}">${E(byId.get(r.id).title)}</button> — ${E(r.why)}</li>`).join("")}</ul>`:`<p class="mut">Начальная тема</p>`}
 ${next.length?`<h4>Следующие зависимые темы</h4><ul>${next.map(n=>`<li><button type="button" data-bp-open="${n.id}">${E(n.title)}</button> — ${E(n.requires.find(r=>r.id===l.id).why)}</li>`).join("")}</ul>`:""}
 <h4>Применение знаний</h4><ul>${l.topics.map(t=>`<li>${topicLink(t)} — ${E(t.reason)}</li>`).join("")}</ul>
 <h4>Дополнительное чтение</h4><ul>${l.sources.map(id=>{const s=sources.get(id);return `<li><a href="${E(s.url)}" target="_blank" rel="noopener noreferrer">${E(s.title)}</a></li>`}).join("")}</ul>
 </details>`;
}
function render(){
 const l=byId.get(active),idx=lessons.indexOf(l),f=state.feedback[l.id]||{};
 root.innerHTML=`<section class="bp-overview"><h3>${E(P.title)}</h3><p>${linked(P.scenario)}</p><p class="mut">Ответы и самооценки остаются в браузере. Не вводи реальные банковские данные. Экспорт можно отправить на ревью.</p><a href="#catalog" data-go-tab="catalog" data-go-id="bc-bank">Проект и граф знаний</a></section>
 <div id="bp-summary">${summaryHTML()}</div><div class="bp-layout"><nav id="bp-map" class="bp-map" aria-label="Последовательность банковского маршрута">${mapHTML()}</nav>
 <article class="bp-lesson" id="bp-lesson" tabindex="-1"><span class="lbl">${E(stages[l.stage])} · ${idx+1}/${lessons.length}</span><h3>${linked(l.title)}</h3>
 <section class="tl-route-topics"><h4>Сначала изучи основы этого шага</h4><ul>${l.topics.map(t=>`<li>${topicLessonLink(t.id)} <small>${E(t.reason)} · ${topicLessons.has(t.id)?"Разбор с ответами":"Карта темы; разбор не готов"}</small></li>`).join("")}</ul></section>
 <div class="bp-model"><p><b>Что это</b> — ${linked(l.what)}</p><p><b>Зачем</b> — ${linked(l.why)}</p><p><b>Что нужно уметь после шага</b> — ${linked(l.outcome)}</p></div>
 <h4>Как работает</h4><ol class="bp-mechanism">${l.mechanism.map(m=>`<li>${linked(m)}</li>`).join("")}</ol>
 <div class="bp-example"><h4>Разобранный пример</h4><p>${linked(l.example)}</p></div>
 ${l.id==="money"?moneyLabHTML():l.id==="runtime"?runtimeLabHTML():l.id==="ledger"?ledgerLabHTML():l.id==="transaction"?transactionPracticeHTML():""}
 ${l.failures?`<section class="bp-failures"><h4>Что всплывает поздно</h4><ul>${l.failures.map(f=>`<li><p><b>${linked(f.symptom)}</b></p><p><b>Причина</b> — ${linked(f.cause)}</p><p><b>Как не допустить</b> — ${linked(f.guard)}</p></li>`).join("")}</ul></section>`:""}
 <p class="bp-boundary"><b>Граница применимости</b> — ${linked(l.boundary)}</p>
 ${asksHTML(l)}
 ${linksHTML(l)}
 <h4>Проверь понимание</h4><div class="bp-questions">${l.questions.map((q,i)=>[level(q,i),i]).sort((a,b)=>a[0]-b[0]).map(([,i])=>questionHTML(l,i)).join("")}</div>
 <section class="bp-feedback"><h4>Что мешает пониманию?</h4><label for="bp-feedback-type" class="lbl">Причина</label><select id="bp-feedback-type"><option value="">Нет замечаний</option>${Object.entries(feedbackTypes).map(([id,name])=>`<option value="${id}" ${f.kind===id?"selected":""}>${E(name)}</option>`).join("")}</select><label for="bp-feedback-note" class="lbl">Комментарий</label><textarea id="bp-feedback-note" maxlength="1500" rows="2" placeholder="Какое объяснение, связь или вопрос нужно исправить?">${E(f.note||"")}</textarea></section>
 <div class="bp-footer">${idx?`<button type="button" data-bp-open="${lessons[idx-1].id}">Предыдущая тема</button>`:"<span></span>"}${idx+1<lessons.length?`<button type="button" class="bp-primary" data-bp-open="${lessons[idx+1].id}">Следующая тема</button>`:`<button type="button" class="bp-primary" data-bp-export>Экспорт ответов</button>`}</div></article></div>`;
}
function refreshSummary(){el("bp-summary").innerHTML=summaryHTML();el("bp-map").innerHTML=mapHTML()}
function exportData(){
 const output={version:P.version,project:P.project,exportedAt:new Date().toISOString(),lessons:lessons.map(l=>({id:l.id,title:l.title,questions:l.questions.map((q,i)=>({id:qid(l,i),prompt:q.prompt,...(state.answers[qid(l,i)]||{draft:"",first:"",revealed:false,rating:""})})),feedback:state.feedback[l.id]||{kind:"",note:""}}))};
 const url=URL.createObjectURL(new Blob([JSON.stringify(output,null,2)],{type:"application/json"})),a=document.createElement("a");
 a.href=url;a.download="bank-learning-feedback.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function validQuestion(id){return byId.get(active).questions.some((_,i)=>qid(byId.get(active),i)===id)}
root.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b)return;
 if(b.dataset.bpOpen&&byId.has(b.dataset.bpOpen)){activate(b.dataset.bpOpen,true);return}
 if(b.hasAttribute("data-bp-export")){exportData();return}
 const id=b.dataset.bpReveal||b.dataset.bpRate;if(!id||!validQuestion(id))return;
 const a=state.answers[id];if(!a?.draft.trim())return;
 if(b.dataset.bpReveal){if(!a.first)a.first=a.draft;a.revealed=true;persist();const section=el("bp-q-"+id);section.outerHTML=questionHTML(byId.get(active),Number(id.split("-").pop()));el("bp-q-"+id).querySelector("[data-bp-reveal]")?.focus({preventScroll:true});return}
 if(b.dataset.bpRate&&a.revealed&&Object.hasOwn(ratings,b.dataset.rating)){a.rating=b.dataset.rating;persist();el("bp-q-"+id).outerHTML=questionHTML(byId.get(active),Number(id.split("-").pop()));refreshSummary();root.querySelector(`[data-bp-rate="${id}"][data-rating="${a.rating}"]`)?.focus({preventScroll:true})}
});
root.addEventListener("input",e=>{
 const x=e.target,id=x.dataset.bpAnswer;
 if(id&&validQuestion(id)){
  const a=state.answers[id]||{draft:"",first:"",revealed:false,rating:""};const update=Boolean(a.rating)||Boolean(a.draft.trim())!==Boolean(x.value.trim());a.draft=text(x.value);a.revealed=false;a.rating="";state.answers[id]=a;persist();
  const box=el("bp-q-"+id);box.querySelector(".bp-answer")?.remove();box.querySelector(".bp-rating-text")?.remove();const b=box.querySelector("[data-bp-reveal]");b.disabled=!a.draft.trim();b.textContent="Сверить ответ";if(update||failed)refreshSummary();
 }else if(x.id==="bp-feedback-note"){const f=state.feedback[active]||{kind:"",note:""};f.note=text(x.value,1500);state.feedback[active]=f;persist()}
});
root.addEventListener("change",e=>{if(e.target.id==="bp-feedback-type"){const f=state.feedback[active]||{kind:"",note:""};f.kind=Object.hasOwn(feedbackTypes,e.target.value)?e.target.value:"";state.feedback[active]=f;persist()}});
for(const l of lessons){const x=P.title+" "+l.title+" "+l.what+" "+l.questions.map(q=>q.prompt).join(" ")+" "+bankWords.asks[l.id].map(a=>a.question+" "+a.answer).join(" ");IX.push({t:"learning",id:"bp-"+l.id,n:P.title+": "+l.title,x,lx:x.toLowerCase()})}
render();
if(tabOf()==="learning")learningRouteSync();
}
