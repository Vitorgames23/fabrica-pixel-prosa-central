# Continuidade dos processos da fábrica original

A fábrica já tem agendador de produção e sincronizador sem depender de uma resposta do Grok. O host precisa continuar ligado. Este PR endurece os dois loops existentes com flock exclusivo e limita o expoente do backoff do sync (evita overflow após falhas prolongadas). Não muda regras, agenda, flags, QC ou publicação.

## Revisão e ativação autorizada no box
- Revisar código e guardar backups das duas versões anteriores. Fazer bash -n dos dois loops; rodar node continuity-policy.test.mjs e node continuity-supervisor.mjs (somente leitura) em ambiente local autorizado, não no namespace restrito do comando-box. Requer Node 18.15+ e flock. O teste de política é independente de processos.
- Adoção: manter os loops antigos até uma janela de manutenção livre; não matar processos nem iniciar outro executor durante produção. Aplicar versão revisada ao diretório original, não executar scripts diretamente do clone GitHub. Confirmar que há só um loop de cada tipo. Não alterar DESLIGADO, agenda ou tentativas já registradas.
- Supervisor é somente relatório por padrão. Após validação do host e autorização de ativação, pode ser executado com --supervise, sob um lock externo exclusivo (flock em arquivo próprio) e o mecanismo de serviço já autorizado do host. Ele só tenta iniciar os scripts originais quando ausência de processo é observável, sem pause, sem ocupação identificada, com pelo menos 2 GB e sem PID ambíguo. Cooldown 5 min e no máximo um início por inspeção. Não mata processos, não remove flags, não altera credenciais, não produz por conta própria. Um pedido de restart não comprova sucesso: verificar pulso subsequente. Inspeção inconclusiva deve manter hold. Supervisão não acorda VM suspensa; não contornar limites do provedor.
- Não rodar em GitHub Actions hospedado como serviço infinito. Se o ambiente já não puder ficar ligado sem Grok, migrar somente por procedimento aprovado para host persistente independente.

Nove cenários da política JS executados em ambiente isolado ChatGPT. Testes reais dos scripts, lock, supervisor e reinício ainda pendentes no host. O PR não é instalação.
