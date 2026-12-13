import asyncio
import threading
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import pytest

from suapy import Suap, SuapAsync, SuapAuthError, para_excel, url_instituicao
from suapy.cli import criar_parser, executar_consulta
from suapy.painel import painel_html, salvar_painel
from suapy.web import OAuthWeb


def resposta(status, **dados):
    return Mock(status_code=status, json=Mock(return_value=dados))


@pytest.mark.parametrize("novo", [None, "rotacionado"])
def test_renovacao_oauth(novo):
    tokens = {"token_type": "Bearer", "access_token": "novo"}
    if novo:
        tokens["refresh_token"] = novo
    with Suap() as cliente:
        cliente.sessao.request = Mock(side_effect=[
            resposta(200, token_type="Bearer", access_token="antigo", refresh_token="r"),
            resposta(401), resposta(200, **tokens), resposta(200, ok=True)])
        cliente.login_oauth(code="c", client_id="id", client_secret="senha",
                            redirect_uri="https://example.com/", code_verifier="v")
        assert cliente.get("/api/") == {"ok": True}
        assert cliente.refresh_token == (novo or "r")
        assert cliente.sessao.headers["Authorization"] == "Bearer novo"
        troca = cliente.sessao.request.call_args_list[2]
        assert troca.args[1].endswith("/o/token/")
        assert troca.kwargs["data"] == {"grant_type": "refresh_token", "refresh_token": "r"}
        assert troca.kwargs["auth"] == ("id", "senha")
    assert cliente._oauth_auth is cliente.token is cliente.refresh_token is None


@pytest.mark.parametrize("refresh,quantidade", [({}, 2), ({"refresh_token": "r"}, 4)])
def test_sem_loop(refresh, quantidade):
    with Suap() as cliente:
        token = resposta(200, token_type="Bearer", access_token="a", **refresh)
        cliente.sessao.request = Mock(side_effect=[token, resposta(401), token, resposta(401)])
        cliente.login_oauth(code="c", client_id="id", client_secret="s",
                            redirect_uri="https://ex.org", code_verifier="v")
        with pytest.raises(SuapAuthError):
            cliente.get("/api/")
        assert cliente.sessao.request.call_count == quantidade


def test_async():
    principal = threading.get_ident()

    def enviar(*args, **kwargs):
        assert threading.get_ident() != principal
        return next(respostas)

    respostas = iter([resposta(200, access="a", refresh="r"),
                      resposta(200, results=[1], next="?page=2"),
                      resposta(200, results=[2])])

    async def executar():
        async with SuapAsync() as cliente:
            await cliente.login("aluno", "mock")
            pagina = await cliente.ensino.obter_periodos_letivos()
            assert [i async for i in cliente.iterar_resultados(pagina)] == [1, 2]
        with pytest.raises(RuntimeError):
            await cliente.get("/")

    with patch("requests.Session.request", side_effect=enviar):
        asyncio.run(executar())


def test_painel(tmp_path):
    dados = {"percentual_cumprida": "76,5%", "<img>": {"ch_cumprida": 20, "ch_esperada": 60}}
    caminho = tmp_path / "relatorio.html"
    cliente = Mock()
    cliente.ensino.obter_requisitos_conclusao.return_value = dados
    executar_consulta(cliente, criar_parser().parse_args(["painel", "--saida", str(caminho)]))
    html = caminho.read_text(encoding="utf-8")
    assert "76,5%" in html and "40 h pendentes" in html
    assert "<img>" not in html and "&lt;img&gt;" in html
    assert "Nenhum requisito" in painel_html({})
    with pytest.raises(FileExistsError):
        salvar_painel({}, caminho)


def test_excel(tmp_path):
    pytest.importorskip("xlsxwriter")
    leitor = pytest.importorskip("openpyxl")
    arquivo = tmp_path / "dados.xlsx"
    dados = [{"aluno": "0001", "nome": "=1+1", "nota": 9.5, "site": "https://example.org"}]
    cliente = Mock()
    cliente.iterar_resultados.return_value = iter(dados)
    args = criar_parser().parse_args(["periodos", "--formato", "xlsx", "--saida", str(arquivo)])
    executar_consulta(cliente, args)
    livro = leitor.load_workbook(arquivo)
    planilha = livro.active
    assert planilha["A2"].value == "0001"
    assert planilha["B2"].data_type == "s"
    assert planilha["C2"].value == 9.5
    assert not planilha["D2"].hyperlink
    livro.close()
    with pytest.raises(FileExistsError):
        para_excel(dados, arquivo)


