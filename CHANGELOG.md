# Alterações

## 1.9.0 — 2026-12-15

- `Perfil.meses_ate_18` informa os meses completos até os 18 anos sem incluir a data de nascimento no perfil. Retorna zero quando falta menos de um mês e `None` para adultos ou idade desconhecida.

## 1.8.0 — 2026-12-15

- `Perfil.maior_de_idade` indica 18 anos completos em UTC−3. O valor é `None` se a data estiver ausente, inválida ou no futuro.
- O perfil normalizado guarda somente o resultado. A verificação usa a resposta já recebida de `/api/rh/eu/` nos fluxos OAuth e JWT.

## 1.7.0 — 2026-12-13

- Integração Django com resolução explícita de contas, fluxo OAuthWeb e exemplos para Flask e FastAPI.
- Renovação OAuth após HTTP 401 quando o provedor emite refresh token, com suporte a rotação.
- SuapAsync com consultas e paginação assíncronas.
- Painel acadêmico HTML local e exportação XLSX opcional, com exemplos reproduzíveis sem login.
- Atalhos de endereço para IFRN, IFSP e IFPB. A disponibilidade da API depende de cada instituição.
- Fechar o cliente agora descarta as credenciais da sessão.

## 1.6.0 — 2026-12-13

- `gerar_pkce()` cria o verificador e o desafio S256 para cada tentativa OAuth.
- `suapy --version` mostra a versão instalada sem iniciar uma sessão.
- Novo banner, guia de OAuth para aplicações web e exemplos de uso no terminal.

## 1.5.0

- Autorização OAuth 2.0 com PKCE para aplicações confidenciais e consulta do perfil com o token de acesso.

## 1.4.1 — 2026-10-15

- Prefixos de instalação preservados nos endpoints; paginação relativa à URL consultada.
- Validação de ano, período e status de mensagens antes das chamadas HTTP.
- Consultas diretas no CLI, exportação CSV/JSON e modo sem persistência de sessão.
- URLs alternativas no CLI sem reutilizar a sessão do IFRN.
- Teste opt-in com conta real e diagnóstico OIDC sem upload via execução manual.
- Validação de mês do contracheque, identificador da turma virtual e credenciais vazias no login.
- `parse_horario` aceita turno em minúsculas; `suapy.__version__` disponível.
- Página de documentação responsiva e workflow para GitHub Pages.
- `autenticar()` e `Suap.obter_perfil()` devolvem um `Perfil` normalizado (matrícula, nome, e-mail, vínculos e `aluno_ativo`).
- `usuario.obter_meus_vinculos()` para `/api/rh/meus-vinculos/`.

## 1.4.0 — 2026-09-09

- Python mínimo passa de 3.6 para 3.10; metadados migrados para pyproject.toml.
- Timeout de conexão/leitura, validação dos tokens e suporte a refresh token rotativo.
- Erros de autenticação preservados; HTTP 403 agora usa SuapAuthError.
- Fechamento explícito da sessão e suporte ao bloco with.
- Iteração explícita sobre páginas, sem alterar os retornos dos métodos existentes.
- Importação de Pandas sob demanda.
- Sessão do CLI gravada atomicamente, com permissões restritas em POSIX, e logout local.
- CLI unificado; períodos ordenados, turnos em ordem cronológica e remoção do alerta fixo de faltas.
- README revisado, logo do projeto, testes e workflows de CI/publicação.
- Redirecionamentos HTTP deixam de ser seguidos; configure diretamente a URL final do SUAP.
