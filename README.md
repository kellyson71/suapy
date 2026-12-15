<p align="center">
  <img src="https://raw.githubusercontent.com/kellyson71/suapy/main/assets/suapy-banner.png" alt="Suapy — biblioteca Python para a API do SUAP" width="100%">
</p>

# Suapy

Consulte boletim, faltas, horários e avaliações do SUAP com Python ou pelo terminal.
Os métodos são em português e usam a API do IFRN por padrão. Outras instituições
podem ter endpoints ou permissões diferentes; a compatibilidade não é garantida.

[PyPI](https://pypi.org/project/suapy/) ·
[Código-fonte](https://github.com/kellyson71/suapy) ·
[Relatar problema](https://github.com/kellyson71/suapy/issues)

[Documentação completa](https://kellyson71.github.io/suapy/) ·
[Fonte da documentação](https://github.com/kellyson71/suapy/tree/main/docs)

[Painel e Excel](#painel-e-excel) · [Async](#consultas-assíncronas) · [Instituições](#instituições) · [Django, Flask e FastAPI](#django-flask-e-fastapi)

## Novidades da versão 1.9.0

Para menores de idade, `perfil.meses_ate_18` informa quantos meses completos faltam até os 18 anos. O perfil não guarda a data de nascimento. Funciona com OAuth e JWT sem uma consulta adicional.

[Notas da versão](https://github.com/kellyson71/suapy/releases/tag/v1.9.0) · [Exemplos em Python](https://github.com/kellyson71/suapy/tree/v1.9.0/docs/examples)

## Instalação

Requer Python 3.10 ou superior.

```bash
python -m pip install --upgrade suapy
suapy --version
```

Para usar a conversão de dados com Pandas:

```bash
python -m pip install "suapy[pandas]"
```

## Pelo terminal

```bash
suapy
```

<img src="https://raw.githubusercontent.com/kellyson71/suapy/v1.9.0/assets/cli.png" alt="Boletim no terminal com cinco disciplinas, horas, faltas e médias" width="740">

*Exemplo com dados fictícios. As colunas dependem da resposta da instituição.*

Consultas diretas e exportações

```bash
suapy periodos
suapy boletim --ano 2026 --periodo 2
suapy boletim --ano 2026 --periodo 2 --formato csv --saida boletim.csv
suapy avaliacoes --formato json
suapy mensagens --status todas --formato json
suapy --sem-sessao
```

`--sem-sessao` não lê nem modifica o token salvo. `--saida` cria um arquivo novo,
sem sobrescrever exportações. CSV e JSON não precisam de Pandas. Avisos e prompts
usam stderr; os dados exportados usam stdout ou o arquivo escolhido.
`--url-base` permite outra instituição, sem reutilizar a sessão salva do IFRN.

Informe sua matrícula e senha. O menu permite consultar boletim e faltas,
horário do dia, progresso do curso e eventos. A senha não aparece enquanto você digita.

O terminal guarda um refresh token em `~/.suapy/session.json` para restaurar o
acesso. Esse arquivo contém uma credencial em texto simples, embora não contenha
sua senha. Em sistemas POSIX, a pasta tem permissão `700` e o arquivo `600`;
em outros sistemas, o acesso depende das permissões da conta e do diretório.

A opção **Sair** mantém a sessão. Para removê-la deste computador, use a opção
**Encerrar sessão e sair** ou execute:

```bash
suapy --logout
```

Isso remove o token local; não o revoga no servidor.

## Em Python

Comece com um login e um print. A senha é digitada sem aparecer no terminal:

```python
from getpass import getpass
from suapy import autenticar

matricula = input("Digite sua matrícula: ")
senha = getpass("Digite sua senha: ")

perfil = autenticar(matricula, senha)

print("Login realizado com sucesso!")
print(f"Olá, {perfil.nome}!")
print(f"E-mail: {perfil.email}")
```

`autenticar` devolve o perfil e fecha a conexão. Para continuar consultando a API,
use um cliente `Suap`, como no exemplo abaixo.

O exemplo consulta os períodos disponíveis e busca o boletim do mais recente.
A senha é solicitada no terminal, sem ficar escrita no código.

```python
from getpass import getpass
from suapy import Suap, SuapError

try:
    with Suap() as suap:
        suap.login(input("Matrícula: "), getpass("Senha: "))

        periodos = list(suap.iterar_resultados(
            suap.ensino.obter_periodos_letivos()
        ))
        if periodos:
            atual = max(periodos, key=lambda p: (
                int(p["ano_letivo"]), int(p["periodo_letivo"])
            ))
            resposta = suap.ensino.obter_boletim(
                atual["ano_letivo"], atual["periodo_letivo"]
            )
            for disciplina in suap.iterar_resultados(resposta):
                print(
                    disciplina.get("disciplina", "Sem nome"),
                    "— faltas:", disciplina.get("numero_faltas", "—"),
                    "— média:", disciplina.get("media_final_disciplina", "—"),
                )
        else:
            print("Nenhum período letivo disponível.")
except SuapError as erro:
    print(f"Não foi possível consultar o SUAP: {erro}")
```

O bloco `with` fecha as conexões ao terminar. Sem ele, chame `suap.fechar()`.
A biblioteca mantém tokens somente em memória; a gravação em disco é uma função do CLI.

## Identificar a conta

Para validar uma conta no login de outro sistema, `autenticar` faz o login,
devolve um `Perfil` com campos estáveis e fecha a conexão sem guardar tokens.
A senha só é enviada ao SUAP.

```python
from suapy import SuapAuthError, autenticar

try:
    perfil = autenticar(matricula, senha)
except SuapAuthError:
    print("Matrícula ou senha inválidas.")
else:
    if perfil.aluno_ativo:
        print(perfil.nome, perfil.email, perfil.vinculo_aluno_ativo.curso)
```

Com um cliente já autenticado, use `suap.obter_perfil()`. O `Perfil` reúne
`matricula`, `nome`, `email`, `campus`, `tipo_usuario`, `foto` e `vinculos`;
`aluno_ativo` indica se há vínculo de aluno ativo. Os dados vêm de
`/api/rh/eu/` e `/api/rh/meus-vinculos/`.

`perfil.maior_de_idade` vale `True` a partir do aniversário de 18 anos, `False` antes dele e `None` quando a data está ausente, inválida ou no futuro. A verificação usa o dia da consulta em UTC−3. Para exigir maioridade confirmada, use `perfil.maior_de_idade is True`. O campo `meses_ate_18` vale zero se faltar menos de um mês e `None` para adultos ou idade desconhecida. Os métodos que retornam os dados brutos do SUAP continuam inalterados.

## OAuth 2.0 para aplicações web

Para entrar pelo site do SUAP, cadastre um cliente confidencial com fluxo Authorization Code. Configure SUAP_CLIENT_ID, SUAP_CLIENT_SECRET e SUAP_REDIRECT_URI no servidor. A URI deve ser idêntica à cadastrada.

Com a Suapy 1.6.0, `gerar_pkce()` cria o verificador e o desafio S256 em uma chamada.
Use as duas funções no mesmo módulo. Passe a sessão do usuário armazenada no servidor para iniciar e redirecione o navegador para a URL devolvida. Cada tentativa substitui a anterior e vale dez minutos.

```python
import os
import secrets
import time
from suapy import Suap, gerar_pkce

client_id = os.environ["SUAP_CLIENT_ID"]
retorno = os.environ["SUAP_REDIRECT_URI"]


def iniciar(sessao):
    state = secrets.token_urlsafe(32)
    verifier, challenge = gerar_pkce()
    sessao["oauth"] = (state, verifier, time.time() + 600)
    with Suap() as cliente:
        return cliente.url_autorizacao(
            client_id=client_id, redirect_uri=retorno,
            state=state, code_challenge=challenge,
        )
```

No retorno, passe a mesma sessão e os parâmetros da URL para concluir. Se a pessoa cancelar, ofereça uma nova tentativa. Trate ValueError e SuapError na aplicação. Se o servidor fornecer um refresh token OAuth, o cliente guarda as credenciais de renovação em memória. Após um HTTP 401, ele tenta renovar em /o/token/ e repetir a consulta uma única vez. Aceita a rotação do refresh token. Sem esse token, é preciso autorizar de novo. Ao fechar o cliente, as credenciais são descartadas.

```python
def concluir(sessao, query):
    tentativa = sessao.pop("oauth", None)
    if not tentativa or time.time() >= tentativa[2]:
        raise ValueError("Tentativa ausente ou expirada.")
    esperado, verifier, _ = tentativa
    recebido = query.get("state", "").encode()
    if not secrets.compare_digest(esperado.encode(), recebido):
        raise ValueError("Estado inválido.")
    if "error" in query or not query.get("code"):
        raise ValueError("Autorização não concluída.")
    with Suap() as cliente:
        cliente.login_oauth(
            code=query["code"], client_id=client_id,
            client_secret=os.environ["SUAP_CLIENT_SECRET"],
            redirect_uri=retorno, code_verifier=verifier,
        )
        return cliente.obter_perfil()
```

## Consultas disponíveis

Os retornos dependem do perfil da conta e dos dados cadastrados na instituição.

| Método de `suap.ensino` | Consulta |
| --- | --- |
| `obter_dados_aluno()` | Dados institucionais do aluno |
| `obter_periodos_letivos()` | Períodos disponíveis para consulta |
| `obter_boletim(ano, periodo)` | Notas, faltas e situação por disciplina |
| `obter_proximas_avaliacoes()` | Avaliações cadastradas |
| `obter_turmas_virtuais(ano, periodo)` | Turmas, horários e locais de aula |
| `obter_turma_virtual(pk)` | Detalhes de uma turma |
| `obter_mensagens_aluno(status="nao_lidas")` | Mensagens: `nao_lidas`, `lidas` ou `todas` |
| `obter_requisitos_conclusao()` | Progresso e carga horária do curso |
| `obter_eventos()` | Eventos institucionais |
| `obter_diarios(ano=None, periodo=None)` | Diários; pode exigir perfil de professor |

Para faltas e notas de alunos, use `obter_boletim()`. A biblioteca também expõe
os módulos `usuario` (inclusive `obter_meus_vinculos()`), `infraestrutura` e `pesquisa_extensao`; consulte os
[métodos no código](https://github.com/kellyson71/suapy/tree/main/suapy/modules).

## Respostas e paginação

Os métodos devolvem o JSON da API sem alterar sua estrutura. Uma consulta pode
retornar uma lista, um objeto ou uma página com `results` e `next`.

As páginas são dicionários que também preservam a URL original em um
atributo, para resolver links relativos como `?page=2`. Para um JSON externo,
use `iterar_resultados(resposta, url_origem="https://servidor/api/lista/")`.
Prefixos de instalação em `url_base`, como `/suap`, são preservados nos endpoints.

Para uma consulta de listagem, `suap.iterar_resultados(resposta)` aceita tanto
listas quanto páginas e busca as páginas seguintes conforme você itera.
Objetos de detalhe, como os dados do aluno, devem ser usados diretamente.

```python
# Com suap já autenticado:
resposta = suap.ensino.obter_proximas_avaliacoes()
for avaliacao in suap.iterar_resultados(resposta):
    print(avaliacao.get("disciplina"), avaliacao.get("data_avaliacao"))
```

O iterador rejeita links de outra origem e ciclos de paginação. Ele não ordena
os registros; a primeira avaliação recebida não é necessariamente a próxima por data.

## Painel e Excel

Veja o [painel com dados fictícios](https://kellyson71.github.io/suapy/painel-demo.html) ou gere um relatório com os dados da sua conta. Abra o HTML no navegador. O arquivo funciona offline e mostra o percentual informado pelo SUAP e as horas por requisito. Execute o comando de novo com outro nome para atualizar os dados.

```bash
suapy painel --saida progresso.html
python -m pip install "suapy[excel]"
suapy boletim --ano 2026 --periodo 2 --formato xlsx --saida boletim.xlsx
```

No Python, use `from suapy import para_excel` e passe uma lista de dicionários ou um iterador, por exemplo `para_excel(cliente.iterar_resultados(pagina), "dados.xlsx")`. Cada campo vira uma coluna. O Excel recebe fórmulas e links como texto. Dados aninhados ficam em JSON. Os dois formatos exigem um arquivo novo. Evite compartilhar relatórios com dados pessoais.

### Painel de progresso

<img src="https://raw.githubusercontent.com/kellyson71/suapy/v1.9.0/assets/painel.png" alt="Painel com 75% do curso concluído e horas pendentes por requisito" width="520">

### Boletim em Excel

<img src="https://raw.githubusercontent.com/kellyson71/suapy/v1.9.0/assets/xlsx.png" alt="Prévia da planilha gerada com o mesmo boletim" width="740">

As prévias usam dados fictícios. Para gerar os dois arquivos sem login, instale o extra `excel` e execute os scripts na raiz do repositório.

```bash
python docs/examples/painel_demo.py
python docs/examples/boletim_demo.py
```

## Consultas assíncronas

```python
import asyncio
from getpass import getpass
from suapy import SuapAsync

async def consultar(matricula, senha):
    async with SuapAsync() as cliente:
        await cliente.login(matricula, senha)
        pagina = await cliente.ensino.obter_periodos_letivos()
        async for periodo in cliente.iterar_resultados(pagina):
            print(periodo)

asyncio.run(consultar(input("Matrícula: "), getpass("Senha: ")))
```

O adaptador executa as requisições em uma thread por cliente e preserva a ordem das consultas na mesma sessão. Use clientes distintos para contas diferentes. Cancelar uma tarefa não interrompe uma requisição HTTP já iniciada. O fechamento aguarda a fila. O método local `url_autorizacao()` é síncrono.

## Instituições

O padrão é o IFRN. Há atalhos para os portais do [IFSP](https://suap.ifsp.edu.br/accounts/login/) e do [IFPB](https://portalv1.ifpb.edu.br/ti/sistemas/servicos/suap/sobre-o-suap). Eles selecionam o endereço de acesso. Confirme com a instituição se ela oferece os endpoints e permissões necessários. As consultas autenticadas fora do IFRN ainda não foram validadas.

```bash
suapy --instituicao ifsp periodos
suapy --instituicao ifpb periodos
```

Em Python, importe `Suap` e `url_instituicao` de `suapy` e use `Suap(url_base=url_instituicao("ifsp"))`. Para outro portal, forneça sua URL HTTPS diretamente em `url_base`. O terminal não usa a sessão do IFRN com outro endereço.

## Django, Flask e FastAPI

[Guia de Django](https://kellyson71.github.io/suapy/#django) · [Fluxo próprio com OAuthWeb](https://kellyson71.github.io/suapy/#django-personalizado) · [Flask](https://kellyson71.github.io/suapy/#flask) · [FastAPI](https://kellyson71.github.io/suapy/#fastapi)

Cadastre um cliente confidencial com Authorization Code e PKCE no SUAP. Configure no servidor as variáveis `SUAP_CLIENT_ID`, `SUAP_CLIENT_SECRET` e `SUAP_REDIRECT_URI`. O retorno deve coincidir exatamente com a URI cadastrada. Use HTTPS fora do ambiente local.

O adaptador `suapy.web.OAuthWeb` usa uma sessão armazenada no servidor. Chame `fluxo.iniciar(sessao)` para gerar a URL e `fluxo.concluir(sessao, query)` para obter um `Perfil`. A tentativa expira em dez minutos e é removida no retorno. O aplicativo decide quem pode entrar.

### Django

Instale `python -m pip install "suapy[django]"`. Habilite as sessões no servidor e o middleware de autenticação do Django. Em `urls.py`, adicione `path("suap/", include("suapy.django"))` a `urlpatterns`, importando `path` e `include` de `django.urls`. Use a rota `/suap/entrar/` e cadastre o retorno `/suap/retorno/` com o domínio completo.

```python
# settings.py
import os

SUAP_OAUTH = {
    "client_id": os.environ["SUAP_CLIENT_ID"],
    "client_secret": os.environ["SUAP_CLIENT_SECRET"],
    "redirect_uri": os.environ["SUAP_REDIRECT_URI"],
    "url_base": os.getenv("SUAP_URL", "https://suap.ifrn.edu.br"),
}
SUAP_USER_RESOLVER = "contas.acesso.resolver"
LOGIN_REDIRECT_URL = "/"
```

Em projetos com vários backends, defina `SUAP_AUTH_BACKEND` com o caminho de um backend presente em `AUTHENTICATION_BACKENDS`. O exemplo abaixo pressupõe contas previamente vinculadas e que o username seja a matrícula da instituição configurada. Adapte a consulta se a sua base usar outro identificador.

```python
# contas/acesso.py
from django.contrib.auth import get_user_model

def resolver(request, perfil):
    if not perfil.aluno_ativo:
        return None
    return get_user_model().objects.filter(
        username=perfil.matricula, is_active=True,
        is_staff=False, is_superuser=False,
    ).first()
```

### Flask e FastAPI

Na pasta [docs/examples do repositório](https://github.com/kellyson71/suapy/tree/main/docs/examples), mantenha `oauth_demo.py` junto dos dois aplicativos. Configure a URI de desenvolvimento como `http://127.0.0.1:8000/retorno` se a instituição permitir retorno local. Escolha um servidor por vez.

```bash
python -m pip install "suapy[web]"
flask --app app_flask run --port 8000
# Ou, depois de encerrar o Flask
uvicorn app_fastapi:app --port 8000
```

Abra `http://127.0.0.1:8000/entrar`. O retorno exibe nome e vínculo ativo em JSON. Os exemplos guardam até 512 tentativas em memória em um processo e enviam apenas uma chave aleatória no cookie. Para produção, substitua esse armazenamento por sessões compartilhadas com expiração e consumo atômico. Evite registrar as URLs de retorno nos logs.

## Análise com Pandas

```python
import pandas as pd
from suapy import para_dataframe

# Com suap autenticado e ano/periodo escolhidos:
resposta = suap.ensino.obter_boletim(ano, periodo)
df = para_dataframe(list(suap.iterar_resultados(resposta)))

if "media_final_disciplina" in df.columns:
    notas = pd.to_numeric(df["media_final_disciplina"], errors="coerce")
    if notas.notna().any():
        print(f"Média simples das notas disponíveis: {notas.mean():.2f}")
```

Essa média não representa necessariamente o índice acadêmico da instituição.
Para converter apenas uma página envelopada, use
`para_dataframe(resposta, chave="results")`. A conversão não busca outras páginas.
O Pandas só é importado quando essa função é chamada.

## Horários

```python
from suapy import parse_horario

for aula in parse_horario("2V34 / 4V56"):
    print(aula["dia_semana"], aula["turno"], aula["horarios"])
# Segunda Tarde [3, 4]
# Quarta Tarde [5, 6]
```

Os números indicam tempos de aula, não horas do relógio. Os horários exatos
dependem do campus. Trechos que não correspondem ao formato são ignorados.

## Conexão e erros

```python
from suapy import Suap

suap = Suap(
    url_base="https://suap.ifrn.edu.br",
    timeout=(5, 30),  # conexão e espera de leitura, em segundos
)
suap.fechar()
```

A verificação TLS fica habilitada. Redirecionamentos HTTP não são seguidos.
Ao receber `401`, o cliente tenta renovar o token e repetir a chamada uma vez,
se houver refresh token. Não há repetição automática para falhas de rede.

| Exceção | Situação |
| --- | --- |
| `ValueError` | Ano/período, status de mensagem ou URL base inválidos |
| `SuapAuthError` | Autenticação inválida, token ausente ou acesso negado (`401`/`403`) |
| `SuapApiError` | Outros erros HTTP, JSON inválido ou paginação inválida |
| `SuapError` | Classe base; também cobre timeout e falha de conexão |

Capture as exceções específicas antes de `SuapError` quando precisar distinguir
as causas. `SuapApiError` disponibiliza `status_code` e `response` quando aplicáveis.

## Desenvolvimento

Para preparar o projeto com seu agente ou IA, copie o prompt de
[Comece rápido com sua IA](https://kellyson71.github.io/suapy/#agentes).
Ele orienta o agente a instalar a biblioteca, baixar a
[skill Suapy](docs/skills/suapy/SKILL.md) e criar o primeiro script.
A documentação também inclui uma
[demonstração com Pandas](https://kellyson71.github.io/suapy/#pandas), com tabela,
saída do terminal e [script completo](docs/examples/analise_boletim.py).

Faltou uma funcionalidade? [Solicite um endpoint](https://github.com/kellyson71/suapy/issues/new?template=endpoint.yml).
Recebeu uma resposta diferente do esperado? [Relate o retorno](https://github.com/kellyson71/suapy/issues/new?template=retorno.yml)
com um exemplo anonimizado.

Veja o [guia de contribuição](https://github.com/kellyson71/suapy/blob/main/CONTRIBUTING.md)
para instalar o projeto, executar os testes e preparar uma distribuição.
As mudanças estão no [changelog](https://github.com/kellyson71/suapy/blob/main/CHANGELOG.md).

Projeto independente, sem afiliação oficial ao IFRN ou ao SUAP.
Distribuído sob a [licença MIT](https://github.com/kellyson71/suapy/blob/main/LICENSE).
