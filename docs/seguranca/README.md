# Evidências locais da Entrega 2

Em 26/11/2026, avaliamos o código de trabalho do Agenda ao Ar Livre derivado da base Django local e da documentação do grupo no commit `85b7c81`. A execução usou dados fictícios e um banco SQLite de teste.

| Verificação | Escopo e resultado | Evidência |
| --- | --- | --- |
| Bandit 1.9.4 | Análise estática do backend. Nenhum achado de severidade baixa, média ou alta na primeira execução. | [Inicial](bandit-inicial.json) e [reverificação](bandit-final.json) |
| pip-audit 2.10.1 | Consulta dos pacotes de produção com versões fixadas. Os resultados identificam pacote, versão e vulnerabilidades conhecidas. | [Relatório](dependencias.json) |
| Inspeção HTTP passiva | LiveServerTestCase inicia o Django em loopback. Requisições comuns verificam o catálogo, a API, a proteção do relatório e os cabeçalhos contra interpretação incorreta de MIME e inclusão em frames. | [Saída dos testes](testes.txt) |

A inspeção HTTP abrange apenas esses controles. A avaliação de TLS, proxy, cookies seguros e cabeçalhos do serviço publicado depende do endereço definitivo. O cache da previsão é por processo. O fluxo de vagas usa bloqueio por atividade em PostgreSQL. Os testes locais em SQLite não demonstram concorrência em produção.

Comandos a partir da raiz, com o ambiente virtual ativo e DJANGO_SECRET_KEY definido

```sh
bandit -r src/backend -x src/backend/agenda/tests.py -f json
pip-audit --no-deps --disable-pip -r requirements.txt -f json
(cd src/backend && python manage.py test -v2)
```
