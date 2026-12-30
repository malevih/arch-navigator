/* Canonical explanatory lessons; a topic can exist in the graph before its lesson is authored. */
/* На странице лежит только список вопросов. Тексты — в lessons/<тема>.js, их грузит loadLesson. */
const topicLessons=new Map(/*@json topic-lesson-index*/null.map(([id,v,questions,checks])=>[id,{v,questions:new Map(questions),checks}]));
const lessonTexts=new Map(),lessonLoads=new Map();
// Тег script, а не fetch: страница работает и из файла на диске, без сервера.
window.topicLesson=l=>lessonTexts.set(l.topicId,l);
function loadLesson(id){
 if(!lessonLoads.has(id))lessonLoads.set(id,new Promise((ok,fail)=>{
  const s=document.createElement("script");
  s.src=`lessons/${id}.js?v=${topicLessons.get(id).v}`;
  s.onload=()=>{s.remove();ok()};
  s.onerror=()=>{s.remove();lessonLoads.delete(id);fail(new Error(s.src))};
  document.head.append(s);
 }));
 return lessonLoads.get(id);
}
function questionRelations(q){
 if(!q.related?.length)return "";
 return `<div class="tl-related">${q.related.map(r=>{
 const title=topicLessons.get(r.topic)?.questions.get(r.question);
 return title?topicQuestionLink(r.topic,r.question,title):topicLessonLink(r.topic);
 }).join(" · ")}</div>`;
}
const topicQuestionId=(topic,q)=>"tl-"+topic+"--"+q;
function topicQuestionLink(topic,q,label){
 return `<a href="#catalog/${topic}/${q}" data-go-tab="catalog" data-go-id="kg-${topic}--${q}">${esc(label)}</a>`;
}
function topicLessonLink(topic){
 const title=knowledgeModel.topics.get(topic).title;
 return `<a href="#catalog/${topic}" data-go-tab="catalog" data-go-id="kg-${topic}">${esc(title)}</a>`;
}
// Local educational contract only: exact input parsing, not a payment API.
function moneyContract(amount,currency){
 const scales={EUR:2,JPY:0,KWD:3};
 if(typeof currency!=="string"||!Object.hasOwn(scales,currency))return {ok:false,error:"unsupported_currency"};
 if(typeof amount!=="string"||amount.length>64||amount.trim()!==amount||!/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$/.test(amount))return {ok:false,error:"invalid_format"};
 if(amount.startsWith("-"))return {ok:false,error:"non_positive"};
 const [whole,fraction=""]=amount.split("."),scale=scales[currency];
 if(fraction.length>scale)return {ok:false,error:"invalid_scale"};
 const units=BigInt(whole+fraction.padEnd(scale,"0"));
 if(units<=0n)return {ok:false,error:"non_positive"};
 if(units>1000000000n)return {ok:false,error:"out_of_range"};
 // Safe integer by the explicit contract limit; no floating-point money arithmetic.
 return {ok:true,amount_minor:Number(units),currency};
}
function moneyLabHTML(){
 return `<section class="tl-lab"><h4>Практика: контракт суммы</h4>
 <p>Это локальный симулятор, не сервер и не банковский перевод. EUR — 2 знака, JPY — 0, KWD — 3. Введи положительную сумму с точкой; максимум 1 000 000 000 минимальных единиц.</p>
 <form data-money-lab><div class="tl-lab-fields"><label><span>Сумма (строка)</span><input name="amount" value="30.00" maxlength="64" autocomplete="off"></label><label><span>Валюта</span><select name="currency"><option>EUR</option><option>JPY</option><option>KWD</option><option>USD</option></select></label><button type="submit">Проверить контракт</button></div>
 <div class="tl-lab-io"><div><b>Запрос (JSON)</b><pre data-money-request>{
  "amount": "30.00",
  "currency": "EUR"
}</pre></div><div><b>Ответ (JSON)</b><pre data-money-response aria-live="polite">{
  "ok": true,
  "amount_minor": 3000,
  "currency": "EUR"
}</pre></div></div>
 <p class="tl-lab-feedback" data-money-feedback aria-live="polite">Принято: 3000 минимальных единиц EUR.</p></form>
 <p class="mut">Попробуй 10.005 EUR, 12.50 JPY, 1.234 KWD, 0 EUR и USD (не поддерживается этим симулятором).</p></section>`;
}
document.addEventListener("submit",e=>{
 const f=e.target.closest("[data-money-lab]");if(!f)return;e.preventDefault();
 const data=new FormData(f),amount=data.get("amount"),currency=data.get("currency"),result=moneyContract(amount,currency);
 f.querySelector("[data-money-request]").textContent=JSON.stringify({amount,currency},null,2);
 f.querySelector("[data-money-response]").textContent=JSON.stringify(result,null,2);
 const messages={unsupported_currency:"Валюта не поддерживается.",invalid_format:"Некорректный формат: используй десятичную строку с точкой без лишних знаков.",non_positive:"Сумма должна быть положительной.",invalid_scale:"Слишком много дробных знаков для этой валюты.",out_of_range:"Сумма превышает допустимый диапазон."};
 f.querySelector("[data-money-feedback]").textContent=result.ok?`${"Принято:"} ${result.amount_minor} ${"минимальных единиц"} ${result.currency}.`:messages[result.error];
});
function renderTopicLesson(t){
 if(!topicLessons.has(t.id))return `<p class="tl-unavailable">Пока есть только карта темы: полноценный разбор с вопросами ещё не написан.</p>`;
 const l=lessonTexts.get(t.id);
 if(!l){fillLesson(t);return `<section class="tl-lesson" data-tl-wait="${t.id}"><p class="mut" role="status">Загружаю разбор…</p></section>`}
 const count=l.groups.reduce((n,g)=>n+g.questions.length,0);
 return `<section class="tl-lesson"><div class="tl-heading"><h4>Разбор темы · ${count} вопросов</h4><button type="button" data-tl-toggle aria-expanded="false">Раскрыть все ответы</button></div>
 <p class="mut">Читай по порядку или открой нужный вопрос. Затем реши задачи без подсказки.</p>
 ${l.main?`<div class="tl-main"><b>Главное</b><ul>${l.main.map(id=>l.groups.flatMap(g=>g.questions).find(q=>q.id===id)).map(q=>`<li>${topicQuestionLink(t.id,q.id,q.question)}</li>`).join("")}</ul></div>`:""}
 ${l.groups.map((g,i)=>`<section class="tl-group"><h5>${esc(g.title)}</h5>${g.questions.map((q,j)=>`<details class="tl-question" id="${topicQuestionId(t.id,q.id)}" ${i===0&&j<2?"open":""}><summary>${esc(q.question)}</summary><div class="tl-answer"><p>${esc(q.answer)}</p>${q.example?`<pre>${esc(q.example)}</pre>`:""}${questionRelations(q)}</div></details>`).join("")}</section>`).join("")}
 ${t.id==="money"?moneyLabHTML():["cpu","memory","process","persistent-storage"].includes(t.id)?`<p class="tl-practice-link"><a href="#learning/bank/runtime">Практика: перезапуск API и общая БД</a></p>`:["domain-model","state-machine","ledger"].includes(t.id)?`<p class="tl-practice-link"><a href="#learning/bank/ledger">Практика: денежный журнал</a></p>`:["transactions","schema"].includes(t.id)?`<p class="tl-practice-link"><a href="#learning/bank/transaction">Практика: транзакция в SQLite</a></p>`:""}
 <section class="tl-checks"><h4>Проверь себя на новых примерах</h4>${l.checks.map(q=>`<div class="tl-check" id="${topicQuestionId(t.id,q.id)}"><p><b>${esc(q.question)}</b></p><details><summary>Показать решение</summary><p>${esc(q.answer)}</p></details></div>`).join("")}</section>
 <section class="tl-readings"><h4>Точное дополнительное чтение</h4><ul>${l.readings.map(r=>`<li><a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.title)}</a><p>${esc(r.guide)}</p></li>`).join("")}</ul></section></section>`;
}
document.addEventListener("click",e=>{
 const b=e.target.closest("[data-tl-toggle]");if(!b)return;
 const open=b.getAttribute("aria-expanded")!=="true";
 b.closest(".tl-lesson").querySelectorAll(".tl-question").forEach(d=>d.open=open);
 b.setAttribute("aria-expanded",String(open));b.textContent=open?"Свернуть ответы":"Раскрыть все ответы";
});
function fillLesson(t){
 const place=()=>document.querySelector(`[data-tl-wait="${t.id}"]`);
 loadLesson(t.id).then(()=>{const p=place();if(p)p.outerHTML=renderTopicLesson(t)},
  ()=>{const p=place();if(p)p.innerHTML=`<p role="alert">Разбор не загрузился. Проверь связь.</p><p><button type="button" data-tl-retry="${t.id}">Попробовать ещё раз</button></p>`});
}
document.addEventListener("click",e=>{
 const b=e.target.closest("[data-tl-retry]");if(!b)return;
 b.closest("[data-tl-wait]").outerHTML=renderTopicLesson(knowledgeModel.topics.get(b.dataset.tlRetry));
});
function focusTopicQuestion(topic,q){
 if(topicLessons.has(topic)&&!lessonTexts.has(topic)){
  const hash=location.hash;
  loadLesson(topic).then(()=>{if(location.hash===hash)focusTopicQuestion(topic,q)},()=>{});return;
 }
 const node=el(topicQuestionId(topic,q));if(!node)return;
 if(node.tagName==="DETAILS")node.open=true;else if(node.querySelector("details"))node.querySelector("details").open=true;
 node.querySelector("summary")?.focus({preventScroll:true});node.scrollIntoView({block:"start"});
}
// Search actual answers, not merely titles, using the canonical topic/question address.
// Before the texts arrive only the questions are searchable; the first typed letter loads the answers.
const lessonIndex=new Map();
for(const [topic,l] of topicLessons)for(const [q,n] of l.questions){
 const x=n+" "+knowledgeModel.topics.get(topic).title,id="kg-"+topic+"--"+q,entry={t:"catalog",id,n,x,lx:x.toLowerCase()};
 lessonIndex.set(id,entry);IX.push(entry);
}
el("q").addEventListener("input",()=>{
 if(lessonSearch!=="idle")return;
 lessonSearch="loading";
 Promise.allSettled([...topicLessons.keys()].map(loadLesson)).then(rs=>{
  for(const l of lessonTexts.values())for(const q of l.groups.flatMap(g=>g.questions)){
   const entry=lessonIndex.get("kg-"+l.topicId+"--"+q.id);
   entry.x=q.question+" "+q.answer+" "+knowledgeModel.topics.get(l.topicId).title;entry.lx=entry.x.toLowerCase();
  }
  lessonSearch=rs.every(r=>r.status==="fulfilled")?"ready":"idle";
  if(!el("qres").hidden)qRun();
 });
},{capture:true});
// Задачи тем в «Повторении». На странице только вопрос, решение приходит вместе с разбором.
for(const [topic,l] of topicLessons)for(const [q,n] of l.checks)
 CDALL.push({id:`tp:${topic}/${q}`,k:"tp",f:`<span class="mut">${esc(knowledgeModel.topics.get(topic).title)}</span><b class="cdask">${esc(n)}</b>`,b:`<span class="cda"></span>`,sec:"kg-"+topic,topic,q});
