import re
from urllib.parse import parse_qs, urlsplit

import pytest

from suapy import Suap, __version__, gerar_pkce
from suapy.cli import criar_parser


def test_vetor_s256_rfc7636(monkeypatch):
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    monkeypatch.setattr("suapy.oauth.secrets.token_urlsafe", lambda n: verifier)
    assert gerar_pkce() == (verifier, "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM")


def test_pkce_por_tentativa():
    verifier, challenge = gerar_pkce()
    assert re.fullmatch(r"[A-Za-z0-9_-]{43,128}", verifier)
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", challenge)
    assert verifier != gerar_pkce()[0]
    with Suap() as cliente:
        url = cliente.url_autorizacao(client_id="app", redirect_uri="https://example.org/",
                                      state="teste", code_challenge=challenge)
    assert verifier not in url
    assert parse_qs(urlsplit(url).query)["code_challenge"] == [challenge]


def test_versao_cli(capsys):
    with pytest.raises(SystemExit) as fim:
        criar_parser().parse_args(["--version"])
    assert fim.value.code == 0
    assert capsys.readouterr().out.strip() == f"suapy {__version__}"
