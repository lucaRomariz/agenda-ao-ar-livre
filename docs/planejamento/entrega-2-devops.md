# A2 — Integração DevOps — 04/11/2026

Ciência da Computação · 2026_2 · Professor Danilo Silva.

Este roteiro usa o Agenda ao Ar Livre como produto da disciplina Integração DevOps. Os documentos anteriores de Desenvolvimento Web, do professor Felippe Pires Ferreira, foram preservados; são entregas de outra disciplina.

## Escopo implementado

Aplicação mínima Django com listagem pública de atividades persistidas, API de leitura e painel administrativo autenticado para cadastrar, editar, publicar e excluir atividades. PostgreSQL no Compose; Gunicorn e WhiteNoise no contêiner; SQLite apenas para testes rápidos locais. Não inclui todas as funcionalidades planejadas para Desenvolvimento Web (inscrições, previsão e relatórios).

| Exigência A2 | Implementação | Evidência a apresentar |
| --- | --- | --- |
| Dockerfile otimizado | Dockerfile multi-stage; wheels; dependências fixadas; usuário sem root; contexto com allowlist | Build bem-sucedido e imagem em execução |
| Orquestração / IaC | docker-compose.yml: web, migration e PostgreSQL; volume persistente; dependências e healthchecks | `docker compose ps -a` e cadastro preservado ao recriar web |
| CD automatizado | cd.yml: CI obrigatório, publicação GHCR por tag, deploy no runner e testes HTTP | URL da execução, pacote GHCR e digest |
| Segredos | Secrets do Environment homologacao e GITHUB_TOKEN; .env ignorado localmente | Nomes dos Secrets na interface, sem revelar valores |
| Versões e rollback | Tags SemVer e SHA; deploy.sh com restauração; rollback-demo.sh com falha intencional e verificação do banco | Artifact cd-rollback-evidence e logs da execução |

O ambiente de homologação é **simulado, efêmero e local ao runner**: sobe automaticamente durante o CD e é removido no fim. Não fornece URL pública permanente. O volume preserva dados entre os deploys do exercício, mas é apagado na limpeza final do runner. O Compose é a definição declarativa da infraestrutura local; não há provisionamento de nuvem nem Terraform.

## 1. Preparar o repositório do grupo

O origin encontrado nesta pasta aponta para `https://github.com/Felippe-Pires/template_projects.git`. Criar um repositório próprio do grupo no GitHub antes de publicar; não enviar ao template do professor. Conferir `git remote -v` e usar `git remote set-url origin URL_DO_REPOSITORIO_DO_GRUPO` somente com a URL real.

Revisar as alterações já existentes e as novas antes de fazer commit. Existem documentos locais preparados anteriormente que também precisam de revisão do grupo. Não incluir .env, bancos, .venv ou .deploy.

Estratégia: Trunk-Based, main estável, branches curtas, PR e commits como `feat: adiciona persistência de atividades`, `ci: valida imagem com PostgreSQL` e `docs: registra evidências A2`. No GitHub, configurar proteção de main, exigir PR, uma revisão e o check `test` da CI; bloquear force push. As regras remotas não são configuradas pelos arquivos locais.

Divisão proposta para confirmação: Luca — desenvolvimento/backend e banco; Miguel — qualidade e evidências; operações/infraestrutura — responsabilidade compartilhada na dupla. O enunciado prefere três integrantes, mas não exige três. Registrar a divisão real e confirmar a dupla com o professor. Não atribuir commits fictícios nem declarar trabalho que não foi executado.

## 2. Executar localmente com Docker

Pré-requisitos: Docker Engine/Desktop ativo, plugin Docker Compose v2 com suporte a `--wait`, Git e Bash (Windows: Git Bash ou WSL). Porta 8000 livre.

