# Relatório de revisão corretiva

Data da revisão: 2026-12-26

## Correções aplicadas

1. Removido `archive.zip` (44.717.580 bytes), que continha o pacote de dados Olist. Nenhum CSV original do Olist acompanha esta entrega.
2. `AthenaWorkGroup.WorkGroupConfiguration.EnforceWorkGroupConfiguration` alterado para `true`, para impor o output location, criptografia e limite de bytes examinados configurados no Workgroup.
3. As 17 tabelas Glue Bronze agora declaram a partição Hive `run_id` (`PartitionKeys`).
4. Adicionado `scripts/register_bronze_partitions.py`, que descobre diretórios `run_id=...` no S3 e registra as partições via Glue `BatchCreatePartition`, sem ler os objetos Parquet.
5. IAM da role dbt: permissões Glue de leitura deixaram de usar databases/tabelas de toda a conta e foram limitadas aos databases do projeto; `s3:ListBucket` agora exige prefixos Bronze, warehouse e resultados Athena.
6. Documentação operacional atualizada para explicar a descoberta de partições e o passo manual após ingestões.

## Verificações executadas

| Verificação | Resultado | Observação |
|---|---|---|
| Remoção de `archive.zip` | PASSOU | Ausente no pacote revisado |
| Busca por CSVs originais Olist | PASSOU | Nenhum arquivo `*_dataset.csv` ou CSV de origem incluído |
| Sintaxe Python (compileall / AST) | PASSOU | Código e testes compilam sintaticamente |
| Parse de YAML | PASSOU | Inclui template CloudFormation com tags intrínsecas reconhecidas pelo parser de revisão |
| JSON da Step Functions | PASSOU | JSON válido |
| Athena Workgroup enforce | PASSOU | Valor `true` verificado no template |
| Glue Bronze partition keys | PASSOU | 17 de 17 tabelas declaram `run_id` |
| Pytest | BLOQUEADO | Coleta falhou por ausência de `duckdb` e `pyarrow` no ambiente |
| Testes dentro do Docker | NÃO EXECUTADO | Docker não está instalado/disponível neste ambiente |
| `sam validate` / `sam build` | NÃO EXECUTADO | AWS SAM CLI não está instalado/disponível |
| `cfn-lint` | NÃO EXECUTADO | cfn-lint não está instalado/disponível |
| `dbt deps` / `dbt parse` | NÃO EXECUTADO | dbt não está instalado/disponível; não houve validação online do adaptador |
| Deploy AWS | NÃO EXECUTADO | Nenhum recurso foi criado ou alterado na conta AWS |

## Limitações e pendências conhecidas

- O registro das partições é uma etapa manual após a ingestão. A Step Function atual valida manifestos e grava histórico, mas ainda não chama Glue `BatchCreatePartition`.
- A compatibilidade efetiva das versões dbt Core/dbt-athena e a execução dos modelos Iceberg precisam ser confirmadas em Docker e contra um Athena Engine 3 real. O pacote mantém versões fixadas, mas a revisão estática não prova compatibilidade de runtime.
- O template cria a role dbt OIDC de forma condicional, mas pressupõe que o provedor OIDC GitHub já exista. A role usada pelo workflow de implantação de infraestrutura é externa e deve ser criada/revisada separadamente; não confundir com a role dbt.
- O Pytest precisa ser repetido no Docker definido pelo projeto, com as dependências do `docker/requirements.txt` instaladas.
- A revisão do IAM é estática. A política final deve ser validada com IAM Access Analyzer e testes de autorização antes de produção. O script de partições requer permissões Glue e S3 adicionais na identidade que o executa, descritas na documentação.

## Segurança e custos

Nenhum deploy foi executado. Nenhuma credencial foi incluída. O bucket permanece privado por padrão, com bloqueio de acesso público e negação de transporte sem TLS. Antes de implantar, revisar retenção/versionamento S3, custos de consultas Athena e retenção de logs.
