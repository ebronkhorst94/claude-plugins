<!--
Template for the generated project's README.md.
This is a complete worked example. Keep the section order and level of detail,
replace every example value with the real service's, drop sections that don't
apply (e.g. no Assumptions, no AWS), and delete this comment.
In Step 5, every Features item starts unchecked ("- [ ]"); Step 6 ticks each one
("- [x]") once its tests pass.
-->

# user-service

Stores users in PostgreSQL, exposes CRUD over REST for the frontend, and
publishes a `UserCreatedEvent` to SQS after each user is created so other
services can react.

Spring Boot 4.2.0 · Java 25 · Gradle (Groovy)

## Features

- [ ] Users are stored in PostgreSQL (id, email, first name, last name, timestamps)
- [ ] `POST /users` creates a user and rejects invalid input with 400
- [ ] `GET /users/{id}` returns a user, or 404 if unknown
- [ ] `PUT /users/{id}` updates a user
- [ ] `DELETE /users/{id}` deletes a user
- [ ] A user-created event is published to SQS after the user is saved

### Assumptions

- Emails are unique; creating or updating to an existing email returns 409.
- The SQS event is sent only after the database transaction commits.
- No authentication yet; the service is expected to sit behind a gateway.

## Run locally

Needs Docker.

```bash
docker compose up -d                              # Postgres + LocalStack (creates the user-created queue)
SPRING_PROFILES_ACTIVE=local ./gradlew bootRun    # local profile points AWS at LocalStack
```

- API docs: http://localhost:8080/swagger-ui/index.html
- Health: http://localhost:8080/actuator/health

| Method | Path | Description |
| ------ | ---- | ----------- |
| `POST` | `/users` | Create a user and publish `UserCreatedEvent` |
| `GET` | `/users/{id}` | Get a user |
| `PUT` | `/users/{id}` | Update a user |
| `DELETE` | `/users/{id}` | Delete a user |

```bash
curl -s localhost:8080/users -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","firstName":"Ada","lastName":"Lovelace"}'
```

## Environment variables

| Variable | Default | Notes |
| -------- | ------- | ----- |
| `DB_URL` | `jdbc:postgresql://localhost:5432/users` | |
| `DB_USERNAME` / `DB_PASSWORD` | `users` / `users` | Local defaults only; set real values outside local dev |
| `AWS_REGION` | `eu-west-1` | |
| `USER_CREATED_QUEUE` | `user-created` | Queue name or URL |

AWS credentials come from the standard AWS credential chain (profile, env vars
or IAM role).

## Project structure

```
com.example.userservice
├── controller/      UserController
├── service/         UserService
├── repository/      UserRepository
├── model/
│   ├── entity/      User
│   ├── dto/         UserRequest, UserResponse
│   └── event/       UserCreatedEvent
├── messaging/       UserCreatedPublisher
├── config/          QueueProperties
└── exception/       ApiExceptionHandler
```

## Tests

```bash
./gradlew test
```

Testcontainers starts Postgres and LocalStack, so Docker must be running.

## Notes

- LocalStack is pinned to `4.4` because newer `latest` images require a
  `LOCALSTACK_AUTH_TOKEN`.
- Spring Cloud AWS's `SqsTemplate` creates missing queues by default. Make sure
  queue names are correct in each environment, or turn this off for production.
