# Relatório de revisão

Data da revisão inicial: 2026-12-26

Atualização documental: 2026-12-28

## Correções aplicadas

1. Foi removido o artefato `archive.zip` com 44.717.580 bytes. Nenhum dado Olist ou arquivo Olist original deve ser rastreado no Git.
2. `AthenaWorkGroup.WorkGroupConfiguration.EnforceWorkGroupConfiguration` usa `true`, para impor o output location, criptografia e limite de bytes configurados no workgroup.
3. As 17 tabelas Glue Bronze declaradas usam a partição Hive `run_id`.
4. O script `scripts/register_bronze_partitions.py` descobre diretórios `run_id=...` no S3 e registra partições via Glue `BatchCreatePartition`.
5. A política da role dbt limita leitura de Glue e S3 aos recursos do projeto.
6. A documentação operacional diferencia ingestão, registro de partições e execução dbt.

## Verificações da revisão inicial

| Verificação | Resultado | Observação |
|---|---|---|
| Remoção de `archive.zip` | PASSOU | Ausente no pacote revisado |
| Busca por CSVs originais Olist | PASSOU | Nenhum arquivo Olist rastreado no Git; arquivos locais devem permanecer ignorados |
| Sintaxe Python | PASSOU | Código e testes compilam sintaticamente |
| Parse de YAML | PASSOU | Template reconhecido pelo parser da revisão |
| JSON da Step Functions | PASSOU | JSON válido |
| Athena Workgroup enforce | PASSOU | Valor `true` no template |
| Partições Glue Bronze | PASSOU | 17 de 17 tabelas declaram `run_id` |
| Pytest | BLOQUEADO | Dependências não estavam disponíveis no ambiente da revisão |
| Testes dentro do Docker | NÃO EXECUTADO | Docker não estava disponível |
| `sam validate` / `sam build` | NÃO EXECUTADO | AWS SAM CLI não estava disponível |
| `cfn-lint` | NÃO EXECUTADO | cfn-lint não estava disponível |
| `dbt deps` / `dbt parse` | NÃO EXECUTADO | dbt não estava disponível |
| Deploy AWS | NÃO EXECUTADO | Nenhum recurso foi criado ou alterado |

## Evidências de dbt encontradas depois da revisão inicial

Os artefatos locais existentes registram execuções realizadas no adaptador Athena:

- `manifest.json` declara 30 modelos, 98 data tests, 17 sources e 2 snapshots.
- `run_results.json` registra 11 testes selecionados dos fatos de estoque como aprovados.
- Os dois fatos usam `materialized='table'` e particionamento mensal Iceberg.

O conteúdo do manifesto não substitui o resultado de uma execução. Snapshots e integrações
AWS não devem ser descritos como implantados ou aprovados sem capturas ou logs atuais.

## Limitações conhecidas

- O registro das partições Bronze continua manual.
- A compatibilidade final dos modelos Iceberg precisa ser confirmada em Docker e Athena.
- O template cria a role dbt OIDC de forma condicional e pressupõe o provedor OIDC já criado.
- A role usada pelo workflow de infraestrutura não é criada pelo template.
- A revisão do IAM é estática e deve ser validada pela conta AWS antes de produção.
- Os testes de integração AWS continuam pendentes.

## Segurança e custos

Nenhum deploy foi executado nesta revisão documental. Nenhuma credencial foi adicionada.
O bucket declarado permanece privado por padrão, com bloqueio de acesso público e
transporte sem TLS negado. Antes de implantar, revisar retenção, versionamento,
custos Athena e retenção de logs.
