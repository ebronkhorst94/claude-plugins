# /java:microservice

Describe a Spring Boot microservice and get it built: generated, implemented and tested.

Part of the [`java` plugin](../../README.md).

> [!IMPORTANT]
> **This is not a wrapper around the Spring CLI.**
> `spring init` only gives you an empty skeleton. This skill uses **your description of the service as the specification** and builds all of it: database schema, entities, business rules, REST endpoints, validation, error handling, events and integrations, with tests for every feature.
> You get a working service that does what you described, not a project you still have to fill in.

## Contents

- [Quick start](#quick-start)
- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [What you get](#what-you-get)
- [Requirements](#requirements)
- [Guarantees](#guarantees)
- [Network access](#network-access)
- [Customising](#customising)

## Quick start

1. Install the [`java` plugin](../../README.md#install).
2. Run the skill, optionally passing your description straight in:

   ```
   /java:microservice
   /java:microservice a user service that stores users in PostgreSQL and publishes sign-ups to SQS
   ```

3. Answer a few short questions, approve the plan and the `/goal`, and let it build.

You can also just ask: "create a new Spring Boot service" or "new java microservice".

## What it does

You describe what the service does. Claude then:

1. **Generates the project** with the [Spring Initializr](https://start.spring.io) CLI, using the latest stable Spring Boot, the newest supported Java and the dependencies you confirm.
2. **Turns your description into a feature checklist**, each item traced back to your words, plus any assumptions it had to make.
3. **Sets a [`/goal`](#built-to-a-goal)** that the whole checklist is implemented, tested and passing.
4. **Builds every feature end to end**, ticking each one off as its tests pass, then smoke-tests the running service.

> [!TIP]
> The more specific your description, the more complete the result. Mention what the service stores, the operations it supports, its rules (e.g. "emails must be unique") and what it talks to.

### Example

You write:

> A user service that stores users in PostgreSQL. The frontend can create, update and delete users over REST. When a user is created, it's sent on an SQS queue so other services can react.

Claude turns it into this checklist, then builds and tests every item:

- [x] Users are stored in PostgreSQL (id, email, name, timestamps)
- [x] `POST /users` creates a user and rejects invalid input with 400
- [x] `GET /users/{id}` returns a user, or 404 if unknown
- [x] `PUT /users/{id}` updates a user
- [x] `DELETE /users/{id}` deletes a user
- [x] A user-created event is published to SQS after the user is saved

Along the way it writes:

- The Flyway migration, JPA entity, repository, service and controller
- A `ProblemDetail` error handler
- The SQS publisher
- `compose.yaml` with Postgres and LocalStack
- Tests, including one that checks the event actually lands on the queue

### Built to a goal

Claude Code's `/goal` command sets a condition that Claude keeps working towards until it's met. Before writing any feature code, the skill proposes one like:

```
/goal Every item under "Features" in ~/code/user-service/README.md is checked off,
each implemented end to end with at least one test covering it, and ./gradlew test passes
```

- **You approve it once.** Claude then works through the whole checklist without stopping halfway or handing back stubs.
- **Never a blocker.** If your Claude Code can't propose a goal itself, the skill shows you the `/goal` line to run if you want it, and starts building straight away either way.
- **Blocked?** If something outside the code gets in the way, such as Docker not running, it stops and tells you.
- **No shortcuts.** It never weakens or deletes tests to meet the goal.
- **Stop any time** with `/goal clear`.

## How it works

```
toolchain ─▶ versions ─▶ onboarding ─▶ generate ─▶ setup ─▶ /goal: build every feature ─▶ verify
```

### 1. Toolchain

- Checks for `spring` and `java`, and installs whatever is missing.
- If your JDK is older than the newest supported Java, you can upgrade it or target the highest version it can run.

### 2. Versions

- Reads the live Initializr metadata from start.spring.io.
- Uses the default Boot version (always the latest stable) and the highest supported Java version. Nothing is hard-coded.

### 3. Onboarding

A few short questions:

- **AI?** Whether it's an AI service. If yes: LLM provider, model, and whether it needs chat memory.
- **Identity:** service name, group ID, build tool and output directory.
- **Description:** what the service does. This is the spec that gets built, so be specific.
- **Dependencies:** confirm the suggested ones (database, migrations, API style, messaging, AWS, security) and pick any extras.
- **Plan:** approve the final plan, including the feature checklist and assumptions.

### 4. Generate

- Runs `spring init` with the confirmed settings.
- Never overwrites an existing directory.
- Falls back to the start.spring.io API if the CLI isn't available.

### 5. Setup

Adds what Initializr can't:

- Spring Cloud AWS, AWS SDK and springdoc, at versions resolved from Maven Central to match your Boot version
- `application.yml` with secrets from env vars, plus a `local` profile for LocalStack
- `compose.yaml` services (Postgres, MySQL, Redis, LocalStack) and Testcontainers wiring
- A project `README.md` holding the feature checklist

### 6. Build

Sets the `/goal`, then implements each feature in order:

1. Flyway migration
2. Entity and repository
3. Service rules
4. Endpoints with validation and proper status codes
5. Events and integrations
6. Tests

Each item is ticked off in the project README once its tests pass.

### 7. Verify

- Compiles and runs the full test suite.
- Smoke-tests the running service against `compose.yaml`.
- If tests fail only because Docker isn't running, it tells you instead of deleting tests.

## What you get

### Package structure

Every generated service is organised **by layer**:

```
com.example.userservice
├── UserServiceApplication
├── controller/          REST controllers: HTTP in, DTOs out, no business logic
├── service/             Business rules and transaction boundaries
├── repository/          Spring Data repositories
├── model/
│   ├── entity/          JPA entities
│   ├── dto/             Request and response records, validated
│   └── event/           Domain events, e.g. UserCreatedEvent
├── messaging/           Queue and topic publishers and listeners
├── client/              Outbound HTTP clients to other services
├── config/              @Configuration and @ConfigurationProperties
└── exception/           Custom exceptions and the ProblemDetail error handler
```

- **One direction:** `controller → service → repository`. Controllers never touch repositories, and entities never leave the service layer.
- **Only what's needed:** a service with no messaging has no `messaging/`.
- **Shared packages:** multiple domains live side by side, e.g. `controller/UserController` and `controller/OrderController`.
- **Tests mirror** the main packages.

To use a different structure, edit [`references/package-structure.md`](references/package-structure.md).

### Dependency suggestions

Your description is matched against a catalogue of trigger words, and each suggestion comes with the reason it was picked. For example, "stores user profiles and publishes sign-up events to SQS" suggests:

| Suggestion | Because |
| ---------- | ------- |
| PostgreSQL + JPA | "stores user profiles" |
| Flyway | there's a relational database |
| AWS SQS | "publishes sign-up events to SQS" |

- **Always included:** `actuator`, `validation` and `configuration-processor`.
- **Added with infrastructure:** `testcontainers`.
- **Nothing else** is added without your confirmation.

### AI services (Spring AI)

If you say the service has AI features, it also gets a working LLM round trip:

- **Providers:** Anthropic, OpenAI, Amazon Bedrock or Ollama (others can be typed in)
- **Version:** Spring AI matched to your Boot line (2.x for Boot 4, 1.1.x for Boot 3.5)
- **Code:** `AiConfig`, `AiService` and `AiController` exposing `POST /ai/chat`
- **Memory:** optional in-memory chat memory keyed by `conversationId`
- **Tests:** they mock the `ChatClient`, so they never call a real LLM
- **Model:** lives in config as `${AI_MODEL:<default>}`, so you can switch without a code change

```bash
export ANTHROPIC_API_KEY=...        # or OPENAI_API_KEY / AWS credentials
./mvnw spring-boot:run
curl -s localhost:8080/ai/chat -H 'Content-Type: application/json' -d '{"message":"Say hello"}'
```

## Requirements

- Claude Code
- `bash`, `curl` and `jq` (the skill installs `jq` if it's missing)
- Docker, for the Testcontainers tests and the `compose.yaml` services

The Spring Boot CLI and a JDK are installed for you if they're missing:

| Platform | Installs with |
| -------- | ------------- |
| macOS | Homebrew (preferred), then MacPorts or SDKMAN |
| Linux / WSL | SDKMAN |
| Windows | Scoop (or winget for the JDK) |

> [!NOTE]
> LocalStack is pinned to a community version, because its `latest` image needs a `LOCALSTACK_AUTH_TOKEN`.

## Guarantees

- Builds every feature your description asks for, with tests, and nothing it doesn't ask for or clearly imply.
- Never weakens or deletes tests to get them passing.
- Never asks which Spring Boot or Java version to use; it always uses the latest.
- Never overwrites an existing directory.
- Never adds a dependency you didn't confirm.
- Never writes API keys or secrets to files, only env var references.
- Never hard-codes an LLM model ID in Java code.

## Network access

| Host | Why |
| ---- | --- |
| `start.spring.io` | Initializr metadata and project generation |
| `repo1.maven.org` | Current Spring Cloud AWS, Spring AI and springdoc versions |
| Homebrew, SDKMAN, Scoop | Installing tools, only when they're missing |
| Your LLM provider's docs | Finding the current recommended model, only when you choose AI |

Nothing about your project is sent anywhere except the generation parameters sent to start.spring.io.

## Customising

- **Group ID, build tool, AWS region:** use the plugin [settings](../../README.md#settings).
- **Everything else:** edit the skill files below.

The skill uses Claude Code's progressive-disclosure layout. `SKILL.md` holds the step-by-step flow, and Claude only reads a reference file when it reaches the step that needs it.

```
skills/microservice/
├── README.md                        this file (for people; Claude doesn't load it)
├── SKILL.md                         the 8-step flow
├── references/
│   ├── toolchain.md                 installing the Spring CLI and JDK
│   ├── capability-catalogue.md      description → dependencies, core questions, extras
│   ├── aws-localstack.md            Spring Cloud AWS, SQS patterns, LocalStack
│   ├── spring-ai.md                 Spring AI setup
│   ├── package-structure.md         the by-layer package layout
│   └── spring-boot-4.md             Boot 4 package moves and gotchas
├── scripts/resolve-versions.sh      Initializr and Maven Central version lookups
└── assets/README.template.md        example of the generated project's README
```

| To change | Edit |
| --------- | ---- |
| Package layout | [`references/package-structure.md`](references/package-structure.md) |
| Dependency suggestions | [`references/capability-catalogue.md`](references/capability-catalogue.md) |
| Always-on dependencies, steps, rules | [`SKILL.md`](SKILL.md) |
| Generated project README | [`assets/README.template.md`](assets/README.template.md) |

### Running the version script by hand

```bash
resolve-versions.sh initializr                      # BOOT, JAVA, JAVA_SUPPORTED
resolve-versions.sh check-deps web,data-jpa,flyway  # flags unknown Initializr IDs
resolve-versions.sh maven io.awspring.cloud spring-cloud-aws-dependencies
```
