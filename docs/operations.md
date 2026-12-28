# Operações

## Rotina

1. Atualizar arquivos em `data/raw/olist/` ou gerar sintéticos.
2. `python -m ingestion.pipeline.cli --source <olist|synthetic> --upload`.
3. Quando implantada na AWS, executar a máquina de estados com `{"source": "<fonte>"}` e
   conferir o estado da execução antes de continuar.
4. Só então rodar `dbt build`. Essa ordem é manual: nada impede o dbt de rodar antes.
5. `dbt docs generate` para documentação e linhagem.

## Falhas comuns

| Sintoma | Ação |
|---|---|
| `cabeçalho diferente do contrato` | Conferir o arquivo; ajustar contrato e `make generate-schemas` |
| Lambda: `tamanho divergente` | Reenviar a carga (gera novo `run_id`) |
| Upload interrompido | O manifesto não sobe, mas os Parquet já enviados são visíveis à Bronze. Refaça a carga completa **antes** de rodar o dbt |
| Athena: limite de bytes | Investigar a consulta antes de aumentar o limite |
| Fatos de estoque desatualizados após mudança do gerador | Reexecutar `dbt run --select fct_inventory_movements fct_inventory_daily`; esses modelos são `table` e reconstruem o snapshot completo |

## Reprocessamento e rollback

O histórico fica em `bronze/`. Como a Silver usa o maior `run_id`, para voltar a uma carga
anterior reenvie os arquivos originais dela como nova execução.

Os fatos `fct_inventory_daily` e `fct_inventory_movements` são reconstruídos integralmente
como modelos `table`. O particionamento mensal é preservado em cada reconstrução.

## Observabilidade

Logs das Lambdas (7 dias) e histórico das execuções do Step Functions. Alarmes e notificações
são planejados. A execução diária, se habilitada, revalida o último manifesto mesmo sem carga nova.

### Partições Bronze

Depois de uma nova ingestão, registre os diretórios `run_id=...` no Glue com `python scripts/register_bronze_partitions.py --database supply_chain_dev_bronze --bucket SEU_BUCKET --region us-east-2`. Consulte `docs/aws_deployment.md` para permissões mínimas e detalhes. Sem o registro, o Athena não descobre automaticamente novos diretórios em tabelas Glue com partições explícitas.
