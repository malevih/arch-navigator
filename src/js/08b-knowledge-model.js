/* A single model for product/topic navigation. Prerequisites are directed
 * from required knowledge to dependent knowledge. Other relations are symmetric. */
const KG=/*@json knowledge-graph*/null;
const knowledgeModel=(()=>{
 const topics=new Map(KG.topics.map(t=>[t.id,t]));
 const incoming=new Map(KG.topics.map(t=>[t.id,[]])), outgoing=new Map(KG.topics.map(t=>[t.id,[]])), semantic=new Map(KG.topics.map(t=>[t.id,[]]));
 for(const e of KG.edges){
  if(e.type==="prerequisite"){incoming.get(e.target).push(e);outgoing.get(e.source).push(e)}
  else{semantic.get(e.source).push(e);semantic.get(e.target).push(e)}
 }
 const byProject=new Map(), byTopic=new Map(KG.topics.map(t=>[t.id,[]]));
 for(const l of KG.projectLinks){if(!byProject.has(l.project))byProject.set(l.project,[]);byProject.get(l.project).push(l);byTopic.get(l.topic).push(l)}
 // Deterministic topological order. Source order is used only as a tie-breaker.
 const remaining=new Map(KG.topics.map(t=>[t.id,incoming.get(t.id).length]));
 const order=[], ready=KG.topics.filter(t=>remaining.get(t.id)===0).map(t=>t.id);
 for(let i=0;i<ready.length;i++){const id=ready[i];order.push(topics.get(id));for(const e of outgoing.get(id)){const n=remaining.get(e.target)-1;remaining.set(e.target,n);if(!n)ready.push(e.target)}}
 if(order.length!==topics.size)throw new Error("Knowledge prerequisite cycle");
 function scope(ids){
  const direct=new Set(ids.flatMap(id=>(byProject.get(id)||[]).map(l=>l.topic))), all=new Set(direct), pending=[...direct];
  while(pending.length){for(const e of incoming.get(pending.pop()))if(!all.has(e.source)){all.add(e.source);pending.push(e.source)}}
  return {direct,all};
 }
 function directDomains(id){return [...new Set((byProject.get(id)||[]).map(l=>topics.get(l.topic).domain))]}
 return {topics,incoming,outgoing,semantic,byProject,byTopic,order,scope,directDomains};
})();
