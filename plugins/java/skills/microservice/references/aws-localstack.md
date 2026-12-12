# AWS: Spring Cloud AWS, SQS and LocalStack

Read this whenever any AWS service was chosen.

## Dependencies

1. **Spring Cloud AWS version**: `resolve-versions.sh maven io.awspring.cloud spring-cloud-aws-dependencies`. Pick the newest version whose major matches Spring Boot: **4.x for Spring Boot 4.x**, **3.x for Spring Boot 3.x**. If unsure, check the compatibility table in the awspring/spring-cloud-aws README.
2. Import the BOM `io.awspring.cloud:spring-cloud-aws-dependencies` (Maven `<dependencyManagement>` with `<scope>import</scope>`; Gradle `platform(...)`, or `dependencyManagement { imports { mavenBom … } }` with the dependency-management plugin), then add the starters **without** versions.
3. For raw AWS SDK clients, import `software.amazon.awssdk:bom` the same way.
4. For tests, add `org.testcontainers:testcontainers-localstack` (Testcontainers 2.x naming, used by Boot 4) and `io.awspring.cloud:spring-cloud-aws-testcontainers`. The latter lets `@ServiceConnection` wire a `LocalStackContainer` into the Spring Cloud AWS clients.

## Configuration

- `application.yml`: `spring.cloud.aws.region.static: ${AWS_REGION:<region>}`, and each queue or topic name as a property (e.g. `app.queues.user-created: ${USER_CREATED_QUEUE:user-created}`), bound to a `@ConfigurationProperties` record in `config/`.
- `application-local.yml`: `spring.cloud.aws.endpoint: http://localhost:4566` and the dummy credentials `test`/`test` for LocalStack. Never put real credentials in any file; outside local dev, credentials come from the standard AWS chain (profile, env vars or IAM role).

## SQS patterns

- Consume with `@SqsListener("${app.queues.<name>}")` and publish with `SqsTemplate`, in `messaging/` classes named after the domain (e.g. `messaging/UserCreatedPublisher`, with the event record in `model/event/`).
- When an event comes from a database write, publish an application event from the service and send it to SQS from a `@TransactionalEventListener`, so nothing is sent if the transaction rolls back.
- `SqsTemplate` **creates missing queues by default**. That hides typos and region mistakes locally and can create stray queues in production. Mention it in the summary and the project README.
- Test that the message actually lands on the queue: a `@SpringBootTest` with LocalStack, then read the queue with `SqsTemplate.receive(...)` and assert on the payload.

## LocalStack

- **Image**: `localstack/localstack:latest` refuses to start without a `LOCALSTACK_AUTH_TOKEN` ("License activation failed"). Pin a community version that runs without a token, preferring one already pulled locally (`docker images localstack/localstack`), in both `compose.yaml` and the Testcontainers config. If the user has a token, they can use `latest` and pass `LOCALSTACK_AUTH_TOKEN` through from the environment instead. Note the pin in the project README.
- **Resources**: create queues, buckets and so on with an init script at `localstack/init-aws.sh`, mounted at `/etc/localstack/init/ready.d/init-aws.sh` and made executable. Always pass `--region` matching the app's region, because `awslocal` defaults to `us-east-1` and the app won't see resources in another region:
  ```bash
  #!/bin/bash
  awslocal --region "${AWS_REGION:-<region>}" sqs create-queue --queue-name user-created
  ```
- **compose.yaml**: a `localstack` service with `SERVICES` set to the services used (e.g. `sqs`), port `4566`, and the init script volume.
