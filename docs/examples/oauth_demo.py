"""Armazenamento para uma demonstração local com um único processo."""

import os
import secrets
from collections import OrderedDict
from threading import Lock

from suapy.web import OAuthWeb

_tentativas = OrderedDict()
_lock = Lock()


def fluxo():
    return OAuthWeb(
        client_id=os.environ["SUAP_CLIENT_ID"],
        client_secret=os.environ["SUAP_CLIENT_SECRET"],
        redirect_uri=os.environ["SUAP_REDIRECT_URI"],
        url_base=os.getenv("SUAP_URL", "https://suap.ifrn.edu.br"),
    )


def iniciar():
    sessao = {}
    oauth = fluxo()
    url = oauth.iniciar(sessao)
    chave = secrets.token_urlsafe(32)
    with _lock:
        _tentativas[chave] = sessao
        if len(_tentativas) > 512:
            _tentativas.popitem(last=False)
    return url, chave, oauth.redirect_uri.startswith("https://")


def concluir(chave, query):
    with _lock:
        sessao = _tentativas.pop(chave, {})
    perfil = fluxo().concluir(sessao, query)
    return {"nome": perfil.nome, "aluno_ativo": perfil.aluno_ativo}
