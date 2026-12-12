# Spring Boot 4 notes

Read this before writing code or tests for a Spring Boot 4.x project.

Boot 4 split its auto-configuration into per-technology modules, and some familiar classes moved. Check imports against what's on the classpath instead of writing them from memory. Known moves:

- `@WebMvcTest` is in `org.springframework.boot.webmvc.test.autoconfigure`, from `spring-boot-starter-webmvc-test`.
- Initializr's `web` ID now adds `spring-boot-starter-webmvc`.
- Jackson 3 uses the `tools.jackson.*` packages. In tests, prefer JSON string literals over an injected `ObjectMapper`.
- Testcontainers 2.x containers live in per-module packages and artifacts, e.g. `org.testcontainers.postgresql.PostgreSQLContainer` (`testcontainers-postgresql`) and `org.testcontainers.localstack.LocalStackContainer` (`testcontainers-localstack`).
- `@MockitoBean` (from `org.springframework.test.context.bean.override.mockito`) replaces `@MockBean`.
- The `opentelemetry` Initializr ID adds `spring-boot-starter-opentelemetry` and a Grafana LGTM Testcontainer. With no collector running locally, expect OTLP export warnings in the log.
