"""Painel acadêmico local. Não depende de JavaScript nem de serviços externos."""

import math
import os
from html import escape
from pathlib import Path


def numero(valor):
    try:
        n = float(str(valor).strip().rstrip("%").replace(",", "."))
    except ValueError:
        return None
    return n if math.isfinite(n) and n >= 0 else None


def texto(n):
    return "—" if n is None else f"{n:,.1f}".removesuffix(".0").translate(
        str.maketrans(".,", ",."))


def painel_html(dados, *, demonstracao=False):
    if not isinstance(dados, dict):
        raise ValueError("Esperada uma resposta de requisitos de conclusão.")
    total = numero(dados.get("percentual_cumprida"))
    if total is not None and total > 100:
        total = None
    itens = []
    for nome, grupo in dados.items():
        if not isinstance(grupo, dict) or "ch_esperada" not in grupo:
            continue
        meta, feito, falta = (numero(grupo.get(k)) for k in
                              ("ch_esperada", "ch_cumprida", "ch_pendente"))
        if falta is None and feito is not None and meta is not None:
            falta = max(0, meta - feito)
        pct = min(100, 100 * (feito / meta)) if meta and feito is not None else None
        titulo = escape(str(nome).replace("_", " "))
        barra = (f'<progress max="100" value="{pct}" aria-label="{titulo}"></progress>'
                 if pct is not None else "")
        itens.append(f'''<section><div><h3>{titulo}</h3><b>{texto(pct)}{"%" if pct is not None else ""}</b></div>
        {barra}<div><span>{texto(feito)} de {texto(meta)} h</span>
        <span>{texto(falta)} h pendentes</span></div></section>''')
    rotulo = "Exemplo · dados fictícios" if demonstracao else "Requisitos de conclusão"
    valor = texto(total) + ("%" if total is not None else "")
    return f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Progresso acadêmico · Suapy</title>
<style>
*{{box-sizing:border-box}}body{{margin:0 auto;padding:32px 20px;max-width:800px;color:#0b3831;
background:#f3f7f5;font:16px/1.45 system-ui,sans-serif}}
div,header,article{{display:flex;justify-content:space-between;align-items:center;gap:10px}}
header{{margin-bottom:24px}}strong{{font-size:32px;letter-spacing:-2px}}em{{font-style:normal;color:#098568}}
article{{background:#06372f;color:white;border-radius:24px;padding:32px}}
h1,h2,h3{{margin:0;line-height:1.18}}h1{{font-size:clamp(24px,5vw,36px);letter-spacing:-1px}}
p{{color:#b9e9d9;margin:10px 0 0}}h2{{font-size:21px;margin:28px 0 16px}}
aside{{background:conic-gradient(#62efbe {total or 0}%,#28594e 0);padding:10px;border-radius:50%}}
aside b{{display:grid;place-items:center;background:#06372f;width:116px;height:116px;border-radius:50%;font-size:27px}}
section{{background:white;border-radius:16px;padding:20px 24px;margin-bottom:12px;border:1px solid #dae7e0}}
h3{{font-size:18px;overflow-wrap:anywhere}}h3:first-letter{{text-transform:uppercase}}
span,footer{{font-size:14px;color:#48645c}}progress{{width:100%;height:10px;margin:14px 0 10px;
border:0;appearance:none;border-radius:12px;overflow:hidden;background:#e4eeea}}
progress::-webkit-progress-bar{{background:#e4eeea}}progress::-webkit-progress-value{{background:#099372}}
progress::-moz-progress-bar{{background:#099372}}footer{{margin-top:22px}}
@media(max-width:520px){{article{{padding:20px;flex-direction:column-reverse;text-align:center}}
section{{padding:16px}}span{{font-size:13px}}}}
</style>
<header><strong>sua<em>py</em></strong><span>{rotulo}</span></header>
<article><main><h1>Progresso acadêmico</h1><p>Percentual informado pelo SUAP</p></main>
<aside><b>{valor}</b></aside></article><h2>Carga horária por requisito</h2>
{"".join(itens) or "Nenhum requisito disponível."}
<footer>Os traços indicam dados indisponíveis. Este relatório é uma cópia local.</footer></html>'''


def salvar_painel(dados, caminho):
    destino = Path(caminho)
    if destino.suffix.lower() != ".html":
        raise ValueError("Escolha um arquivo .html.")
    html = painel_html(dados)
    fd = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as arquivo:
        arquivo.write(html)
    return destino
