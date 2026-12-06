const {test}=require("node:test");
const assert=require("node:assert/strict");
const {analisar,rotina}=require("./painel-status.js");
const now=Date.parse("2026-12-06T18:07:00Z");
const st={data:"2026-12-06",atualizado:"2026-12-06T18:06:50Z"};
test("sinal recente",()=>assert.equal(analisar(st,now),"atual"));
test("cache não é ao vivo",()=>assert.equal(analisar(st,now,true),"cache"));
test("dados sem fuso ou futuros não são válidos",()=>{
  assert.equal(analisar({...st,atualizado:"2026-12-06 18:06"},now),"sem_dados");
  assert.equal(analisar({...st,atualizado:"2026-12-06T19:00:00Z"},now),"sem_dados");
});
test("três minutos e data antiga invalidam o sinal",()=>{
  assert.equal(analisar({...st,atualizado:"2026-12-06T18:03:59Z"},now),"antigo");
  assert.equal(analisar({...st,data:"2026-12-05"},now),"antigo");
});
test("consulta usa dia de Brasília, não UTC",()=>{
  let t=Date.parse("2026-12-07T01:00:15Z");
  assert.equal(analisar({data:"2026-12-06",atualizado:"2026-12-07T01:00:00Z"},t),"atual");
});
test("demarca horário sem inventar início",()=>assert.match(rotina(15*3600,"cache","trabalhando"),/início não confirmado/));
test("atividade recente confirmada",()=>assert.match(rotina(16*3600+4,"atual","trabalhando"),/confirmado pelo estado/));
test("cronograma indica previsão",()=>assert.match(rotina(14*3600,"sem_dados",null),/previsto/));
const fs=require("node:fs");
const vm=require("node:vm");
test("preserva a fábrica de oito robôs e mantém abas do print",()=>{
 const html=fs.readFileSync("index.html","utf8"), app=fs.readFileSync("app.js","utf8");
 for(const r of ["Farelo","Tinta","Eco","Lente","Tesoura","Selo","Pincel","Ronda"]) assert.ok(app.includes('"'+r+'"'));
 for(const tab of ["escritorio","fabricas","versao-operacional","canais","agenda","ultimo","longo","historico","linha"]) assert.ok(html.includes('id="'+tab+'"'));
 const status = html.indexOf('src="painel-status.js"');
 const appStart = html.search(/src="app\.js(?:\?v=\d+)?"/);
 assert.ok(status >= 0 && appStart > status);
});
test("cache offline normaliza query e marca a cópia como histórica",async()=>{
 const events={}, held=new Map();
 const code=fs.readFileSync("sw.js","utf8");
 let online=true;
 vm.runInNewContext(code,{URL,Response,Headers,self:{location:{origin:"https://painel.example"},addEventListener:(n,f)=>events[n]=f},
   caches:{open:async()=>({put:async(k,v)=>held.set(k,v),match:async(k)=>held.get(k)?.clone()})},
   fetch:async()=>{if(!online)throw Error("offline");return new Response('{"ok":true}');}});
 const poll=async id=>{let p;events.fetch({request:{method:"GET",url:"https://painel.example/data/status.json?t="+id},respondWith:v=>p=v});return p;};
 assert.equal((await poll(1)).headers.get("X-Pixel-Cache"),null);
 online=false;
 const saved=await poll(2);
 assert.equal(saved.headers.get("X-Pixel-Cache"),"1");
 assert.deepEqual(await saved.json(),{ok:true});
});
