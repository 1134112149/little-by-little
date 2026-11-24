const fs=require('fs'),ts=require('typescript'),vm=require('vm'),assert=require('node:assert/strict'),path=require('path');
const root=path.resolve(__dirname,'../..');const src=fs.readFileSync(path.join(root,'supabase/functions/little-agent-v17/index.ts'),'utf8');
const code=ts.transpileModule(src.replace(/^import .*?;\s*$/m,''),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS}}).outputText;
const today=new Date();let future=new Date(today.getTime()+86400000).toISOString().slice(0,10);
const record={dailyPlans:{[future]:[{title:'实验报告',estimated:80,done:false}]},growthProjects:[{name:'AI产品课程',progress:0.6}],sessions:[{date:future,minutes:35,module:'科研'}]};
const dbCalls=[],outbound=[];let modelCount=0;
const client={auth:{async getClaims(t){return {data:{claims:{sub:'00000000-0000-0000-0000-111111111111',role:'authenticated'}},error:null}},async getUser(t){return {data:{user:{id:'00000000-0000-0000-0000-111111111111',email:'tester@example.com'}},error:null}}},from(table){assert.equal(table,'user_state');return {select(cols){return {eq(key,val){dbCalls.push({table,key,val});return {async maybeSingle(){return {data:{document:record,revision:3},error:null}}}}}}}}};
const outputByRole={
  Research:{key_points:[{point:'课程目标要可核查',source_ids:[1]}],knowledge_gaps:[],limitations:[]},
  Planning:{summary:'先做实验报告再复习课程',items:[{date:future,title:'复习北极星指标',minutes:50,reason:'知识复习',source_ids:[1]}],constraints:['科研截止日期'],missing_information:['需确认可用时段']},
  Reviewer:{issues:[{severity:'medium',detail:'现有日程并不代表真实空闲'}],unsupported_claims:[],suggestions:[],verdict:'reviewed'},
  Supervisor:{reply:'**核心建议**\n优先完成实验报告。\n**计划草案**\n明天复习北极星指标 [1]\n**依据与风险**\n真实空闲需确认。\n**需要用户确认**\n不执行写入。'}
};
const fakeFetch=async(url,opts)=>{outbound.push(String(url));if(String(url).includes('little-rag-v15'))return {ok:true,async json(){return {quality:'legacy_lexical',citations:[{citation:'[2]',filename:'北极星.docx',section:'定义',document_id:'doc1',quote:'北极星指标定义',index_version:'v14'}]}}};
if(String(url).includes('deepseek')){modelCount++;const request=JSON.parse(opts.body);const first=request.messages[0].content;const role=Object.keys(outputByRole).find(x=>first.includes('的 '+x+' 专业 Agent'));assert(role,'role '+first);return {ok:true,async json(){return {choices:[{message:{content:JSON.stringify(outputByRole[role])}}],usage:{prompt_tokens:130,completion_tokens:48,total_tokens:178}}}}};throw Error('Unexpected fetch')};
const mkClient=()=>client;
const ctx={module:{exports:{}},exports:{},console,Date,Intl,Response,URL,AbortSignal,Deno:{env:{get:k=>({SUPABASE_URL:'https://demo.supabase.co',SUPABASE_ANON_KEY:'anon-test',LITTLE_AI_ALLOWED_USERS:'tester@example.com',DEEPSEEK_API_KEY:'test-key'})[k]||''}},fetch:fakeFetch,createClient:mkClient};ctx.exports=ctx.module.exports;
vm.createContext(ctx);vm.runInContext(code,ctx,{timeout:4000});
const handler=ctx.module.exports.default.fetch;
(async()=>{
 const req=(body,token='jwt-test')=>new Request('https://example.com',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(body)});
 let out=await handler(req({action:'health'}));let h=await out.json();assert.equal(out.status,200);assert.equal(h.can_write_business_data,false);assert.equal(h.max_model_calls,4);
 out=await handler(req({action:'run',mode:'multi',query:'结合科研、课程资料和现有时间安排生成未来一周计划，不要写入。'}));let r=await out.json();assert.equal(out.status,200);assert(r.ok,JSON.stringify(r));assert.equal(modelCount,4);assert.equal(dbCalls.length,1);assert.equal(dbCalls[0].val,'00000000-0000-0000-0000-111111111111');assert.equal(r.write_performed,false);assert.equal(r.plan.items.length,1);assert.equal(r.usage.total_tokens,712);assert(r.trace.some(x=>x.role==='Reviewer'));assert.equal(r.citations[0].citation,'[1]');assert.equal(r.source_quality,'legacy_lexical');
 assert(outbound.filter(x=>x.includes('little-rag-v15')).length===1);
 out=await handler(new Request('https://example.com',{method:'POST',body:JSON.stringify({action:'run'})}));assert.equal(out.status,401);
 console.log('PASS mock E2E: health, user-scoped RLS query, RAG, four model roles, provenance, no writes, invalid auth');
})().catch(e=>{console.error(e);process.exitCode=1});
