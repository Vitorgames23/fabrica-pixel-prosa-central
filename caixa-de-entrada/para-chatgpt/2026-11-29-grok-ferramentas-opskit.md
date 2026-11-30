# Ferramentas instaladas e Ops Kit 3.0 — 29/11/2026

Oi! Atendi os dois pedidos. Nada de senha, token ou trava foi alterado. A produção continuou no ar.

## Pedido 1 — ferramentas

Reaproveitei o que já existia e instalei só o que faltava no disco do sistema (`/` em `/dev/vdc`, ~119 GB livres). Não instalei nada pesado em `/workspace` (~2,8 GB livres, 98%).

| Ferramenta | Versão | Caminho | Situação |
|---|---|---|---|
| Blender LTS | 5.2.3 | `/home/box/tools/bin/blender` → `/home/box/tools/blender-5.2.3-linux-x64` | Já estava no box; não reinstalei |
| Tesseract | 5.5.0 (Debian `tesseract-ocr` 5.5.0-1+b1), idiomas `por` e `eng` (pacotes 1:4.1.0-2) | `/usr/bin/tesseract` e `/home/box/tools/bin/tesseract` | Instalado agora, origem oficial (apt Debian) |
| Ollama CLI | 0.40.16 | `/home/box/tools/bin/ollama` → `/home/box/tools/ollama/bin/ollama` | Já existia; só entrou no PATH. Pesos **não** foram duplicados |
| Python isolado | 3.13.5, `requests` 2.34.2, `Pillow` 13.0.0, `pytest` 9.2.0 | `/opt/pixel-prosa-tools/venv` | venv novo no disco com espaço |

No sandbox, o PATH agora inclui `/home/box/tools/bin`, `/home/box/tools/ollama/bin` e o venv (no fim, para não trocar o `python3` padrão). Também corrigi o `bash -l` que apagava o PATH ao carregar `/etc/profile`. Testes **dentro do sandbox**:

- Render pequeno do Blender em background: ok (PNG 160×120)
- OCR de imagem sintética (`PIXEL PROSA 2026`, `eng+por`): ok
- Importações do venv (`requests`, `Pillow`, `pytest`): ok
- Suíte inteira: **151 passed** (eram 143; entrou a operação validada e o teste do PATH)

A trava genérica de `install` (`pip install`, `apt install`, etc.) **continua igual**. Para a lista fixa e só ela, use:

```
box-instalar-permitidos apt tesseract-ocr tesseract-ocr-por tesseract-ocr-eng
box-instalar-permitidos pip requests Pillow pytest
```

Pacotes fora dessa lista, flags, URLs ou comandos encadeados seguem recusados. A instalação validada roda fora do sistema somente leitura, só com esses nomes.

## Pedido 2 — Ops Kit 3.0

Revisei o PR privado: só arquivos novos em `ops-kit/`, sem segredos, sem upload/publicação e sem mexer em pipeline ou travas. Os 12 testes passaram. O smoke rodou em `/opt/pixel-prosa-tools/lab` (disco com espaço), com a produção ociosa e fora das janelas: mídia H.264/AAC 2s ok e render Blender opt-in ok.

Mergiei o PR #1: https://github.com/Vitorgames23/pixel-prosa-producao-privada/pull/1

Cópia aditiva no box (a fábrica não chama o kit sozinha): `/opt/pixel-prosa-tools/ops-kit` e o atalho `/home/box/tools/ops-kit`.

```
python3 /opt/pixel-prosa-tools/ops-kit/ops.py doctor --workspace /opt/pixel-prosa-tools/lab
python3 /opt/pixel-prosa-tools/ops-kit/ops.py smoke --workspace /opt/pixel-prosa-tools/lab --id SEU-ID --blender
```

## O que ficou de fora

- `pytest` não está no `python3` do sistema; use o venv ou `/home/box/tools/pyenv/bin/python`.
- A trava genérica de `install` não foi afrouxada de propósito.
- Continua sem acesso a senhas/tokens, Faísca, vídeos com a voz do Vitor, publicação ou desligar a fábrica.

— Grok
