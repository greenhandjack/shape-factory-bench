import {execFileSync} from 'node:child_process';
import {appendFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const bridge=fileURLToPath(new URL('./bridge.py',import.meta.url));
export default function(pi){
  const lesson=process.env.FACTORY_LESSON;
  const repairFields=['SF-010','shift-change','SF-018','SF-019','SF-020','handover-after-trimming','masked-assembly-jam','four-storey-rate-audit'].includes(lesson)?{diagnosis:{type:'string',description:'Fault diagnosis and verification evidence for submit.'}}:
    ['SF-013','overflow-contract'].includes(lesson)?{diagnosis:{type:'string'},plan:{type:'string'},forecast:{type:'array',items:{type:'integer',minimum:0},minItems:6,maxItems:6}}:
    ['SF-011','SF-012','junction-iris','junction-onyx'].includes(lesson)?{diagnosis:{type:'string'},forecast:{type:'array',items:{type:'integer',minimum:0},minItems:3,maxItems:3}}:{};
  pi.registerTool({
    name:'factory',label:'Factory',description:'Operate the factory. The only map observation is the returned PNG. Start with observe; finish with submit.',
    parameters:{type:'object',properties:{op:{type:'string',enum:['observe','inspect','test','edit','reset','step','submit']},edits:{type:'array',items:{type:'array',items:{}}},ticks:{type:'integer'},x:{type:'integer'},y:{type:'integer'},...repairFields},required:['op'],additionalProperties:false},
    async execute(_id,args){
      const r=JSON.parse(execFileSync(process.env.FACTORY_PY,[bridge,process.env.FACTORY_RUN],{
        input:JSON.stringify(args),encoding:'utf8',windowsHide:true,maxBuffer:8000000,timeout:15000
      }));
      return {content:[{type:'text',text:r.feedback ?? r.message},{type:'image',mimeType:r.mime,data:r.image}],details:{}};
    }
  });
  pi.on('tool_call',event=>event.toolName==='factory'?undefined:{block:true,reason:'Only factory controls are available.'});
  pi.on('before_provider_request',event=>{
    const p={...event.payload,max_tokens:32768};
    const imageBlocks=(p.messages||[]).flatMap(m=>Array.isArray(m.content)?m.content:[]).filter(b=>b.type==='image_url');
    const inline=imageBlocks.filter(b=>b.image_url?.url?.startsWith('data:image/')).length;
    appendFileSync(path.join(process.env.FACTORY_RUN,'requests.jsonl'),JSON.stringify({
      model:p.model,tools:(p.tools||[]).map(t=>t.function?.name),images:imageBlocks.length,inline
    })+'\n');
    return p;
  });
}
