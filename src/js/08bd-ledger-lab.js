/* Closed EUR teaching model: signed postings, no actual storage, reservations or concurrency. */
const ledgerOpening={A:10000,B:2000};
function ledgerLabInitial(){return {t1:null,t2:null,postings:[],event:"ready"}}
function ledgerLabBalance(s,account){return ledgerOpening[account]+s.postings.filter(p=>p.account===account).reduce((n,p)=>n+p.delta,0)}
function ledgerLabCan(s,action){
 if(action==="create")return s.t1===null;
 if(action==="post"||action==="reject")return s.t1?.status==="pending";
 if(action==="reverse")return s.t1?.status==="posted"&&!s.t2&&ledgerLabBalance(s,"B")>=s.t1.amount;
 return action==="reset";
}
function ledgerLabTransition(s,action,input){
 if(!ledgerLabCan(s,action))return s;
 if(action==="reset")return ledgerLabInitial();
 if(action==="create"){
  if(typeof input!=="string"||input.trim()!==input||!/^[1-9][0-9]{0,9}$/.test(input)||Number(input)>1000000000)return {...s,event:"invalid"};
  return {...s,t1:{status:"pending",amount:Number(input)},event:"created"};
 }
 if(action==="reject")return {...s,t1:{...s.t1,status:"rejected"},event:"rejected"};
 const amount=s.t1.amount;
 if(action==="post"){
  if(ledgerLabBalance(s,"A")<amount)return {...s,t1:{...s.t1,status:"rejected"},event:"insufficient"};
  return {...s,t1:{...s.t1,status:"posted"},postings:[...s.postings,{transfer:"T1",account:"A",delta:-amount},{transfer:"T1",account:"B",delta:amount}],event:"posted"};
 }
 return {...s,t2:{status:"posted",amount,reverses:"T1"},postings:[...s.postings,{transfer:"T2",account:"B",delta:-amount},{transfer:"T2",account:"A",delta:amount}],event:"reversed"};
}
const ledgerLabStates=new WeakMap();
const ledgerLabMessages={
 ready:"Журнал пуст. Остатки: A=10000, B=2000.",
 invalid:"Введи целое положительное число от 1 до 1 000 000 000.",
 created:"T1 создан в pending. Проводок нет, остатки не изменились.",
 posted:"T1 проведён: добавлены две связанные проводки.",
 rejected:"T1 отклонён без проводок.",
 insufficient:"Недостаточно средств: T1 отклонён, журнал не изменился.",
 reversed:"T2 ссылается на T1 и добавляет две обратные проводки. T1 остаётся posted."
};
function ledgerLabHTML(){
 return `<section class="tl-lab tl-ledger" data-ledger-lab><h4>Эксперимент: денежный журнал</h4>
 <p>Учебная модель в браузере: EUR, без комиссий, резервов и реального API. Все суммы в минимальных единицах (центах).</p>
 <div class="tl-lab-fields"><label><span>Сумма T1 из A в B (центы)</span><input name="ledger-amount" value="3000" inputmode="numeric" maxlength="10" autocomplete="off"></label></div>
 <div class="tl-runtime-states">
 <div><b>A</b><small>Баланс из журнала</small><output data-ledger-balance="A">10000</output></div>
 <div><b>B</b><small>Баланс из журнала</small><output data-ledger-balance="B">2000</output></div>
 <div><b>Σ A+B</b><small>Общий остаток</small><output data-ledger-total>12000</output></div>
 </div>
 <div class="tl-runtime-states"><div><b>T1</b><output data-ledger-status="t1">—</output></div><div><b>T2 → T1</b><output data-ledger-status="t2">—</output></div></div>
 <div class="tl-runtime-actions"><button type="button" data-ledger-action="create">Создать T1</button><button type="button" data-ledger-action="post" disabled>Провести T1</button><button type="button" data-ledger-action="reject" disabled>Отклонить T1</button><button type="button" data-ledger-action="reverse" disabled>Вернуть через T2</button><button type="button" data-ledger-action="reset">Сбросить</button></div>
 <p data-ledger-message class="tl-lab-feedback" aria-live="polite">${esc(ledgerLabMessages.ready)}</p>
 <div class="tl-lab-io"><div><b>Проводки: перевод, счёт, изменение</b><pre data-ledger-postings>—</pre></div><div><b>Сумма изменений по ID</b><pre data-ledger-sums>—</pre></div></div>
 <ol class="tl-runtime-instructions"><li>Создай T1. Предскажи остатки и число проводок до проведения.</li><li>Проведи T1, затем верни через T2. Сравни остатки и историю до и после возврата.</li><li>Сбрось, введи 15000, создай и попробуй провести T1. Почему записи не появились?</li></ol>
 <p class="mut">Записи в этой модели добавляются вместе одним переходом. Это не доказательство атомарности БД, защиты от параллельных запросов или сохранности после перезагрузки.</p></section>`;
}
document.addEventListener("click",e=>{
 const b=e.target.closest("[data-ledger-action]");if(!b)return;
 const lab=b.closest("[data-ledger-lab]");if(!lab)return;
 const input=lab.querySelector("[name=ledger-amount]"),action=b.dataset.ledgerAction;
 const s=ledgerLabTransition(ledgerLabStates.get(lab)||ledgerLabInitial(),action,input.value);
 ledgerLabStates.set(lab,s);if(action==="reset")input.value="3000";
 input.disabled=!!s.t1;
 for(const account of ["A","B"])lab.querySelector(`[data-ledger-balance="${account}"]`).textContent=ledgerLabBalance(s,account);
 lab.querySelector("[data-ledger-total]").textContent=ledgerLabBalance(s,"A")+ledgerLabBalance(s,"B");
 for(const key of ["t1","t2"]){const output=lab.querySelector(`[data-ledger-status="${key}"]`);output.textContent=s[key]?.status||"—";output.dataset.status=s[key]?.status||"empty";}
 for(const button of lab.querySelectorAll("[data-ledger-action]"))button.disabled=!ledgerLabCan(s,button.dataset.ledgerAction);
 lab.querySelector("[data-ledger-message]").textContent=ledgerLabMessages[s.event];
 lab.querySelector("[data-ledger-postings]").textContent=s.postings.map(p=>`${p.transfer}  ${p.account}  ${p.delta>0?"+":""}${p.delta}`).join("\n")||"—";
 lab.querySelector("[data-ledger-sums]").textContent=[...new Set(s.postings.map(p=>p.transfer))].map(id=>id+": "+s.postings.filter(p=>p.transfer===id).reduce((n,p)=>n+p.delta,0)).join("\n")||"—";
});
