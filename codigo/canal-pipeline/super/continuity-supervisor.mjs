// Host-local supervisor; report-only by default. No publication or new pipeline.
import {restartDecision} from "./continuity-policy.mjs";
import {readFileSync,readdirSync,existsSync,statfsSync} from "node:fs";
import {spawn} from "node:child_process";
import {basename} from "node:path";
const root="/home/box/tools/canal-pipeline";
const state="/workspace/entrega/canal-auto";
const configs=[
 {name:"production",script:root+"/bin/fabrica-autonoma-loop",dir:state+"/autonomo"},
 {name:"sync",script:root+"/multiagente/sincronizar-github-loop",dir:state+"/multiagente-sync"}
];
const enabled=process.argv.length===3 && process.argv[2]==="--supervise";
if(process.argv.length>2&&!enabled) throw Error("unknown option");
const last=new Map();
function inspect(){
 let processes=[],inspectionOk=true;
 try {
  for(const id of readdirSync("/proc").filter(x=>/^\d+$/.test(x))){
    try{const args=readFileSync("/proc/"+id+"/cmdline","utf8").split("\0").filter(Boolean);processes.push({id,args});}
    catch(e){if(!["ENOENT","ESRCH"].includes(e.code))inspectionOk=false;}
  }
 }catch{inspectionOk=false;}
 let disk=null;
 try{const st=statfsSync(state);disk=Number(st.bavail)*Number(st.bsize)/1e9;}catch{}
 const busy=processes.some(p=>p.args.some(a=>/canal-pipeline\/(?:rodar\.sh|etapas\/|gameplay\/(?:gravar|rodar-gameplay|jogos\/.*\/produzir)|bin\/fabrica-canal|bin\/fabrica-autonoma$|multiagente\/sincronizar-github-ciclo)/.test(a)));
 const checks=configs.map(c=>{
  const running=processes.some(p=>p.args.some(a=>a===c.script||basename(a)===basename(c.script)));
  let pid=null,ambiguous=!inspectionOk;
  try{pid=readFileSync(c.dir+"/loop.pid","utf8").trim();if(pid&&(!/^\d+$/.test(pid)||(!running&&processes.some(p=>p.id===pid))))ambiguous=true;}catch(e){if(e.code!=="ENOENT")ambiguous=true;}
  const decision=restartDecision({enabled,paused:existsSync(c.dir+"/DESLIGADO"),running,ambiguous,busy,disk,scriptReady:existsSync(c.script)});
  return {name:c.name,decision};
 });
 console.log(JSON.stringify({schema:1,mode:enabled?"supervise":"read_only",disk_gb:disk,inspection_ok:inspectionOk,checks,auto_publish:false}));
 if(enabled){
  // A single start per inspection, at least five minutes between attempts per loop.
  for(const check of checks){
   if(check.decision!=="eligible_restart"||Date.now()-(last.get(check.name)||0)<300000)continue;
   const c=configs.find(x=>x.name===check.name);
   if(existsSync(c.dir+"/DESLIGADO"))continue;
   last.set(check.name,Date.now());
   const child=spawn("/bin/bash",[c.script],{stdio:"ignore",detached:true});
   child.on("error",e=>console.error("restart failed",check.name,e.code));
   child.unref();
   console.log(JSON.stringify({event:"restart_requested",name:check.name,confirmed:false}));
   break;
  }
 }
}
inspect();
if(enabled)setInterval(inspect,60000);
