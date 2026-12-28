# Plano de implantação

Este documento descreve o que o template SAM declara e os passos planejados. Ele não
comprova que os recursos foram implantados ou executados em uma conta AWS.

## Recursos definidos em `infra/template.yaml`

Bucket S3 e bucket policy, database Glue Bronze com 17 tabelas, workgroup Athena, três
Lambdas e seus log groups, máquina de estados, regra EventBridge (desabilitada), roles IAM e,
opcionalmente, a role do dbt para o GitHub.

## Região

Configurável; os exemplos deste repositório usam `us-east-2`. `sa-east-1` pode ter preços diferentes: compare nas
páginas oficiais. Use a mesma região para todos os recursos.

## Permissões

- **Quem faz o deploy:** precisa criar os recursos acima e roles IAM. Use IAM Identity Center
  (SSO) com credenciais temporárias, nunca o usuário root nem Access Keys no repositório.
  A policy mínima dessa identidade é uma **pendência**.
- **Lambdas:** listar manifestos, ler `bronze/*`, escrever `bronze/_history/*`.
- **Role do dbt:** Athena no workgroup, Glue nos databases do projeto, S3 nos prefixos usados.

## Fases

**Fase 0, antes de tudo:** confirme no console o saldo, a data de expiração e o tipo de plano;
crie um orçamento com alertas no AWS Budgets; instale AWS CLI e SAM CLI.

**Fase 1, validar sem criar nada:**

```bash
sam validate --lint --template-file infra/template.yaml
sam build --template-file infra/template.yaml
```

**Fase 2, implantar `dev`** (cria recursos e pode consumir créditos):

```bash
aws sso login --profile SEU_PERFIL
sam deploy --guided --profile SEU_PERFIL --capabilities CAPABILITY_IAM
```

Revise o changeset antes de confirmar. Mantenha `ScheduleState=DISABLED`.

**Fase 3, primeira carga:** preencha `.env` com os Outputs, depois:

```bash
export DATA_LAKE_BUCKET=nome-do-output
python -m ingestion.pipeline.cli --source synthetic --upload
python -m ingestion.pipeline.cli --source olist --upload
make dbt-build
```

O upload usa suas credenciais locais e o Python do ambiente virtual. Comece pelos sintéticos.
O `dbt build` constrói tudo, inclusive os modelos da Olist, portanto as duas cargas são
necessárias. Depois, execute a máquina de estados manualmente com `{"source": "olist"}`.

Não execute esta fase automaticamente. Capturas do console devem confirmar upload, Glue,
Athena, Step Functions e CloudFormation antes que o README declare recursos implantados.

**Fase 4, GitHub OIDC:**

1. Crie (uma vez por conta) o provedor `token.actions.githubusercontent.com`, audience
   `sts.amazonaws.com`, conforme o
   [guia do GitHub](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws).
2. Reimplante informando `GitHubRepository` e `GitHubOidcProviderArn`.
3. Crie o environment `aws-dev` no GitHub, com aprovação obrigatória.
4. Variáveis: `ENABLE_AWS_DEPLOY=true`, `AWS_REGION`, `AWS_DBT_ROLE_ARN`, `ATHENA_WORKGROUP`,
   `DATA_LAKE_BUCKET`, `GLUE_BRONZE_DATABASE`.
5. O alvo `infrastructure` exige ainda `AWS_DEPLOY_ROLE_ARN`, uma role que **não** é criada
   pelo template (pendência). Até lá, faça o deploy de infraestrutura localmente.

## Limpeza

1. Desabilite o agendamento e aguarde execuções e consultas terminarem.
2. Remova os schemas criados pelo dbt (`_silver`, `_gold`, `_snapshots`) no Athena/Glue. Eles
   não pertencem à stack.
3. `sam delete --stack-name NOME_DA_STACK`.
4. O bucket é **retido** de propósito. Se quiser apagá-lo, esvazie **todas as versões e
   delete markers** pelo console ("Empty") e só então exclua o bucket. Isso é irreversível.
5. Verifique log groups restantes, o provedor OIDC, o bucket de artefatos do SAM e o Billing.

## Registro das partições Bronze (`run_id`)

As tabelas externas Bronze usam partição Hive `run_id`, pois os arquivos são gravados em caminhos como `.../orders/run_id=20261226T120000000000Z/part-0.parquet`.

O template declara `PartitionKeys: [{Name: run_id, Type: string}]`, mas o CloudFormation não cria automaticamente as partições que surgem depois do deploy. Após cada ingestão, execute o registro pelo AWS Glue API (não lê os arquivos Parquet e não executa consultas Athena):

```bash
python scripts/register_bronze_partitions.py \
  --database supply_chain_dev_bronze \
  --bucket SEU_BUCKET \
  --region us-east-2
```

O script descobre diretórios `run_id=...` no S3 e registra as partições com `BatchCreatePartition`. É idempotente para partições já existentes. Ajuste o nome do database conforme os parâmetros usados no deploy. A role que executa o script precisa de `glue:GetTables`, `glue:BatchCreatePartition` e `s3:ListBucket` limitado aos prefixos `bronze/tables/*`.

**Limitação atual:** a Step Function valida e registra o manifesto de ingestão, mas não chama esse script nem registra partições automaticamente. Na primeira versão, execute o comando após a ingestão. Automatizar esse passo dentro da Lambda de registro é uma evolução posterior e exige adicionar permissões Glue específicas à role da função.

## Evidências necessárias

O SAM não comprova por si só a implantação. Antes de documentar recursos como efetivamente
existentes, preserve evidência de:

- status da stack CloudFormation;
- tabela e aba Resources da stack;
- tabelas Glue e seus schemas;
- layout do bucket S3;
- workgroup Athena;
- execução bem-sucedida da Step Functions;
- funções Lambda implantadas;
- configuração de OIDC sem expor credenciais.
