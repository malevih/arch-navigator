/* End-to-end answers: one product question, linked to the canonical topic answers. */
const productAnswers=new Map(/*@json product-answers*/null.answers.map(a=>[a.projectId,a]));
function productAnswerHTML(p){
 const a=productAnswers.get(p.id),E=esc;
 const asks=xs=>xs.map(q=>`<details class="tl-question"><summary>${E(q.question)}</summary><div class="tl-answer"><p>${E(q.answer)}</p>${questionRelations(q)}</div></details>`).join("");
 const rest=a.asks.filter(q=>!q.main);
 return `<article class="pa-answer" id="pa-${p.id}" tabindex="-1"><p><button type="button" data-kg-project="${p.id}">← ${E(p.title)}</button></p>
 <h3>${E(p.question)}</h3><p>${E(a.scenario)}</p>
 <div class="tl-main"><b>Короткий ответ</b>${a.answer.map(x=>`<p>${E(x)}</p>`).join("")}</div>
 <h4>Весь путь по шагам</h4><ol class="pa-steps">${a.steps.map(s=>`<li><h5>${E(s.title)}</h5><p>${E(s.text)}</p><p><b>Что ломается</b> — ${E(s.breaks)}</p><p><b>Как защититься</b> — ${E(s.guard)}</p>${questionRelations(s)}</li>`).join("")}</ol>
 <h4>То же в коде</h4><p>${E(a.exampleNote)}</p><div class="tl-answer"><pre>${E(a.example)}</pre></div>
 <h4>Что всплывает поздно</h4><ul class="pa-late">${a.failures.map(f=>`<li><p><b>${E(f.symptom)}</b></p><p><b>Причина</b> — ${E(f.cause)}</p><p><b>Как не допустить</b> — ${E(f.guard)}</p>${questionRelations(f)}</li>`).join("")}</ul>
 <h4>Вопросы, которые возникают</h4>${asks(a.asks.filter(q=>q.main))}<details class="bp-more"><summary>Остальные вопросы: ${rest.length}</summary>${asks(rest)}</details>
 <section class="tl-checks"><h4>Проверь себя на новых примерах</h4>${a.checks.map(q=>`<div class="tl-check"><p><b>${E(q.question)}</b></p><details><summary>Показать решение</summary><p>${E(q.answer)}</p></details></div>`).join("")}</section>
 <section class="tl-readings"><h4>Точное дополнительное чтение</h4><ul>${a.readings.map(r=>`<li><a href="${E(r.url)}" target="_blank" rel="noopener noreferrer">${E(r.title)}</a><p>${E(r.guide)}</p></li>`).join("")}</ul></section></article>`;
}
