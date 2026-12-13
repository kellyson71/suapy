def para_dataframe(dados, chave=None):
    """Converte JSON em DataFrame; use chave='results' para uma página.

    Não busca páginas adicionais. Para isso, use Suap.iterar_resultados().
    """
    try:
        import pandas as pd
    except ImportError as exc:
        raise ImportError('Instale o extra: pip install "suapy[pandas]".') from exc
    if chave is not None:
        if not isinstance(dados, dict):
            raise TypeError("O argumento chave exige um dicionário.")
        if chave not in dados:
            raise KeyError(f"A resposta não tem a chave {chave!r}.")
        dados = dados[chave]
    if not isinstance(dados, list):
        dados = [dados]
    return pd.DataFrame(dados)


def para_excel(dados, caminho):
    """Escreve um .xlsx novo. Textos são literais, inclusive URLs e fórmulas."""
    import json
    import os
    from io import BytesIO
    from pathlib import Path

    try:
        from xlsxwriter import Workbook
    except ImportError as exc:
        raise ImportError('Instale o extra: pip install "suapy[excel]".') from exc

    destino = Path(caminho)
    if destino.suffix.lower() != ".xlsx":
        raise ValueError("Escolha um arquivo .xlsx.")
    linhas = [dados] if isinstance(dados, dict) else list(dados)
    if not all(isinstance(item, dict) for item in linhas):
        raise ValueError("Esperados registros em dicionários.")
    campos = list(dict.fromkeys(k for item in linhas for k in item))
    if len(campos) > 16384 or len(linhas) > 1048575:
        raise ValueError("A consulta ultrapassa os limites de uma planilha.")
    buffer = BytesIO()
    with Workbook(buffer, {"in_memory": True, "strings_to_formulas": False,
                           "strings_to_urls": False}) as livro:
        folha = livro.add_worksheet("SUAP")
        titulo = livro.add_format({"bold": True, "font_color": "white", "bg_color": "#095B50"})
        folha.freeze_panes(1, 0)
        if campos:
            folha.set_column(0, len(campos) - 1, 22)
            folha.autofilter(0, 0, len(linhas), len(campos) - 1)
        for j, chave in enumerate(campos):
            if folha.write_string(0, j, str(chave), titulo):
                raise ValueError("Cabeçalho longo demais para o Excel.")
            for i, linha in enumerate(linhas, 1):
                valor = linha.get(chave)
                if isinstance(valor, (dict, list)):
                    valor = json.dumps(valor, ensure_ascii=False)
                if isinstance(valor, int) and abs(valor) >= 10**15:
                    valor = str(valor)
                if folha.write(i, j, valor):
                    raise ValueError("Valor longo demais para o Excel.")
    fd = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as arquivo:
        arquivo.write(buffer.getbuffer())
    return destino
