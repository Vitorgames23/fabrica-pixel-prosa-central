#!/home/box/tools/multiagente-venv/bin/python
"""Teste real de handshake MCP (stdio e HTTP): initialize -> list_tools -> call_tool. Não imprime tokens.
  testar_mcp.py stdio | http [--url http://127.0.0.1:8795/mcp] [--agente chatgpt]"""
import asyncio, json, sys
from mcp.client.session import ClientSession

a = sys.argv[1:]
modo = a[0] if a else "stdio"
URL = a[a.index("--url") + 1] if "--url" in a else "http://127.0.0.1:8795/mcp"
AG = a[a.index("--agente") + 1] if "--agente" in a else "chatgpt"


def texto(r):
    return " ".join(getattr(c, "text", "") for c in r.content)[:300]


async def exercitar(s):
    init = await s.initialize()
    print("initialize OK:", init.server_info.name, "protocolo", init.protocol_version)
    tl = await s.list_tools()
    nomes = [t.name for t in tl.tools]
    print(f"list_tools OK: {len(nomes)} ferramentas:", ", ".join(nomes))
    for proib in ("upload", "publicar", "enviar_video", "ler_token"):
        assert not any(proib in n for n in nomes), proib
    r = await s.call_tool("quem_sou_eu", {}); print("call quem_sou_eu:", texto(r))
    r = await s.call_tool("status_fabrica", {}); print("call status_fabrica:", texto(r)[:200], "...")
    r = await s.call_tool("ler_arquivo", {"caminho": "/workspace/entrega/youtube-api/token_pixel.json"})
    print("call ler_arquivo(token) -> bloqueado?", r.is_error, texto(r)[:120])
    r = await s.call_tool("registrar_log", {"tipo": "teste", "resumo": f"handshake MCP {modo} ok (teste automático)"})
    print("call registrar_log:", "erro" if r.is_error else "ok")


async def main():
    if modo == "stdio":
        from mcp.client.stdio import stdio_client, StdioServerParameters
        p = StdioServerParameters(command="/home/box/tools/canal-pipeline/multiagente/mcp_server.py", args=["stdio"],
                                  env={"MA_AGENTE": "grok", "MA_DADOS": "/tmp/ma-teste-stdio", "PATH": "/usr/bin:/bin", "TZ": "America/Sao_Paulo"})
        async with stdio_client(p) as (r, w):
            async with ClientSession(r, w) as s:
                await exercitar(s)
    else:
        import httpx2
        from mcp.client.streamable_http import streamable_http_client
        tok = json.load(open("/home/box/tools/multiagente-segredos/mcp_tokens.json"))[AG]
        async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {tok}"}, timeout=120) as hc:
            async with streamable_http_client(URL, http_client=hc) as streams:
                async with ClientSession(streams[0], streams[1]) as s:
                    await exercitar(s)

asyncio.run(main())
