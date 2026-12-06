const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const html = fs.readFileSync(__dirname+"/index.html", "utf8");
const css = fs.readFileSync(__dirname+"/style.css", "utf8");
test("A nova equipe é acessível pela navegação e tem quatro nomes únicos",()=>{
 assert.match(html,/<a href="#equipe">Equipe<\/a>/);
 assert.match(html,/<section id="equipe" class="card" aria-labelledby="equipe-titulo">/);
 assert.deepEqual([...html.matchAll(/data-robo="([^"]+)"/g)].map(x=>x[1]),["farol","prisma","pulso","vigia"]);
});
test("O painel não confunde perfil de trabalhador com IA verificada",()=>{
 const parte=html.split('<section id="equipe"')[1].split("</section>")[0];
 assert.match(parte,/ativação dos modelos ainda não foi verificada/);
 assert.match(parte,/Nenhum robô publica vídeos/);
 assert.equal((parte.match(/aria-hidden="true"/g)||[]).length,4);
 assert.match(css,/minmax\(min\(100%,13rem\),1fr\)/);
});
test("O cache recebe nova versão para atualizar o painel instalado",()=>{
 assert.match(fs.readFileSync(__dirname+"/sw.js","utf8"),/fabrica-pixel-prosa-v9/);
});
test("A revisão local não envia dados e está no cache de navegação",()=>{
 const page=fs.readFileSync(__dirname+"/revisao-local.html","utf8");
 const sw=fs.readFileSync(__dirname+"/sw.js","utf8");
 assert.match(html,/href="revisao-local\.html"/);
 assert.match(page,/connect-src 'none'/);
 assert.match(page,/form-action 'none'/);
 assert.match(sw,/"revisao-local\.html",/);
 assert.match(sw,/"revisao-local\.js",/);
});
