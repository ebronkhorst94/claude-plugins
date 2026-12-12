# Package structure (by layer)

Organise code **by layer** under the base package `<package>` (e.g. `com.example.userservice`). Every class goes in exactly one of these packages. Don't create others without a clear reason, and never put classes in the base package except the `@SpringBootApplication` class.

```
<package>
├── <Name>Application              @SpringBootApplication, @ConfigurationPropertiesScan
├── controller/                    @RestController classes: HTTP in, DTOs out. No business logic, no repositories
├── service/                       @Service classes: business rules and @Transactional boundaries
├── repository/                    Spring Data repositories
├── model/
│   ├── entity/                    JPA entities (or Mongo documents)
│   ├── dto/                       Request and response records, with Bean Validation on requests
│   └── event/                     Domain event records, e.g. UserCreatedEvent
├── messaging/                     SQS/Kafka/Rabbit publishers and listeners
├── client/                        Outbound HTTP clients (RestClient, Feign) to other services
├── config/                        @Configuration classes and @ConfigurationProperties records
└── exception/                     Custom exceptions and the @RestControllerAdvice returning ProblemDetail
```

Only create the packages the service needs: no `messaging/` without messaging, no `client/` without outbound calls.

## Rules

- **Dependencies point inwards**: `controller → service → repository`. Controllers never call repositories, and services never return entities to controllers. Map entities to DTOs in the service; a static `from(entity)` factory on the response record is enough.
- **Naming**: `<Domain>Controller`, `<Domain>Service`, `<Domain>Repository`, `<Domain>` for the entity, `<Action><Domain>Request` / `<Domain>Response` for DTOs (or a shared `<Domain>Request` when create and update take the same fields), `<Domain><Event>Event`, `<Domain><Event>Publisher` / `<Domain><Event>Listener`.
- **Several domains** (e.g. users and orders) share the same layer packages: `controller/UserController` and `controller/OrderController`, not new top-level packages per domain.
- **Spring AI**: `AiController` in `controller/`, `AiService` in `service/`, `AiConfig` in `config/`, chat request and response records in `model/dto/`.
- **Tests mirror the main packages**: `controller/UserControllerTest`, `service/UserServiceTest`, and so on. Shared Testcontainers configuration stays in the base test package.
