"""Gere o painel de demonstração sem login."""
from pathlib import Path
from suapy.painel import painel_html

dados = {
    "percentual_cumprida": 75,
    "disciplinas_obrigatórias": {"ch_esperada": 2400, "ch_cumprida": 1920},
    "disciplinas_optativas": {"ch_esperada": 240, "ch_cumprida": 120},
    "atividades_complementares": {"ch_esperada": 160, "ch_cumprida": 160},
    "prática_profissional": {"ch_esperada": 400, "ch_cumprida": 200},
}
if __name__ == "__main__":
    with Path("painel-demo.html").open("x", encoding="utf-8") as arquivo:
        arquivo.write(painel_html(dados, demonstracao=True))
