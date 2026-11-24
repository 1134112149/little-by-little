const fs=require('fs'),ts=require('typescript'),assert=require('assert'),vm=require('vm');
const src=fs.readFileSync(__dirname+'/../../supabase/functions/little-agent-v16/index.ts','utf8');
const stripped=src.replace(/^import .*?;\s*$/m,'');
const compiled=ts.transpileModule(stripped,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS},reportDiagnostics:true});
const errors=(compiled.diagnostics||[]).filter(x=>x.category===ts.DiagnosticCategory.Error);assert.equal(errors.length,0,'TypeScript syntax');
const ctx={module:{exports:{}},exports:{},Deno:{env:{get:()=>''}},Date,URL,Response,console,fetch};ctx.exports=ctx.module.exports;vm.createContext(ctx);
vm.runInContext(compiled.outputText,ctx,{timeout:2000});
const {selectTasks,validatePlan}=ctx.module.exports;
const doc={dailyPlans:{'2026-11-25':[{title:'研究计划',estimated:100,done:false},{title:'已完成',done:true,estimated:30}], '2026-11-26':[{title:'论文阅读',estimated:40,done:false}]}};
let r=selectTasks(doc,'2026-11-25','2026-11-25');assert.equal(r.count.total,2);assert.equal(r.count.done,1);assert.equal(r.items.length,2);
let v=validatePlan([{date:'2026-11-25',title:'研究计划',minutes:150}],doc,200);assert.equal(v.valid,true);assert(v.warnings.some(x=>x.includes('重名')));assert(v.warnings.some(x=>x.includes('超过')));
assert.equal(validatePlan([{date:'2026-11-25',title:'X',minutes:-4}],doc).valid,false);
assert.equal(validatePlan([{date:'bad-date',title:'X',minutes:30}],doc).valid,false);
assert.equal(validatePlan([{date:'2026-11-25',title:'X',minutes:30}],doc).can_apply,false);
assert(!src.includes(".insert(")&&!src.includes(".update(")&&!src.includes(".delete(")&&!src.includes(".upsert("),'No business write API in agent');
assert(src.includes('MAX_TOOL_CALLS = 6')&&src.includes('MAX_LLM_ROUNDS = 3'));
assert(src.includes('auth.getClaims(token)')&&src.includes('auth.getUser(token)'));
const html=fs.readFileSync(__dirname+'/../../frontend/index.html','utf8');
assert(html.includes("/functions/v1/little-agent-v16"));assert(html.includes('V1.6 单 Agent · 智能规划'));assert(html.includes('llbPlanPanel()'));
for(let i=0;i<3;i++){
  let p=html.indexOf('<script',i===0?0:((global.lastPos||0)+1));
  if(p<0)break;global.lastPos=p;let st=html.indexOf('>',p)+1;let end=html.indexOf('</script>',st);if(end<0)break;
  let content=html.slice(st,end);if(content.trim()&& !html.slice(p,st).includes('src=')){try{new vm.Script(content)}catch(e){if(!content.includes('application/ld+json'))throw e}}
}
console.log('PASS: 10 contract assertions incl TS compile, parser, auth, no writes, validation, frontend integration');
