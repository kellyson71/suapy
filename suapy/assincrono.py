"""Adaptador asyncio. Uma fila por cliente protege a sessão e a rotação de tokens."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from functools import partial

from .client import Suap


class _Modulo:
    def __init__(self, cliente, modulo):
        self._cliente, self._modulo = cliente, modulo

    def __getattr__(self, nome):
        metodo = getattr(self._modulo, nome)
        if nome.startswith("_") or not callable(metodo):
            raise AttributeError(nome)
        return partial(self._cliente._executar, metodo)


class SuapAsync:
    """Use async with. Clientes independentes podem executar consultas em paralelo."""

    def __init__(self, *args, **kwargs):
        self._cliente = Suap(*args, **kwargs)
        self._fila = ThreadPoolExecutor(max_workers=1, thread_name_prefix="suapy")
        self._fecho = None
        for nome in ("usuario", "ensino", "infraestrutura", "pesquisa_extensao"):
            setattr(self, nome, _Modulo(self, getattr(self._cliente, nome)))

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.fechar()

    async def fechar(self):
        if self._fecho is None:
            self._fecho = self._fila.submit(self._cliente.fechar)
            self._fila.shutdown(wait=False)
        await asyncio.shield(asyncio.wrap_future(self._fecho))

    async def _executar(self, metodo, *args, **kwargs):
        if self._fecho is not None:
            raise RuntimeError("Cliente encerrado.")
        return await asyncio.get_running_loop().run_in_executor(
            self._fila, partial(metodo, *args, **kwargs))

    async def login(self, usuario, senha):
        return await self._executar(self._cliente.login, usuario, senha)

    async def login_oauth(self, **kwargs):
        return await self._executar(self._cliente.login_oauth, **kwargs)

    def url_autorizacao(self, **kwargs):
        return self._cliente.url_autorizacao(**kwargs)

    async def renovar_token(self):
        return await self._executar(self._cliente.renovar_token)

    async def logout(self):
        await self._executar(self._cliente.logout)

    async def obter_perfil(self):
        return await self._executar(self._cliente.obter_perfil)

    async def get(self, caminho, params=None):
        return await self._executar(self._cliente.get, caminho, params)

    async def post(self, caminho, dados=None, json=None):
        return await self._executar(self._cliente.post, caminho, dados, json)

    async def iterar_resultados(self, resposta, url_origem=None):
        itens = self._cliente.iterar_resultados(resposta, url_origem)
        fim = object()
        while (item := await self._executar(next, itens, fim)) is not fim:
            yield item
