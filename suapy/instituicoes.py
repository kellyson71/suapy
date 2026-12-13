"""Endereços públicos. A disponibilidade de cada API depende da instituição."""

INSTITUICOES = {
    "ifrn": "https://suap.ifrn.edu.br",
    "ifsp": "https://suap.ifsp.edu.br",
    "ifpb": "https://suap.ifpb.edu.br",
}


def url_instituicao(sigla: str) -> str:
    try:
        return INSTITUICOES[sigla.lower().strip()]
    except KeyError:
        raise ValueError("Instituição desconhecida. Use url_base para outro SUAP.") from None
