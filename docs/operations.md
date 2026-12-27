# Operações

## Rotina

1. Atualizar arquivos em `data/raw/olist/` ou gerar sintéticos.
2. `python -m ingestion.pipeline.cli --source <olist|synthetic> --upload`.
3. Executar a máquina de estados com `{"source": "<fonte>"}` e conferir o sucesso.
4. Só então rodar `dbt build`. Essa ordem é manual: nada impede o dbt de rodar antes.
5. `dbt docs generate` para documentação e linhagem.

## Falhas comuns

| Sintoma | Ação |
|---|---|
| `cabeçalho diferente do contrato` | Conferir o arquivo; ajustar contrato e `make generate-schemas` |
| Lambda: `tamanho divergente` | Reenviar a carga (gera novo `run_id`) |
| Upload interrompido | O manifesto não sobe, mas os Parquet já enviados são visíveis à Bronze. Refaça a carga completa **antes** de rodar o dbt |
| Athena: limite de bytes | Investigar a consulta antes de aumentar o limite |
| Incremental desatualizado após mudar o gerador | `dbt build --full-refresh --select fct_inventory_movements fct_inventory_daily` |

## Reprocessamento e rollback

O histórico fica em `bronze/`. Como a Silver usa o maior `run_id`, para voltar a uma carga
anterior reenvie os arquivos originais dela como nova execução.

## Observabilidade

Logs das Lambdas (7 dias) e histórico das execuções do Step Functions. Alarmes e notificações
são planejados. A execução diária, se habilitada, revalida o último manifesto mesmo sem carga nova.

### Partições Bronze

Depois de uma nova ingestão, registre os diretórios `run_id=...` no Glue com `python scripts/register_bronze_partitions.py --database supply_chain_dev_bronze --bucket SEU_BUCKET --region us-east-2`. Consulte `docs/aws_deployment.md` para permissões mínimas e detalhes. Sem o registro, o Athena não descobre automaticamente novos diretórios em tabelas Glue com partições explícitas.