function cdTopicAnswer(card,box){
 const fill=()=>{box.textContent=lessonTexts.get(card.topic).checks.find(c=>c.id===card.q).answer};
 if(lessonTexts.has(card.topic)){fill();return}
 box.textContent="Загружаю решение…";
 loadLesson(card.topic).then(fill,()=>{box.textContent="Решение не загрузилось. Проверь связь или открой тему."});
}
cdStart();
// «Просто о сложном» ведёт к полным ответам тем. Список вопросов известен только здесь.
document.querySelectorAll("[data-eli-q]").forEach(box=>{
 box.innerHTML=`<h4 class="eli-h">Следующий вопрос</h4><ul>${box.dataset.eliQ.split(" ").map(x=>x.split("/")).map(([topic,q])=>`<li>${topicQuestionLink(topic,q,topicLessons.get(topic).questions.get(q))}</li>`).join("")}</ul>`;
});
// In the dictionary, expose the concepts that were previously missing as direct links.
el("dict-lesson-links").innerHTML=`<h3>Базовые понятия: прямые ответы</h3><div class="tl-links">${[
 ["data-representation","bit","Бит"],["data-representation","byte","Байт"],["data-representation","meaning","Кодирование"],["data-representation","unicode","Unicode / UTF-8"],["numeric-representation","float","Float"],["numeric-representation","decimal","Decimal"],["money","minor","Минимальные единицы"],["money","round-boundary","Округление"],["cpu","isa","ISA / машинный код"],["cpu","cores","Ядро CPU / SMT"],["memory","ram","RAM"],["memory","cpu-cache","Кеш CPU"],["memory","virtual","Виртуальная память"],["memory","pages","MMU / TLB"],["process","thread","Поток / Thread"],["process","program","Процесс / Process"],["process","syscall","Системный вызов / Syscall"],["persistent-storage","fsync","fsync"],["persistent-storage","wal","WAL"],["domain-model","what","Доменная модель"],["domain-model","invariant","Инвариант"],["domain-model","entity","Entity / Value object"],["state-machine","what","Конечный автомат"],["ledger","what","Ledger / денежный журнал"],["ledger","posting","Проводка"],["ledger","debit-credit","Debit / Credit"],["transactions","autocommit","Autocommit"],["transactions","savepoint","Savepoint"],["schema","constraints","CHECK / UNIQUE / NOT NULL"]
].map(([t,q,name])=>topicQuestionLink(t,q,name).replace("<a ","<a data-dict-lesson ")).join("")}</div>`;
// Explicit glossary links are independent of translated term names and card ordering.
const dictionaryLinkData=/*@json dict-topic-links*/null;
const dictionaryTermIndex=new Map(DT.flatMap(g=>g.terms.map(t=>[t[6],t])));
const dictionaryLinksByTerm=new Map(),dictionaryLinksByTopic=new Map();
for(const link of dictionaryLinkData.links){
 for(const [map,key] of [[dictionaryLinksByTerm,link.termId],[dictionaryLinksByTopic,link.topicId]]){
  if(!map.has(key))map.set(key,[]);
  map.get(key).push(link);
 }
}
function dictionaryTermCanonicalHTML(id){
 const links=dictionaryLinksByTerm.get(id)||[];
 if(!links.length)return "";
 return `<div class="tl-dict-canonical"><b>Связанные темы и ответы</b><ul>${links.map(l=>{
  const lesson=topicLessons.get(l.topicId),title=lesson?.questions.get(l.questionId);
  return `<li>${title?topicQuestionLink(l.topicId,l.questionId,title):topicLessonLink(l.topicId)}${!lesson?` <small class="mut"> · Пока только карта темы</small>`:""}</li>`;
 }).join("")}</ul></div>`;
}
function dictionaryTopicTermsHTML(topic){
 const ids=[...new Set((dictionaryLinksByTopic.get(topic)||[]).map(l=>l.termId))];
 if(!ids.length)return "";
 return `<p class="tl-dict-backref"><b>Термины словаря:</b> ${ids.map(id=>`<a href="#dict" data-go-tab="dict" data-go-id="${id}">${esc(dictionaryTermIndex.get(id)[0])}</a>`).join(" · ")}</p>`;
}
for(const id of dictionaryLinksByTerm.keys())el(id)?.insertAdjacentHTML("beforeend",dictionaryTermCanonicalHTML(id));
