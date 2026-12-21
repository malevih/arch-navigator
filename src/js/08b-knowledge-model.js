/* A single model for product/topic navigation. Prerequisites are directed
 * from required knowledge to dependent knowledge. Other relations are symmetric. */
const KG=/*@json knowledge-graph*/null;
const knowledgeModel=(()=>{
 const topics=new Map(KG.topics.map(t=>[t.id,t])), sources=new Map(KG.sources.map(s=>[s.id,s]));
 const incoming=new Map(KG.topics.map(t=>[t.id,[]])), outgoing=new Map(KG.topics.map(t=>[t.id,[]])), semantic=new Map(KG.topics.map(t=>[t.id,[]]));
 for(const e of KG.edges){
  if(e.type==="prerequisite"){incoming.get(e.target).push(e);outgoing.get(e.source).push(e)}
  else{semantic.get(e.source).push(e);semantic.get(e.target).push(e)}
 }
 const byProject=new Map(), byTopic=new Map(KG.topics.map(t=>[t.id,[]]));
 for(const l of KG.projectLinks){if(!byProject.has(l.project))byProject.set(l.project,[]);byProject.get(l.project).push(l);byTopic.get(l.topic).push(l)}
 // Deterministic topological order: foundations first where dependencies permit.
 const levelRank={foundation:0,mechanism:1,engineering:2},sourceRank=new Map(KG.topics.map((t,i)=>[t.id,i])),foundationRank=new Map(KG.foundationOrder.map((id,i)=>[id,i]));
 const remaining=new Map(KG.topics.map(t=>[t.id,incoming.get(t.id).length]));
 const order=[], ready=KG.topics.filter(t=>remaining.get(t.id)===0).map(t=>t.id);
 while(ready.length){ready.sort((a,b)=>levelRank[topics.get(a).level]-levelRank[topics.get(b).level]||(foundationRank.get(a)??sourceRank.get(a))-(foundationRank.get(b)??sourceRank.get(b)));const id=ready.shift();order.push(topics.get(id));for(const e of outgoing.get(id)){const n=remaining.get(e.target)-1;remaining.set(e.target,n);if(!n)ready.push(e.target)}}
 if(order.length!==topics.size)throw new Error("Knowledge prerequisite cycle");
 function scope(ids){
  const direct=new Set(ids.flatMap(id=>(byProject.get(id)||[]).map(l=>l.topic))), all=new Set(direct), pending=[...direct];
  while(pending.length){for(const e of incoming.get(pending.pop()))if(!all.has(e.source)){all.add(e.source);pending.push(e.source)}}
  return {direct,all};
 }
 function directDomains(id){return [...new Set((byProject.get(id)||[]).map(l=>topics.get(l.topic).domain))]}
 return {topics,sources,incoming,outgoing,semantic,byProject,byTopic,order,scope,directDomains};
})();