Na raiz, copiar `.env.example` para `.env`. Gerar dois valores diferentes com `openssl rand -hex 32` e preencher `DJANGO_SECRET_KEY` e `POSTGRES_PASSWORD` **somente no .env**. Não usar valores de exemplo como credenciais. O Compose lê o .env automaticamente; Django direto não o carrega.

```bash
cp .env.example .env
# Editar .env e preencher os dois segredos antes de continuar.
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 120
docker compose exec web python manage.py createsuperuser
bash scripts/smoke.sh
```

Abrir `http://localhost:8000/admin/`, entrar com a conta criada e cadastrar uma atividade com “publicada” marcada. Abrir `http://localhost:8000/` e `/api/v1/atividades/` para mostrar o mesmo registro. `/health/` informa saúde do banco, schema e versão da imagem.

```bash
docker compose exec -T web python manage.py test agenda --verbosity 2
docker compose ps -a
docker compose up -d --force-recreate --no-deps web
bash scripts/smoke.sh
docker compose down
```

`down` preserva o volume. `down -v` apaga o banco: usar apenas para descartar um ambiente de teste. Mudança de senha no .env não altera a senha de um banco já inicializado; para preservar dados, alterar a senha pelo PostgreSQL e coordenar a configuração.

Web fica exposto somente em 127.0.0.1; PostgreSQL não publica porta no host. Esta configuração serve à homologação local com HTTP. Para hospedar publicamente, é necessário TLS, hosts/origens corretos, cookies seguros, backup e implantação persistente. Não habilitar DJANGO_HTTPS aqui: o healthcheck usa HTTP local. Não expor o admin desta demonstração na internet.

