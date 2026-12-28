# FinOps

## Contexto informado

Os números abaixo são contexto histórico informado por uma captura externa e não são
dados atuais nem evidência de implantação AWS.

Conta no AWS Free Plan, US$ 140 em créditos e cerca de 174 dias restantes na captura de
referência. A data da captura não é conhecida: confira os valores atuais no console.

**Atenção:** pela [documentação dos planos](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html),
a conta no Free Plan é encerrada quando o prazo termina ou os créditos acabam, com perda de
acesso a recursos e dados. Planeje exportar o que importa, ou migrar para o Paid Plan (com
possibilidade de cobrança), antes disso. Créditos promocionais não garantem gratuidade.

## Onde pode haver custo

| Serviço | Principal direcionador | Controle no projeto | Preços |
|---|---|---|---|
| S3 | armazenamento, requisições, versões | expiração de resultados e versões | [S3](https://aws.amazon.com/s3/pricing/) |
| Athena | dados lidos | Parquet e limite de bytes por consulta | [Athena](https://aws.amazon.com/athena/pricing/) |
| Glue Data Catalog | objetos e requisições | sem jobs nem crawlers | [Glue](https://aws.amazon.com/glue/pricing/) |
| Lambda | requisições e duração | 128 MB, arm64, funções curtas | [Lambda](https://aws.amazon.com/lambda/pricing/) |
| Step Functions | transições de estado | fluxo curto | [Step Functions](https://aws.amazon.com/step-functions/pricing/) |
| EventBridge | eventos | regra desabilitada | [EventBridge](https://aws.amazon.com/eventbridge/pricing/) |
| CloudWatch Logs | ingestão e retenção | retenção de 7 dias | [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) |

Franquias e elegibilidade: [AWS Free Tier](https://aws.amazon.com/free/) e
[FAQ](https://aws.amazon.com/free/free-tier-faqs/). GitHub Actions tem
[cobrança própria](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## Estratégia

1. Orçamento com alertas (por exemplo 10%, 25% e 50% dos créditos) antes do deploy. Alertas
   **não interrompem** gastos.
2. Desenvolver e testar localmente; usar Athena só para validar.
3. O limite de 1 GiB por consulta não é um teto mensal: várias consultas somam.
4. `dbt build --select` para reconstruir apenas o necessário.
5. Evitar repetir cargas: a Silver lê todo o histórico da Bronze, e cada reconstrução Iceberg
   cria arquivos novos.
6. Revisar o Billing semanalmente e limpar o ambiente quando não estiver em uso.
7. Tags de projeto e ambiente: planejado.

Não há estimativa em dólares: ela depende da região e do uso medido. Registre aqui o custo
real somente após uma execução AWS medida e com a data da captura. Enquanto isso, não
apresente valores como cotações atuais.
