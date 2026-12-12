# Capability catalogue

Match the service description against this table to suggest dependencies. IDs marked **(Initializr)** go into `--dependencies`. Items marked **(manual)** aren't on start.spring.io, so Step 5 adds them after generation (see [aws-localstack.md](aws-localstack.md) and [spring-ai.md](spring-ai.md)).

| Capability | Trigger words in description | Add |
|---|---|---|
| REST API | endpoint, API, HTTP, REST, expose, frontend calls | `web` (Initializr) |
| Reactive REST | reactive, non-blocking, streaming, WebFlux | `webflux` (Initializr) |
| GraphQL | graphql, query schema | `graphql`, `web` (Initializr) |
| PostgreSQL | postgres, relational, SQL, store, persist, records | `data-jpa`, `postgresql` (Initializr) |
| MySQL | mysql, mariadb, aurora mysql | `data-jpa`, `mysql` (Initializr) |
| MongoDB | mongo, document store | `data-mongodb` (Initializr) |
| Redis / cache | cache, redis, session, rate limit | `data-redis`, `cache` (Initializr) |
| Flyway | auto-suggest whenever a relational DB is chosen | `flyway` (Initializr) |
| Liquibase | liquibase | `liquibase` (Initializr) |
| Kafka | kafka, event stream, topic | `kafka` (Initializr) |
| RabbitMQ | rabbit, amqp | `amqp` (Initializr) |
| OAuth2 / JWT | auth, login, JWT, token, Cognito, Okta, Auth0 | `oauth2-resource-server`, `security` (Initializr) |
| Scheduling | cron, nightly, scheduled, batch job | built in (`@EnableScheduling`); suggest ShedLock (manual) for multiple instances |
| Docker Compose dev | local DB, run locally | `docker-compose` (Initializr) |
| Lombok | lombok | `lombok` (Initializr) |
| Feign client | calls other services, downstream | `cloud-feign` (Initializr) or the built-in `RestClient` |
| Resilience | retry, circuit breaker, flaky downstream | `cloud-resilience4j` (Initializr) |
| Observability | metrics, tracing, OpenTelemetry, OTLP | `opentelemetry` (Initializr); add `prometheus` only if Prometheus scraping is wanted |
| **AWS SQS** | SQS, queue, consume/publish messages on AWS | `io.awspring.cloud:spring-cloud-aws-starter-sqs` (manual) |
| AWS SNS | SNS, fan-out, notification topic | `spring-cloud-aws-starter-sns` (manual) |
| AWS S3 | S3, bucket, upload files, avatars, documents | `spring-cloud-aws-starter-s3` (manual) |
| AWS Secrets Manager | secrets, credentials from AWS | `spring-cloud-aws-starter-secrets-manager` (manual) |
| AWS Parameter Store | SSM, parameter store, config from AWS | `spring-cloud-aws-starter-parameter-store` (manual) |
| AWS DynamoDB | dynamo, DynamoDB | `spring-cloud-aws-starter-dynamodb` (manual) |
| AWS SES | send email via AWS, verification email, welcome email | `spring-cloud-aws-starter-ses` (manual) |
| Other AWS SDK | Cognito admin, Lambda invoke, Kinesis, Step Functions… | `software.amazon.awssdk:<service>` + `software.amazon.awssdk:bom` (manual) |
| OpenAPI docs | swagger, openapi, API docs | `org.springdoc:springdoc-openapi-starter-webmvc-ui` (manual) |
| **Spring AI – Anthropic** | AI, LLM, Claude, summarise, classify, generate, chat | `spring-ai-anthropic` (Initializr) or `org.springframework.ai:spring-ai-starter-model-anthropic` (manual) |
| Spring AI – OpenAI | OpenAI, GPT | `spring-ai-openai` (Initializr) or `spring-ai-starter-model-openai` (manual) |
| Spring AI – Bedrock | Bedrock, AI on AWS | `spring-ai-bedrock-converse` (Initializr) or `spring-ai-starter-model-bedrock-converse` (manual) |
| Spring AI – Ollama | local model, Ollama, offline | `spring-ai-ollama` (Initializr) or `spring-ai-starter-model-ollama` (manual) |
| Spring AI – vector store | RAG, embeddings, semantic search, "search our docs" | `spring-ai-vectordb-pgvector` (Initializr) or `spring-ai-starter-vector-store-pgvector` (manual), plus `postgresql` |

For Spring AI, use the Initializr ID if Initializr lists it, because Initializr then adds the Spring AI BOM for you. If it isn't listed, add the starter by hand in Step 5.

## Core questions

Always ask these, unless the description already answered them clearly. Put each inferred answer first, marked `(Suggested)`:

- **Database?** None / PostgreSQL / MySQL / MongoDB / DynamoDB / Redis
- **Schema migrations?** (only if relational) Flyway (Recommended) / Liquibase / None
- **API style?** REST (Spring MVC) / Reactive REST (WebFlux) / GraphQL / None (worker only)
- **Messaging?** AWS SQS / AWS SNS / Kafka / RabbitMQ / None
- **Other AWS services?** S3 / Secrets Manager / Parameter Store / DynamoDB / SES / none
- **Security?** None / OAuth2 resource server (JWT) / Spring Security basic

## Extras

For the "Add anything else?" question, offer the common extras that aren't selected yet: `Lombok`, `Caching (Redis)`, `Scheduling/ShedLock`, `OpenAPI docs (springdoc)`, `HTTP client (RestClient/OpenFeign)`, `Resilience4j`, `Observability (Micrometer + OTLP)`, `Docker Compose dev support`. The user can type others; map them to Initializr IDs with the metadata.

## Validating IDs

Before generating, run `resolve-versions.sh check-deps <comma-separated IDs>`. For any `MISSING` ID (IDs change between Initializr releases), find the closest match by name in the metadata and tell the user what you swapped.