## 3. Executar os testes sem Docker (opcional)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# Exportar uma chave gerada localmente, sem salvá-la em arquivo versionado:
export DJANGO_SECRET_KEY="$(openssl rand -hex 32)"
python src/backend/manage.py collectstatic --noinput
python src/backend/manage.py migrate
python src/backend/manage.py test agenda --verbosity 2
python src/backend/manage.py createsuperuser
python src/backend/manage.py runserver
```

Esse caminho usa SQLite e servidor de desenvolvimento; não substitui a evidência Docker/PostgreSQL da A2.

## 4. Configurar GitHub e publicar

1. Enviar o código revisado para o repositório do grupo; habilitar Actions.
2. Em Settings → Environments, criar `homologacao`. Para entrega automática, não adicionar aprovação manual obrigatória nesse ambiente.
3. Em Environment secrets, cadastrar `DJANGO_SECRET_KEY` e `POSTGRES_PASSWORD` com valores aleatórios diferentes. Nunca colar os valores em issues, commits, prints ou relatório.
4. O workflow usa GITHUB_TOKEN temporário para publicar/baixar no GHCR; não exige PAT nem senha Docker Hub. Garantir que a organização permita `packages: write` para Actions. Se o nome do pacote já existir em outro repositório, verificar o acesso do workflow ao pacote.
5. Fazer push de main e verificar CI verde. Executar uma PR real para registrar a proteção e revisão.
6. Criar uma tag SemVer inédita, por exemplo:

```bash
git tag -a v1.0.0 -m 'Entrega A2 - Integração DevOps'
git push origin v1.0.0
```

O CD roda CI novamente, publica `ghcr.io/PROPRIETARIO/REPOSITORIO:1.0.0` e `:sha-COMMIT`, executa homologação e exercício de rollback. O nome do pacote é convertido para minúsculas. A versão fica embutida na imagem e aparece no healthcheck. Não reutilizar tags de versão; incrementar patch para correções, minor para funcionalidades e major para incompatibilidades. Registrar também o digest exibido no resumo da publicação para identificar o artefato exato.

Se o CD falhar por Secrets ausentes, configurá-los e reexecutar o job de deploy; não criar uma nova versão só para corrigir Secrets. Falhas reais de código exigem novo commit e tag inédita.

## 5. O que o exercício de rollback prova

O runner começa vazio; por isso constrói uma baseline `0.0.0-demo` **a partir do mesmo código da entrega**. Ela é uma fixture do exercício, não uma release histórica do produto.

1. Implanta a baseline e grava uma atividade de evidência no PostgreSQL.
2. Implanta a candidata publicada no GHCR e executa smoke tests.
3. Tenta implantar uma imagem que falha intencionalmente na inicialização.
4. `deploy.sh` detecta a falha e restaura automaticamente a candidata saudável anterior. O comando da tentativa retorna erro mesmo após a recuperação, preservando a informação de falha.
5. Confere o ID real da imagem do contêiner e a atividade persistida.
6. Faz rollback manual para a baseline, confere o registro e a saúde; por fim volta à candidata.

As evidências são geradas durante a execução; não há print ou log de execução inventado no repositório. Após haver duas releases reais disponíveis, repetir com essas versões para mostrar também uma regressão entre versões históricas:

```bash
# Com os segredos exportados no shell e login GHCR se o pacote for privado:
bash scripts/rollback-demo.sh ghcr.io/GRUPO/REPO:1.0.0 ghcr.io/GRUPO/REPO:1.0.1
```

`deploy.sh` mantém a referência saudável anterior em `.deploy/current-image`. Para uso continuado, usar sempre esse script, preservar esse arquivo e não executar deploys concorrentes. Primeira implantação sem versão anterior não pode ser recuperada automaticamente. O script aplica migrations antes de servir tráfego; rollback de imagem não reverte migrations nem restaura backup. Este exercício usa o mesmo schema em ambas as imagens. Mudanças futuras precisam manter compatibilidade com a versão anterior (expand/contract) e ter plano próprio de recuperação do banco. Não usar este script simples como estratégia de produção.

## 6. Evidências e apresentação (5–8 minutos)

- Mostrar o Dockerfile, usuário sem root, dependências fixadas e .dockerignore.
- Mostrar Compose, serviços saudáveis e migration concluída; cadastrar atividade no admin e abrir a listagem.
- Mostrar CI verde com testes PostgreSQL e HTTP.
- Mostrar tag SemVer, pacote GHCR e digest no resumo da execução CD.
- Mostrar os nomes dos Secrets, sem valores.
- Baixar `cd-rollback-evidence` na aba Actions: abrir rollback.log, containers.txt, compose.log e health.json. Explicar a falha intencional e localizar as mensagens de recuperação e persistência.
- Explicar que a hospedagem é simulada e temporária; demonstrar localmente se for necessária interação durante a aula.

Preencher após executar:

| Item | Registro real do grupo |
| --- | --- |
| Repositório | PENDENTE |
| Integrantes, matrículas e funções confirmadas | PENDENTE |
| PR / execução CI aprovada | PENDENTE |
| Tag e commit da entrega | PENDENTE |
| Pacote GHCR e digest | PENDENTE |
| Execução CD aprovada | PENDENTE |
| Artifact/log de rollback | PENDENTE |
| Revisão humana e ensaio da apresentação | PENDENTE |

## Validação desta preparação

Sete testes Django passaram localmente com SQLite; `manage.py check` passou e não há migrations pendentes de geração. Migrations e collectstatic foram executados; Gunicorn respondeu aos smoke tests HTTP de saúde, interface e API; CSS do admin retornou HTTP 200. A tela inicial foi conferida no navegador. Docker não estava instalado no ambiente de preparação; build, execução PostgreSQL em contêiner, GHCR e rollback precisam ser executados pelo grupo/Actions. A existência dos workflows não comprova execução bem-sucedida. Não apresentar os itens pendentes como concluídos.

A implementação inicial do backend, dos contêineres, dos workflows, dos testes e do roteiro teve auxílio de IA. O grupo deve revisar o código, executar a entrega e compreender cada etapa.

Referências técnicas: [publicação de imagens no GitHub Actions](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images), [serviços Compose e condições de saúde](https://docs.docker.com/reference/compose-file/services/), [checklist de implantação Django](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).
