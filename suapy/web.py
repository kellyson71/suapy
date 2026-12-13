"""Fluxo Authorization Code para clientes confidenciais com sessão no servidor."""

import secrets
import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from .client import Suap
from .exceptions import SuapAuthError
from .oauth import gerar_pkce


@dataclass(frozen=True)
class OAuthWeb:
    client_id: str
    client_secret: str = field(repr=False)
    redirect_uri: str
    url_base: str = "https://suap.ifrn.edu.br"
    scope: str | None = None

    def __post_init__(self):
        if not self.client_id or not self.client_secret:
            raise ValueError("Configure as credenciais do cliente.")
        for url in (self.redirect_uri, self.url_base):
            partes = urlsplit(url)
            local = partes.hostname in {"localhost", "127.0.0.1", "::1"}
            if (not partes.hostname or partes.username is not None or partes.fragment
                    or not (partes.scheme == "https" or (local and partes.scheme == "http"))):
                raise ValueError("Use HTTPS ou um endereço local de desenvolvimento.")

    def iniciar(self, sessao):
        state = secrets.token_urlsafe(32)
        verifier, challenge = gerar_pkce()
        sessao["suapy_oauth"] = {
            "state": state, "verifier": verifier, "expira": time.time() + 600,
            "base": self.url_base, "client_id": self.client_id, "uri": self.redirect_uri,
        }
        with Suap(self.url_base) as cliente:
            return cliente.url_autorizacao(
                client_id=self.client_id, redirect_uri=self.redirect_uri, state=state,
                code_challenge=challenge, scope=self.scope)

    def concluir(self, sessao, query):
        tentativa = sessao.pop("suapy_oauth", None)
        recebido = query.get("state")
        if (not tentativa or tentativa["expira"] <= time.time()
                or tentativa["base"] != self.url_base or tentativa["client_id"] != self.client_id
                or tentativa["uri"] != self.redirect_uri or not isinstance(recebido, str)
                or not secrets.compare_digest(tentativa["state"].encode(), recebido.encode())):
            raise SuapAuthError("Autorização inválida ou expirada.")
        if "error" in query or not query.get("code"):
            raise SuapAuthError("Autorização não concluída.")
        with Suap(self.url_base) as cliente:
            cliente.login_oauth(
                code=query["code"], client_id=self.client_id, client_secret=self.client_secret,
                redirect_uri=self.redirect_uri, code_verifier=tentativa["verifier"])
            return cliente.obter_perfil()
