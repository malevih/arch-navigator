/* Deliberately local model, not an API, DB, or actual persistence mechanism. */
function runtimeLabInitial(){return {a:null,b:null,db:null,event:"ready"}}
function runtimeLabCan(s,action){
 if(action==="prepare")return s.a===null&&s.db===null;
 if(action==="commit")return s.a==="prepared"&&s.db===null;
 return ["restart-a","query-b","reset"].includes(action);
}
function runtimeLabTransition(s,action){
 if(!runtimeLabCan(s,action))return s;
 if(action==="reset")return runtimeLabInitial();
 if(action==="prepare")return {...s,a:"prepared",event:"prepared"};
 if(action==="commit")return {...s,a:"posted",db:"posted",event:"committed"};
 if(action==="restart-a")return {...s,a:null,event:s.db==="posted"?"restarted-after":"restarted-before"};
 if(action==="query-b")return {...s,b:s.db==="posted"?"posted":"not_found",event:s.db==="posted"?"found":"missing"};
 return s;
}
const runtimeLabStates=new WeakMap();
const runtimeStatusLabels={prepared:"prepared",posted:"posted",not_found:"not_found"};
const runtimeEventMessages={
 ready:"Готово к эксперименту: T1 ещё нигде не записан.",
 prepared:"CPU обработал T1. A держит результат проверки в RAM, B и БД ещё его не видят.",
 committed:"Модель БД подтвердила долговечный commit. Запись posted доступна независимо от памяти A.",
 "restarted-before":"RAM экземпляра A очищена. В этой модели commit ещё не было, и T1 отсутствует в БД.",
 "restarted-after":"RAM экземпляра A очищена, но зафиксированная запись T1 остаётся в общей модели БД.",
 found:"B прочитал T1 из общей БД: posted. Повторять списание не нужно.",
 missing:"B не нашёл зафиксированной записи T1. В реальном сервисе при неизвестном исходе этого недостаточно для слепого повтора."
};
function runtimeLabHTML(){
 return `<section class="tl-lab tl-runtime" data-runtime-lab><h4>Эксперимент: память двух экземпляров API</h4>
 <p>Локальная модель T1 на 30.00 EUR. Изменяются только данные этой демонстрации в браузере: реального API, БД и списания нет.</p>
 <div class="tl-runtime-states" aria-label="Состояние T1">
 <div><b>API A · RAM</b><small>Локальный объект</small><output data-runtime-state="a">—</output></div>
 <div><b>API B · RAM</b><small>Последний результат проверки</small><output data-runtime-state="b">—</output></div>
 <div><b>Общая БД</b><small>Модель зафиксированной записи</small><output data-runtime-state="db">—</output></div>
 </div>
 <div class="tl-runtime-actions"><button type="button" data-runtime-action="prepare">Подготовить T1 в A</button><button type="button" data-runtime-action="commit" disabled>Подтвердить commit</button><button type="button" data-runtime-action="restart-a">Перезапустить A</button><button type="button" data-runtime-action="query-b">Проверить T1 через B</button><button type="button" data-runtime-action="reset">Сбросить</button></div>
 <p data-runtime-message class="tl-lab-feedback" aria-live="polite">${esc(runtimeEventMessages.ready)}</p>
 <ol class="tl-runtime-instructions"><li>Подготовь T1, перезапусти A до commit и проверь T1 через B.</li><li>Сбрось эксперимент. Подготовь T1, подтверди commit, перезапусти A и проверь T1 через B.</li></ol>
 <p class="mut">Сравни результаты. Модель показывает только различие локального и общего состояния; атомарность проводок и повторные списания идут отдельными шагами.</p></section>`;
}
document.addEventListener("click",e=>{
 const b=e.target.closest("[data-runtime-action]");if(!b)return;
 const lab=b.closest("[data-runtime-lab]");if(!lab)return;
 const s=runtimeLabTransition(runtimeLabStates.get(lab)||runtimeLabInitial(),b.dataset.runtimeAction);
 runtimeLabStates.set(lab,s);
 for(const key of ["a","b","db"]){
  const output=lab.querySelector(`[data-runtime-state="${key}"]`);
  output.textContent=runtimeStatusLabels[s[key]]||"—";
  output.dataset.status=s[key]||"empty";
 }
 for(const button of lab.querySelectorAll("[data-runtime-action]"))button.disabled=!runtimeLabCan(s,button.dataset.runtimeAction);
 lab.querySelector("[data-runtime-message]").textContent=runtimeEventMessages[s.event];
});
