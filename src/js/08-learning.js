/* ---------- learning path ---------- */
{
const LP=/*@json learning-path*/null;
const lessons=LP.lessons, byId=new Map(lessons.map(l=>[l.id,l])), root=el("lp-root");
const key="archnav-learning-v1";
const stageNames={base:"Основы",special:"Специализация",engineer:"Инженерия"};
const questionNames=["Базовый вопрос","Узкий вопрос"];
const obj=(v)=>v&&typeof v==="object"&&!Array.isArray(v)?v:{};
const txt=(v)=>typeof v==="string"?v.slice(0,6000):"";
const validOption=(q,id)=>q.options.some(o=>o.id===id);
let raw={};try{raw=obj(JSON.parse(localStorage.getItem(key)||"{}"))}catch(e){}
if(raw.version!==LP.version)raw={};
const state={version:LP.version,selected:byId.has(raw.selected)?raw.selected:lessons[0].id,answers:{},notes:{},reviews:{}};
for(const l of lessons){
 for(const q of l.questions){
  const a=obj(obj(raw.answers)[q.id]);
  if(validOption(q,a.first)&&validOption(q,a.last)&&Number.isSafeInteger(a.attempts)&&a.attempts>0)state.answers[q.id]={first:a.first,last:a.last,attempts:a.attempts};
 }
 const note=txt(obj(raw.notes)[l.id]);if(note)state.notes[l.id]=note;
 const r=obj(raw.reviews)[l.id];
 if(note.trim()&&Array.isArray(r))state.reviews[l.id]=[...new Set(r.filter(i=>Number.isInteger(i)&&i>=0&&i<l.rubric.length))];
}
let active=state.selected, revealed=new Set(Object.keys(state.reviews)), retrying=new Set(), storageFailed=false;
const persist=()=>{state.selected=active;try{localStorage.setItem(key,JSON.stringify(state));storageFailed=false}catch(e){storageFailed=true}};
const passed=q=>state.answers[q.id]?.last===q.correct;
const checked=l=>l.questions.every(passed);
const reviewed=l=>Boolean(state.notes[l.id]?.trim())&&(state.reviews[l.id]?.length||0)===l.rubric.length;
const completed=l=>checked(l)&&reviewed(l);
const E=esc;
const status=l=>completed(l)?"Самопроверка завершена":checked(l)?"Тест пройден":l.questions.some(q=>state.answers[q.id])?"В процессе":"Не начато";
const ready=l=>l.requires.every(r=>checked(byId.get(r.id)));
const nextRecommended=()=>lessons.find(l=>!completed(l)&&ready(l))||lessons.find(l=>!completed(l));
const button=(l,label=l.title)=>`<button type="button" class="lp-link" data-lp-open="${l.id}">${E(label)}</button>`;
const ordered=q=>{const n=[...q.id].reduce((a,c)=>a+c.charCodeAt(0),0)%q.options.length;return q.options.slice(n).concat(q.options.slice(0,n))};
function refHTML(l){
 return l.refs.map(id=>{const s=el(id), h=s?.querySelector("h3,h2");if(!s||!h)return "";
  const heading=h.cloneNode(true);heading.querySelectorAll("button").forEach(b=>b.remove());
  return `<a href="#${s.closest(".tp").id.slice(4)}" data-go-tab="${s.closest(".tp").id.slice(4)}" data-go-id="${id}">${E(heading.textContent.trim())}</a>`;
 }).filter(Boolean).join(" · ");
}
function graphHTML(l){
 const prereq=l.requires.map(r=>`<li>${button(byId.get(r.id))}<span>${E(r.why)}</span></li>`).join("");
 const dependents=lessons.flatMap(n=>n.requires.filter(r=>r.id===l.id).map(r=>`<li>${button(n)}<span>${E(r.why)}</span></li>`)).join("");
 return `<details class="lp-graph" ${l.requires.length&&!ready(l)?"open":""}>
 <summary>Связи с темами (${l.requires.length} ← · → ${lessons.filter(n=>n.requires.some(r=>r.id===l.id)).length})</summary>
 <div class="lp-graph-cols"><div><h4>Опирается на</h4>${prereq?`<ul>${prereq}</ul>`:`<p class="mut">Начальная тема</p>`}</div>
 <div><h4>Нужно для</h4>${dependents?`<ul>${dependents}</ul>`:`<p class="mut">Итоговая задача</p>`}</div></div>
 <p class="lp-ref"><b>Дополнительное чтение:</b> ${refHTML(l)}</p></details>`;
}
function questionHTML(q,i){
 const a=state.answers[q.id], done=a&&!retrying.has(q.id), good=passed(q);
 return `<section class="lp-question" id="lp-q-${q.id}">
 <div class="lp-qtop"><span class="k lbl">${E(questionNames[i])}</span>${a?`<span class="lp-result ${good?"lp-good":"lp-wrong"}">${good?"Верно":"Нужно повторить"}</span>`:""}</div>
 <h4>${E(q.prompt)}</h4>
 ${done?`<div class="lp-feedback ${good?"lp-good":"lp-wrong"}" role="status"><b>${E(q.options.find(o=>o.id===a.last).text)}</b><p>${E(q.why)}</p></div>
 <p class="lp-attempt">Первая попытка: ${a.first===q.correct?"верно":"ошибка"} · ${"Попыток:"} ${a.attempts}</p><button type="button" data-lp-retry="${q.id}">${good?"Ответить снова":"Попробовать ещё раз"}</button>`:
 `<div class="lp-options">${ordered(q).map(o=>`<button type="button" data-lp-answer="${q.id}" data-option="${o.id}">${E(o.text)}</button>`).join("")}</div>`}
 </section>`;
}
function reflectionHTML(l){
 const note=state.notes[l.id]||"", seen=revealed.has(l.id), checks=state.reviews[l.id]||[];
 return `<section class="lp-question lp-design" id="lp-design">
 <div class="lp-qtop"><span class="k lbl">Инженерная задача</span>${reviewed(l)?'<span class="lp-result lp-good">'+E("Проверено самостоятельно")+'</span>':""}</div>
 <h4>${E(l.design)}</h4>
 <label class="lbl" for="lp-note">Твоё решение (своими словами)</label>
 <textarea id="lp-note" maxlength="6000" rows="4" placeholder="Объясни решение, причины и ограничения.">${E(note)}</textarea>
 <button type="button" id="lp-reveal" ${note.trim()?"":"disabled"}>${seen?"Показать критерии снова":"Сверить с критериями"}</button>
 ${seen?`<div class="lp-rubric"><p>Отметь только то, что действительно есть в твоём ответе. Это самопроверка, не автоматическая оценка.</p>
 ${l.rubric.map((r,i)=>`<label><input type="checkbox" data-lp-check="${i}" ${checks.includes(i)?"checked":""} ${note.trim()?"":"disabled"}><span>${E(r)}</span></label>`).join("")}</div>`:""}</section>`;
}
function summaryHTML(){
 const qs=lessons.flatMap(l=>l.questions), attempted=qs.filter(q=>state.answers[q.id]).length, correct=qs.filter(passed).length,
 first=qs.filter(q=>state.answers[q.id]?.first===q.correct).length, rev=lessons.filter(reviewed).length, next=nextRecommended();
 return `<div class="lp-summary"><div><span class="lbl">Текущие верные ответы</span><b data-lp-score>${correct}/${qs.length}</b></div>
 <div><span class="lbl">Верно с первой попытки</span><b>${attempted?`${first}/${attempted}`:"—"}</b></div>
 <div><span class="lbl">Инженерные самопроверки</span><b>${rev}/${lessons.length}</b></div>
 <div class="lp-next">${next?button(next,"Продолжить по порядку"):"Все задания проверены. Повтори их позже без подсказок."}</div></div>
 ${storageFailed?'<p class="lp-wrong">'+E("Не удалось сохранить прогресс в браузере.")+'</p>':""}`;
}
function render(focusId){
 const l=byId.get(active), idx=lessons.indexOf(l);
 root.innerHTML=`<div id="lp-summary">${summaryHTML()}</div>
 <div class="lp-layout"><nav class="lp-map" aria-label="Последовательность тем">
 ${Object.entries(stageNames).map(([stage,name])=>`<div class="lp-stage"><h3>${E(name)}</h3>
 ${lessons.filter(n=>n.stage===stage).map(n=>`<button type="button" id="lp-${n.id}" data-lp-open="${n.id}" aria-current="${n.id===l.id?"step":"false"}"><span class="lp-stepno">${lessons.indexOf(n)+1}</span><span><b>${E(n.title)}</b><small>${E(status(n))}${!ready(n)?" · "+E("Есть непроверенные зависимости"):""}</small></span><span class="lp-dot ${completed(n)?"lp-done":checked(n)?"lp-tested":""}" aria-hidden="true"></span></button>`).join("")}</div>`).join("")}
 </nav>
 <article class="lp-lesson" id="lp-lesson" tabindex="-1"><div class="lp-title"><span class="lbl">${E(stageNames[l.stage])} · ${idx+1}/${lessons.length}</span><h3>${E(l.title)}</h3></div>
 <div class="lp-model"><p>${E(l.model)}</p><p><b>Граница:</b> ${E(l.boundary)}</p></div>
 ${graphHTML(l)}
 <div class="lp-questions">${l.questions.map(questionHTML).join("")}${reflectionHTML(l)}</div>
 <div class="lp-footer">${idx?button(lessons[idx-1],"Предыдущая тема"):"<span></span>"}
 ${idx+1<lessons.length?button(lessons[idx+1],"Следующая тема"):""}</div></article></div>`;
 if(focusId){const target=el(focusId);if(target)target.focus({preventScroll:true})}
}
function open(id,scroll=true){
 const n=String(id).replace(/^lp-/,"");if(!byId.has(n))return;
 active=n;retrying.clear();persist();render(scroll?"lp-lesson":undefined);
 if(scroll)el("lp-lesson").scrollIntoView({block:"start"});
}
learningOpen=id=>open(id,true);
root.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b)return;
 if(b.dataset.lpOpen){open(b.dataset.lpOpen);return}
 const l=byId.get(active);
 if(b.dataset.lpAnswer){
  const q=l.questions.find(x=>x.id===b.dataset.lpAnswer);
  if(!q||!validOption(q,b.dataset.option)||(state.answers[q.id]&&!retrying.has(q.id)))return;
  const a=state.answers[q.id];state.answers[q.id]={first:a?.first||b.dataset.option,last:b.dataset.option,attempts:Math.min((a?.attempts||0)+1,Number.MAX_SAFE_INTEGER)};
  retrying.delete(q.id);persist();render();el("lp-q-"+q.id).querySelector("[data-lp-retry]")?.focus();return;
 }
 if(b.dataset.lpRetry){
  retrying.add(b.dataset.lpRetry);render();el("lp-q-"+b.dataset.lpRetry).querySelector("button")?.focus();return;
 }
 if(b.id==="lp-reveal"&&state.notes[l.id]?.trim()){
  revealed.add(l.id);persist();render("lp-reveal");
 }
});
root.addEventListener("input",e=>{
 if(e.target.id!=="lp-note")return;
 const l=byId.get(active);state.notes[l.id]=txt(e.target.value);delete state.reviews[l.id];persist();
 // Do not replace the textarea during typing. Rubric marks become stale on edit.
 el("lp-reveal").disabled=!state.notes[l.id].trim();
 root.querySelectorAll("[data-lp-check]").forEach(c=>{c.checked=false;c.disabled=!state.notes[l.id].trim()});
 root.querySelector("#lp-design .lp-result")?.remove();
 el("lp-summary").innerHTML=summaryHTML();
 const mapNode=el("lp-"+l.id);mapNode.querySelector("small").textContent=status(l)+(ready(l)?"":" · "+"Есть непроверенные зависимости");mapNode.querySelector(".lp-dot").className="lp-dot"+(checked(l)?" lp-tested":"");
});
root.addEventListener("change",e=>{
 const c=e.target.closest("[data-lp-check]");if(!c)return;
 const l=byId.get(active), i=Number(c.dataset.lpCheck);if(!state.notes[l.id]?.trim()||!Number.isInteger(i)||i<0||i>=l.rubric.length)return;
 const marks=new Set(state.reviews[l.id]||[]);c.checked?marks.add(i):marks.delete(i);state.reviews[l.id]=[...marks];persist();render();
 root.querySelector('[data-lp-check="'+i+'"]')?.focus({preventScroll:true});
});
// Reciprocal links from established reference sections and global search.
for(const l of lessons){
 const x=l.title+" "+l.model+" "+l.boundary+" "+l.questions.map(q=>q.prompt).join(" ");
 IX.push({t:"learning",id:"lp-"+l.id,n:l.title,x,lx:x.toLowerCase()});
 for(const id of l.refs){
  const s=el(id);if(!s)continue;
  let r=s.querySelector(".lp-backrefs");if(!r){r=document.createElement("p");r.className="lp-backrefs xl";s.append(r)}
  const a=document.createElement("a");a.href="#learning";a.dataset.goTab="learning";a.dataset.goId="lp-"+l.id;a.textContent="Путь понимания: "+l.title;r.append(a,document.createTextNode(" · "));
 }
}
render();
}
