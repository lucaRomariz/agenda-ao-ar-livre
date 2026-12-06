# Consulta pública de atividades

Base local `http://localhost:8000/api/v1/`. As três rotas aceitam GET sem autenticação. As alterações são realizadas na interface web com sessão e CSRF.

| Caminho relativo | Resultado |
| --- | --- |
| `atividades/?cidade=São%20Paulo&q=passeio&page=1&page_size=20` | Busca título ou descrição e combina com a cidade. Retorna `count` e `results`, em ordem de início e identificador. O tamanho padrão é 20 e o máximo é 100. |
| `atividades/1/` | Dados públicos de um encontro, incluindo capacidade nominal. |
| `atividades/1/previsao/` | Data local, fonte, estado e mensagem. Quando disponível, inclui temperaturas em °C e probabilidade de chuva em %. |

Exemplo de detalhe fictício

```json
{"id":1,"title":"Passeio demonstrativo","description":"Caminhada leve","city":"São Paulo","place":"Parque Ibirapuera","starts_at":"2026-11-27T12:00:00Z","capacity":12,"cancelled_at":null,"cancellation_reason":""}
```

As consultas válidas retornam 200. A paginação inválida retorna 400. Uma página além da última, um rascunho ou um identificador ausente retorna 404. O corpo desses erros contém a chave `erro`. Métodos de escrita retornam 405. Previsão indisponível recebe 200 com estado `indisponivel` ou `fora_do_horizonte`. O cache por coordenadas e data dura 30 minutos para sucesso e um minuto para falha.

A implementação usa JsonResponse do Django para preservar os campos consumidos pelo catálogo da base DevOps. O OpenAPI da primeira entrega permanece como proposta. Categorias, filtros de datas e limitação por IP seguem fora desta versão.

Encontros cancelados continuam públicos. No catálogo e no detalhe, `cancelled_at` informa a data e hora do cancelamento em ISO 8601 e `cancellation_reason` contém o motivo público. A capacidade é nominal e as inscrições ficam encerradas.
