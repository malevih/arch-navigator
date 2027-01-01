/* ---------- route: общая основа и две ветки ---------- */
{
const RT=/*@json route*/null, byId=new Map(RT.map(s=>[s.id,s]));
const TR=[["base","Общая основа",""],["back","Бэкенд",""],["ai","AI",""],["job","Портфолио и собеседования","по желанию"]];
// Отметки по неделям старого плана (ключ archnav-route) на шаги не переносятся: это другие единицы.
const key="archnav-route-v2";
let st={};try{st=JSON.parse(localStorage.getItem(key)||"{}")||{}}catch(e){}
const done=new Set(Array.isArray(st.done)?st.done.filter(id=>byId.has(id)):[]);
let last=byId.has(st.last)?st.last:null;
const save=()=>{try{localStorage.setItem(key,JSON.stringify({done:[...done],last}))}catch(e){}};
/* что знать заранее: берём из карты связей тем, без шагов, которые и так входят в другие */
const stepOf=new Map(RT.flatMap(s=>(s.topics||[]).map(t=>[t,s.id])));
const direct=new Map(RT.map(s=>[s.id,new Set(s.need||[])]));
KG.edges.forEach(e=>{const a=stepOf.get(e.source),b=stepOf.get(e.target);if(e.type==="prerequisite"&&a&&b&&a!==b)direct.get(b).add(a)});
const all=id=>new Set([...direct.get(id)].flatMap(n=>[n,...all(n)]));
const need=id=>{const d=[...direct.get(id)];return d.filter(n=>!d.some(m=>m!==n&&all(m).has(n)))};
const secLink=id=>{const s=el(id);if(!s)return "";const t=s.closest(".tp").id.slice(4),h=s.querySelector("h3,h2");return `<a href="#${t}" data-go-tab="${t}" data-go-id="${id}">${esc((h?h.textContent:id).replace("Изучено","").trim())}</a> <span class="mut">· ${TABN[t]}</span>`};
const practice=p=>{const [k,id]=p.split("/");return k==="bank"
 ?`<a href="#learning/bank/${id}" data-go-tab="learning" data-go-id="bp-${id}">${esc(bankPilot.lessons.find(l=>l.id===id).title)}</a> <span class="mut">· банковский перевод</span>`
 :`<a href="#learning" data-go-tab="learning" data-go-id="${id}">${esc(el("lp-"+id).querySelector("b").textContent)}</a> <span class="mut">· обработка аудио</span>`};
const word=id=>`<a href="#dict" data-go-tab="dict" data-go-id="${id}">${esc(IX.find(r=>r.t==="dict"&&r.id===id).n)}</a>`;
const question=q=>{const [t,id]=q.split("/");return topicQuestionLink(t,id,topicLessons.get(t).questions.get(id))};
const list=(name,xs,f)=>xs?.length?`<span class="k lbl">${name}</span><ul>${xs.map(x=>`<li>${f(x)}</li>`).join("")}</ul>`:"";
const text=(name,x)=>x?`<span class="k lbl">${name}</span><p>${x}</p>`:"";
const stepHtml=s=>`<li><details class="rtstep" id="r-${s.id}"><summary><b>${s.n}</b>${s.k?`<small>${s.k}</small>`:""}</summary><div class="rtbody">
${s.soon?`<p class="mut">${s.soon}</p>`:""}${list("Нужно знать заранее",need(s.id),id=>`<a href="#route" data-go-tab="route" data-go-id="r-${id}">${byId.get(id).n}</a>`)}
${list("Темы",s.topics,topicLessonLink)}${list("Вопросы из других тем",s.q,question)}${list("Слова",s.w,word)}${list("Практика в «Пути понимания»",s.pr,practice)}${list("Справочник",s.r,secLink)}${text("Сделать",s.d)}${text("Проверить себя",s.c)}
<label class="rtok"><input type="checkbox" data-rt="${s.id}"> Шаг пройден</label></div></details></li>`;
el("rt-list").innerHTML=TR.map(([t,name,note])=>{const xs=RT.filter(s=>s.t===t),wide=t==="base"||t==="job",half=Math.ceil(xs.length/2);
 return `<section class="rttr${wide?" wide":""}" data-t="${t}"><h3>${name}${note?`<small>${note}</small>`:""}</h3><div class="rtcols">${(wide?[xs.slice(0,half),xs.slice(half)]:[xs]).map(c=>`<ul class="rtline">${c.map(stepHtml).join("")}</ul>`).join("")}</div></section>`}).join("");
const paint=()=>{
 document.querySelectorAll("[data-rt]").forEach(c=>{c.checked=done.has(c.dataset.rt);c.closest(".rtline>li").classList.toggle("ok",c.checked)});
 const n=t=>RT.filter(s=>s.t===t&&done.has(s.id)).length+"/"+RT.filter(s=>s.t===t).length;
 el("rt-txt").textContent=`Пройдено шагов: основа ${n("base")}, бэкенд ${n("back")}, AI ${n("ai")}.`;
 el("rt-fill").style.width=done.size/RT.length*100+"%";
 el("hm-go").textContent=last?`Продолжить: ${byId.get(last).n}`:"Открыть маршрут";
 el("rt-now").hidden=!last;if(last)el("rt-now").textContent=`Продолжить: ${byId.get(last).n}`;
 el("t-route").querySelector(".cnt").textContent=`${done.size}/${RT.length}`;
};
const resume=()=>go("route",last?"r-"+last:undefined);
el("rt-list").addEventListener("change",e=>{const id=e.target.dataset.rt;if(!id)return;e.target.checked?done.add(id):done.delete(id);save();paint()});
el("rt-list").addEventListener("toggle",e=>{if(!e.target.open)return;last=e.target.id.slice(2);save();paint()},true);
el("rt-now").addEventListener("click",resume);
el("hm-go").addEventListener("click",e=>{e.preventDefault();resume();if(!last)window.scrollTo(0,0)});
RT.forEach(s=>{const x="маршрут план учёбы шаг "+s.n+" "+s.k+" "+(s.d||"");IX.push({t:"route",id:"r-"+s.id,n:"Маршрут: "+s.n,x,lx:x.toLowerCase()})});
paint();
}
