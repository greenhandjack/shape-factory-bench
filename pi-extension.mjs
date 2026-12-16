import {execFileSync} from 'node:child_process';
import {appendFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const bridge=fileURLToPath(new URL('./bridge.py',import.meta.url));
export default function(pi){
  const schema=JSON.parse(process.env.FACTORY_SCHEMA);
  pi.registerTool({
    name:'factory',label:'Factory',description:'Operate the factory. The only map observation is the returned PNG. Start with observe; finish with submit.',
    parameters:schema,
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