def test_instituicoes():
    for sigla in ("IFRN", "IFPB", "IFSP"):
        assert url_instituicao(sigla) == f"https://suap.{sigla.lower()}.edu.br"
    with pytest.raises(ValueError):
        url_instituicao("desconhecida")


def test_fluxo_web():
    fluxo = OAuthWeb("app", "privado", "https://example.org/retorno")
    assert "privado" not in repr(fluxo)
    sessao = {}
    with patch.object(Suap, "login_oauth") as login, patch.object(Suap, "obter_perfil") as perfil:
        for caso in ("expirou", "state", "cancelou", "ok"):
            url = fluxo.iniciar(sessao)
            state = parse_qs(urlsplit(url).query)["state"][0]
            query = {"code": "c", "state": state}
            if caso == "expirou":
                sessao["suapy_oauth"]["expira"] = 0
            if caso == "state":
                query["state"] = "outro"
            if caso == "cancelou":
                query["error"] = "access_denied"
            if caso == "ok":
                assert fluxo.concluir(sessao, query) == perfil.return_value
            with pytest.raises(SuapAuthError):
                fluxo.concluir(sessao, query)
            assert not sessao
        login.assert_called_once()


@pytest.mark.parametrize("framework", ["flask", "fastapi"])
def test_aplicacoes(framework, monkeypatch):
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "docs/examples"))
    monkeypatch.setenv("SUAP_CLIENT_ID", "app")
    monkeypatch.setenv("SUAP_CLIENT_SECRET", "privado")
    monkeypatch.setenv("SUAP_REDIRECT_URI", "http://localhost:8000/retorno")
    pytest.importorskip(framework)
    async def exercitar(get):
        url = (await get("/entrar")).headers["location"]
        state = parse_qs(urlsplit(url).query)["state"][0]
        retorno = "/retorno?code=ok&state=" + state
        assert (await get(retorno)).status_code == 200
        assert (await get(retorno)).status_code == 403

    async def executar():
        import httpx
        if framework == "flask":
            from app_flask import app
            with app.test_client() as cliente:
                async def get(url):
                    return cliente.get(url)
                await exercitar(get)
        else:
            from app_fastapi import app
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                         base_url="http://localhost") as cliente:
                await exercitar(cliente.get)

    pytest.importorskip("httpx")
    with patch.object(Suap, "login_oauth"), patch.object(
            Suap, "obter_perfil", return_value=SimpleNamespace(nome="Ana", aluno_ativo=True)):
        asyncio.run(executar())


def resolver(request, perfil):
    from django.contrib.auth import get_user_model
    if perfil.aluno_ativo:
        return get_user_model().objects.get(username="teste")
    return None


def test_django():
    django = pytest.importorskip("django")
    from django.conf import settings
    if settings.configured:
        pytest.skip("O teste exige configuração Django isolada.")
    settings.configure(
        DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
        SECRET_KEY="teste", SESSION_ENGINE="django.contrib.sessions.backends.cache",
        ROOT_URLCONF="suapy.django", ALLOWED_HOSTS=["testserver"],
        MIDDLEWARE=["django.contrib.sessions.middleware.SessionMiddleware"],
        INSTALLED_APPS=["django.contrib.auth", "django.contrib.contenttypes"],
        SUAP_OAUTH=dict(client_id="id", client_secret="secret",
                        redirect_uri="https://testserver/retorno/"),
        SUAP_USER_RESOLVER=__name__ + ".resolver", LOGIN_REDIRECT_URL="/perfil/")
    django.setup()
    from django.test import Client
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    call_command("migrate", verbosity=0)
    usuario = get_user_model().objects.create_user(username="teste")
    cliente = Client()
    with patch.object(Suap, "login_oauth"), patch.object(
            Suap, "obter_perfil") as obter:
        for ativo in (False, True):
            obter.return_value = SimpleNamespace(aluno_ativo=ativo, is_active=True)
            url = cliente.get("/entrar/").url
            state = parse_qs(urlsplit(url).query)["state"][0]
            r = cliente.get("/retorno/", {"state": state, "code": "ok"})
            assert r.status_code == (302 if ativo else 403)
        assert r.url == "/perfil/"
        assert cliente.session["_auth_user_id"] == str(usuario.pk)
