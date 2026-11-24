const fs=require('fs'),ts=require('typescript'),vm=require('vm'),assert=require('assert');
const raw=fs.readFileSync(__dirname+'/../../supabase/functions/little-agent-v16/index.ts','utf8').replace(/^import .*?;\s*$/m,'');
const code=ts.transpileModule(raw,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS}}).outputText;
const data={dailyPlans:{'2026-11-24':[ {title:'科研实验', estimated:150, done:false} ]}, growthProjects:[{title:'AI PM课程',progress:0.6}],sessions:[]};
const fetchLog=[];
const env={SUPABASE_URL:'https://example.supabase.co',SUPABASE_ANON_KEY:'test-publishable',LITTLE_AI_ALLOWED_USERS:'tester@example.test',DEEPSEEK_API_KEY:'fake'};
let n=0;
async function fakeFetch(url,opts){fetchLog.push(String(url));if(String(url).includes('deepseek')){n++;
  const message=n===1?{role:'assistant',content:null,tool_calls:[
  {id:'abc',type:'function',function:{name:'get_workbench_snapshot',arguments:JSON.stringify({scopes:['tasks','learning'],start_date:'2026-11-24',end_date:'2026-11-30'})}},
  {id:'def',type:'function',function:{name:'search_documents',arguments:'{"query":"AI 产品课程"}'}}
  ]}:{role:'assistant',content:'**核心建议**：结合科研任务与课程资料先制定草稿；需审批后写入。'};
  return new Response(JSON.stringify({choices:[{message}],usage:{prompt_tokens:100,completion_tokens:20,total_tokens:120}}),{status:200});}
  if(String(url).includes('little-rag-v15'))return new Response(JSON.stringify({quality:'reranked',citations:[{citation:'[1]',filename:'学习资料.docx',section:'正文',quote:'AI产品课程学习计划',document_id:'doc-id'}]}),{status:200});
  throw Error('Unknown external call');
}
function createClient(){
 return {
   auth:{getClaims:async()=>({data:{claims:{sub:'u-uuid',role:'authenticated'}},error:null}),
         getUser:async()=>({data:{user:{id:'u-uuid',email:'tester@example.test'}},error:null})},
   from:(table)=>{
     assert.equal(table,'user_state');
     return {select(){return this},eq(){return this},maybeSingle:async()=>({data:{document:data,revision:2,updated_at:'2026-11-24T00:00:00Z'},error:null})};
   }
 };
}
const ctx={module:{exports:{}},exports:{},Deno:{env:{get:(k)=>env[k]}},Response,Request,AbortSignal,Date,JSON,Map,Set,console,fetch:fakeFetch,createClient};ctx.exports=ctx.module.exports;vm.createContext(ctx);vm.runInContext(code,ctx);
(async()=>{
  const handler=ctx.module.exports.default.fetch;
  const post=(obj,headers={'authorization':'Bearer access-token'})=>new Request('https://agent.test',{method:'POST',headers,body:JSON.stringify(obj)});
  let r=await handler(post({action:'health'}));let j=await r.json();assert.equal(r.status,200);assert.equal(j.can_write_business_data,false);
  r=await handler(post({action:'run',query:'结合我本周的科研任务和学习资料安排课程计划'}));j=await r.json();assert.equal(r.status,200);assert.equal(j.ok,true,JSON.stringify(j));assert.equal(j.tool_calls,2);assert.equal(j.trace.filter(x=>x.kind==='tool').length,2);assert.equal(j.citations[0].filename,'学习资料.docx');assert.equal(j.usage.total_tokens,240);assert.equal(j.write_performed,false);assert(fetchLog.some(x=>x.includes('little-rag-v15')));
  r=await handler(post({action:'health'},{}));assert.equal(r.status,401);
  console.log('PASS: signed health, 2 DeepSeek tool calls, RLS read+RAG, trace, token usage, no write, missing auth 401');
})().catch(e=>{console.error(e);process.exit(1)});
