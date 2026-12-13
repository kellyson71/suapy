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

No retorno, passe a mesma sessão e os parâmetros da URL para concluir. Se a pessoa cancelar, ofereça uma nova tentativa. Trate ValueError e SuapError na aplicação. O token OAuth fica em memória e não é renovado automaticamente.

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
