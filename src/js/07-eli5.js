/* ---------- просто о сложном ---------- */
{const ET=/*@json eli5-topics*/null,EA=/*@json eli5-arch*/null;
const EG={sd:"System design",llm:"LLM"};
/* термины словаря по названию — берём из уже отрисованного словаря, так работает на любом языке */
const TID={};document.querySelectorAll(".dttl[data-dopen]").forEach(b=>{TID[b.textContent.trim()]=b.dataset.dopen});
const chips=ks=>{const bs=ks.filter(k=>TID[k]).map(k=>`<button type="button" class="dtchip" data-dopen="${TID[k]}">${k}</button>`);return bs.length?`<p class="dterms"><span class="k lbl">Слова из словаря</span>${bs.join("")}</p>`:""};
const stepN=id=>{const i=D.findIndex(d=>d.id===id);return i<0?"":`Шаг ${i+1}. ${D[i].n}`};
const SC=["Маленький проект","Растущий продукт","Огромный сервис"];
el("eli-toc").innerHTML=Object.keys(EG).map(g=>`<p><span class="k lbl">${EG[g]}</span>${ET.filter(t=>t.g===g).map(t=>`<a href="#eli5" data-go-tab="eli5" data-go-id="e-${t.id}">${t.n}</a>`).join("")}</p>`).join("");
el("eli-list").innerHTML=Object.keys(EG).map(g=>`<h2 class="fxsec">${EG[g]}</h2>`+ET.filter(t=>t.g===g).map(t=>`<section class="step eli" id="e-${t.id}"><h3>${t.n}</h3>
${t.m?`<p class="eli-m"><b>Главное.</b> ${t.m}</p>`:""}<div class="eli-top"><p class="eli-a"><span class="k lbl">На пальцах</span>${t.a}</p>
<p><span class="k lbl">Что это. </span>${t.w}</p>
<p><span class="k lbl">Почему решают именно так. </span>${t.y}</p></div>
<h4 class="eli-h">Варианты и к чему они приводят</h4>
<div class="eli-v">${t.v.map(v=>`<div><b>${v[0]}</b><p><span class="k lbl">Подходит</span>${v[1]}</p><p class="eli-bad"><span class="k lbl">Не к месту</span>${v[2]}</p></div>`).join("")}</div>
<h4 class="eli-h">По размеру проекта</h4>
<div class="eli-s">${t.s.map((s,i)=>`<div><span class="k lbl">${SC[i]}</span><b>${s[0]}</b><p>${s[1]}</p></div>`).join("")}</div>
${t.q?`<div class="eli-q" data-eli-q="${t.q.join(" ")}"></div>`:""}${chips(t.k)}${t.go.length?`<p class="xl"><span class="k lbl">Выбрать в «Архитектуре»: </span>${t.go.map(s=>`<a href="#arch" data-go-tab="arch" data-go-id="s-${s}">${stepN(s)}</a>`).join(" · ")}</p>`:""}</section>`).join("")).join("");
/* кнопка «Объясни просто» в каждом шаге архитектуры */
Object.entries(EA).forEach(([sid,e])=>{const d=el("det-"+sid);if(!d)return;const t=ET.find(x=>x.id===e.t);
 d.insertAdjacentHTML("beforebegin",`<details class="eli-d"><summary>Объясни просто</summary><p class="eli-a">${e.a}</p><ul class="eli-ol">${Object.entries(e.o).map(([oid,[a,b]])=>{const btn=el(`o-${sid}-${oid}`);return `<li><b>${btn?btn.textContent.trim():oid}.</b> ${a}<span class="eli-bad"><span class="k lbl">Не к месту: </span>${b}</span></li>`}).join("")}</ul>${t?`<p class="xl"><a href="#eli5" data-go-tab="eli5" data-go-id="e-${t.id}">Подробнее с примерами: «${t.n}»</a></p>`:""}</details>`)});
/* ссылка из темы словаря на простое объяснение */
const DM={base:"app",net:"net",db:"db",queue:"cache",sec:"auth",ops:"run",llm:"llm",rag:"know",agent:"orch"};
Object.entries(DM).forEach(([g,e])=>{const s=document.querySelector(`#g-${g} .why`),t=ET.find(x=>x.id===e);if(s&&t)s.insertAdjacentHTML("afterend",`<p class="xl eli-link"><a href="#eli5" data-go-tab="eli5" data-go-id="e-${t.id}">Объяснить эту тему просто →</a></p>`)});
ET.forEach(t=>{const e={t:"eli5",id:"e-"+t.id,n:"Просто: "+t.n,x:"просто объясни как пятилетнему "+t.n+" "+(t.m||"")+" "+t.a+" "+t.w+" "+t.k.join(" ")};e.lx=e.x.toLowerCase();IX.push(e)});
}
