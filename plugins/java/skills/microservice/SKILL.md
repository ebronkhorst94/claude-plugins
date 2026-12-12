---
name: microservice
description: "Build a new Java Spring Boot microservice from a description of what it does: generates the project with the Spring Initializr CLI (latest Boot and Java), infers dependencies from the description, then implements and tests every feature the description asks for, driven by a /goal. Can wire up Spring AI for LLM features."
argument-hint: "[description of the service]"
allowed-tools:
  - Bash("${CLAUDE_SKILL_DIR}/scripts/resolve-versions.sh" *)
  - Bash(spring *)
  - Bash(./mvnw *)
  - Bash(./gradlew *)
---

# Java Microservice Builder

Use this when the user runs `/java:microservice` (or asks for a "microservice", "java micro", or a "new Spring Boot service"). It installs the Spring Boot CLI if it isn't there, asks whether the service has AI features, asks the user to describe the service, suggests the dependencies the service needs, confirms them, and generates the project with `spring init`. If AI is chosen, it also sets up Spring AI so the service can send a basic request to an LLM and get a response back.

**This is not a wrapper around `spring init`.** Generating the project is the start, not the end. The user's description is the specification: turn it into a feature checklist, set a `/goal` on that checklist, and build each feature end to end (schema, entities, service logic, API, events, error handling and tests) until the whole checklist is implemented and the tests pass. The user should finish with a working service that does what they described, not an empty skeleton.

Description passed with the command (blank if none was given): $ARGUMENTS

## Files in this skill

Read each reference at the step that points to it, not up front.

| File | Use it for |
|---|---|
| `${CLAUDE_SKILL_DIR}/scripts/resolve-versions.sh` | All version and dependency-ID lookups. Run it; don't read it. Called `resolve-versions.sh` below |
| [references/toolchain.md](references/toolchain.md) | Installing the Spring CLI and JDK, and what to do when the JDK is too old |
| [references/capability-catalogue.md](references/capability-catalogue.md) | Turning the description into dependencies, the core questions and the extras |
| [references/aws-localstack.md](references/aws-localstack.md) | Any AWS service: Spring Cloud AWS, SQS patterns, LocalStack |
| [references/spring-ai.md](references/spring-ai.md) | Only if AI was chosen |
| [references/package-structure.md](references/package-structure.md) | Where every class goes. Read before writing any code |
| [references/spring-boot-4.md](references/spring-boot-4.md) | Read before writing code or tests on Spring Boot 4.x |
| [assets/README.template.md](assets/README.template.md) | A complete example of the generated project's README. Copy its structure and detail, not its content |

## Configured defaults

These come from the plugin settings (`/plugin configure java@<marketplace>`). Use them as the pre-selected answers, not as fixed choices. If a value below still reads literally as `${user_config.…}`, the setting was never saved; use the fallback in brackets instead.

- Group ID: `${user_config.default_group_id}` (fallback `com.example`)
- Build tool: `${user_config.build_tool}` (fallback `Maven`)
- AWS region: `${user_config.aws_region}` (fallback `eu-west-1`). Use it wherever a reference file says `<region>`.

## Fixed defaults (do NOT ask about these)

- **Spring Boot**: always the latest stable release, found at run time. Never hard-code it.
- **Java**: the highest version Initializr supports, found at run time. The only exception is an older JDK the user declines to upgrade (Step 1).
- **Language**: Java. **Packaging**: jar.
- **Always-on dependencies**: `actuator`, `validation`, `configuration-processor`, and `testcontainers` if any infrastructure dependency is chosen.

---

## Step 1 — Toolchain

```bash
command -v spring && spring --version
command -v java && java -version
command -v jq
uname -s   # Darwin = macOS, Linux = Linux/WSL
```

Install only what's missing, following [references/toolchain.md](references/toolchain.md). Compare the JDK's major version with `JAVA` from Step 2; if it's older, offer the two options in that file.

## Step 2 — Versions

```bash
"${CLAUDE_SKILL_DIR}/scripts/resolve-versions.sh" initializr
```

It prints `BOOT` (always the latest stable release), `JAVA` (the highest supported) and `JAVA_SUPPORTED`. If `jq` is missing, install it (`brew install jq` / `apt install jq` / `scoop install jq`). If start.spring.io can't be reached, run `spring init --list` and read the versions from its output.

## Step 3 — Onboarding

Use the AskUserQuestion tool when it's available. It allows at most 4 questions per call and 4 options per question, and the user can always type a custom answer. Without it, ask the same questions in plain text.

### 3-AI. Is this an AI service? (always first, on its own)

Ask: **"Is this going to be a microservice that implements some sort of AI functionality?"**
- `No`
- `Yes — call an LLM (chat, summarise, classify, extract)`
- `Yes — and I'll need RAG / embeddings later`

If **Yes**, ask one follow-up call:
1. **LLM provider**: `Anthropic (Claude)`, `OpenAI`, `Amazon Bedrock`, `Ollama (local)`; others can be typed. If the description mentions AWS, list Bedrock first, marked `(Suggested)`.
2. **Model**: look up the provider's current recommended general-purpose model at run time (provider docs or a web search) and offer it as the default. Never hard-code it; it goes in config as `${AI_MODEL:<id>}`.
3. **Conversation memory?**: `No — single request/response (Recommended for a first version)` / `Yes — in-memory chat memory`.

### 3a. Project identity (one call)

1. **Service name**: free text, e.g. `user-service`. It becomes `artifactId` and `name`.
2. **Group ID**: offer the configured group ID first, plus the org's usual one if the repo or context shows it.
3. **Build tool**: `Maven` → `maven-project`, `Gradle – Kotlin DSL` → `gradle-project-kotlin`, `Gradle – Groovy` → `gradle-project`. List the configured build tool first, marked `(Default)`.
4. **Output directory**: the current directory (default) or a path.

Package name: `<groupId>.<artifactId without dashes>`, e.g. `com.example.userservice`.

### 3b. Describe the service

If a description was passed with the command (near the top of this file), use it and only ask about real gaps. Otherwise ask one open question, making clear that this description is what gets built:

> "Describe what this service does. I'll build all of it, not just the skeleton, so the more specific you are the better. Mention what it stores, the operations it supports, how it's called (HTTP, events, schedule), its rules (e.g. emails must be unique), and anything it talks to (queues, other services, AWS, third-party APIs)."

Turn the description into a **feature checklist**: short, testable items, each traced to the user's words. For example, "stores users in PostgreSQL, the frontend can create, update and delete them, and each new user is sent on an SQS queue" becomes:

- [ ] Users are stored in PostgreSQL (id, email, name, timestamps)
- [ ] `POST /users` creates a user and rejects invalid input with 400
- [ ] `GET /users/{id}` returns a user, or 404 if unknown
- [ ] `PUT /users/{id}` updates a user
- [ ] `DELETE /users/{id}` deletes a user
- [ ] A user-created event is published to SQS after the user is saved

Fill obvious gaps with the simplest reasonable choice (e.g. a duplicate email returns 409) and list each as an **assumption**. Don't add features the description doesn't ask for or clearly imply. If something central is genuinely ambiguous, ask one short follow-up question rather than guessing.

### 3c. Suggest dependencies

Read [references/capability-catalogue.md](references/capability-catalogue.md). Show the suggestions, each with a one-line reason tied to the user's words, e.g.:

> - **PostgreSQL + JPA** — "stores user profiles"
> - **Flyway** — you have a relational DB, so schema migrations are recommended
> - **AWS SQS** — "publishes user sign-up events to a queue"

Then use AskUserQuestion (multiSelect) to let the user **confirm or deselect** them, grouped by category, at most 4 per question. Also ask the catalogue's core questions that the description didn't answer.

If a confirmation question comes back with no answer, don't treat it as "deselect everything" and don't ask again. Keep those suggestions and say so plainly in the 3e plan.

### 3d. Anything else?

One multiSelect with the extras from the catalogue that aren't selected yet.

### 3e. Confirm

Run `resolve-versions.sh check-deps <ids>` and swap any `MISSING` IDs as the catalogue describes. Then show the final plan in one block:
- Boot and Java versions, build tool, coordinates
- Initializr dependency IDs, and any **manual** dependencies (AWS, springdoc and so on) with their resolved versions
- If AI was chosen: the Spring AI version, provider and model
- The **feature checklist and assumptions**

Ask once: "Build this?" If the user is clearly away or running unattended, go ahead.

---

## Step 4 — Generate

```bash
spring init \
  --boot-version="$BOOT" --java-version="$JAVA" \
  --language=java --packaging=jar --type="$TYPE" \
  --group-id="$GROUP" --artifact-id="$ARTIFACT" --name="$ARTIFACT" \
  --description="$DESCRIPTION" --package-name="$PACKAGE" \
  --dependencies="$DEPS" \
  "$OUTPUT_DIR/$ARTIFACT"
```

If the target directory already exists and isn't empty, stop and ask; never overwrite.

**Fallback** if the CLI isn't installed or misbehaves: `curl -s https://start.spring.io/starter.zip -d bootVersion=$BOOT -d javaVersion=$JAVA -d type=$TYPE -d dependencies=$DEPS … -o app.zip && unzip app.zip -d "$OUTPUT_DIR/$ARTIFACT"`.

## Step 5 — Setup (plumbing only)

- **Manual dependencies**: resolve each version with `resolve-versions.sh maven <group> <artifact>`.
  - For AWS, follow [references/aws-localstack.md](references/aws-localstack.md).
  - For springdoc, use `org.springdoc springdoc-openapi-starter-webmvc-ui` (`-webflux-ui` if reactive). springdoc **3.x is for Spring Boot 4.x**, 2.x for Spring Boot 3.x.
- **AI**: follow [references/spring-ai.md](references/spring-ai.md).
- **Older JDK with Gradle**: if the user kept an older JDK and `JAVA` is lower than its major version, Gradle's `java { toolchain { languageVersion = … } }` block needs that exact JDK installed and fails otherwise. Replace it with `tasks.withType(JavaCompile).configureEach { options.release = <JAVA> }` (Kotlin DSL: `options.release.set(<JAVA>)`). Maven's `java.version` already compiles with `--release`, so it needs no change.
- **Config**: convert `application.properties` to `application.yml`:
  - `spring.application.name`
  - Datasource from env vars with local defaults, e.g. `${DB_URL:jdbc:postgresql://localhost:5432/<db>}`
  - `spring.jpa.open-in-view: false` and, with Flyway, `spring.jpa.hibernate.ddl-auto: validate`
  - `management.endpoints.web.exposure.include: health,info`. Add `prometheus` only if the `prometheus` dependency was chosen.
  - Add `@ConfigurationPropertiesScan` to the application class.
- **Local infrastructure**: `compose.yaml` with the needed services (Postgres/MySQL/Redis, plus LocalStack for AWS), and the matching Testcontainers in the generated `TestcontainersConfiguration`.
- **Project README**: write it from [assets/README.template.md](assets/README.template.md), a complete worked example. Keep its sections and level of detail, replace every example value with this service's, drop sections that don't apply, and remove the leading comment. Put the feature checklist under **Features** with every item unchecked. Delete Initializr's `HELP.md`.

Step 5 writes no feature code; Step 6 builds the features.

## Step 6 — Build the described functionality (driven by `/goal`)

This is the main part of the job: implement every item on the feature checklist.

### Set the goal first

Before writing feature code, set a session goal so the work continues until the whole checklist is done. The user already approved the plan in 3e, so never stop and wait for the goal:

```
/goal Every item under "Features" in <OUTPUT_DIR>/<ARTIFACT>/README.md is checked off, each implemented end to end with at least one test covering it, and <TEST_COMMAND> passes in <OUTPUT_DIR>/<ARTIFACT>
```

Use the real path and test command (`./mvnw test` or `./gradlew test`).
- If the `set_goal` tool is available, propose the goal with it. It asks the user to approve, so don't ask separately first.
- If it isn't, don't pause. Mention the `/goal …` line once as optional ("run this if you want Claude Code to hold me to it"), then start building straight away. `/goal` is a command only the user can type.
- If the user declines the goal or doesn't set it, work through the whole checklist in this turn anyway.
- If tests can't pass for a reason outside the code (e.g. Docker isn't running), stop and tell the user rather than weakening or deleting tests.

### Build each feature

Read [references/package-structure.md](references/package-structure.md) and [references/spring-boot-4.md](references/spring-boot-4.md) first. Then work through the checklist one feature at a time, in dependency order:

1. **Schema**: a Flyway migration for any new table or column, starting at `V1__init.sql`. Never edit a migration that has already run; add a new `V<n>__*.sql`.
2. **Entity and repository**, with constraints that match the migration (e.g. a unique email both in SQL and as a 409 in the API).
3. **Service**: the business rules from the description, with `@Transactional` boundaries, returning DTOs.
4. **API**: controller endpoints with request and response records, Bean Validation on input, and proper status codes (201 + `Location` on create, 204 on delete, 400 for invalid input, 404 for unknown IDs, 409 for conflicts). Map errors in one `@RestControllerAdvice` returning `ProblemDetail`.
5. **Integrations**: events, queues, scheduled jobs and outbound calls (AWS patterns in [references/aws-localstack.md](references/aws-localstack.md)).
6. **Tests**: at least one per feature. Use a `@WebMvcTest` slice for API behaviour and validation, and a `@SpringBootTest` with Testcontainers for persistence and messaging. For a queue event, assert that the message actually lands on the queue.
7. **Tick it off**: once the feature's tests pass, change its `- [ ]` to `- [x]` in the README.

Build only what the checklist and its assumptions cover. If you find another feature is needed, add it to the checklist as an assumption and say so in the summary.

## Step 7 — Verify

```bash
cd "$OUTPUT_DIR/$ARTIFACT"
./mvnw -q -DskipTests compile && ./mvnw -q test     # or ./gradlew compileJava && ./gradlew test
```

If tests fail only because Docker isn't running, say so rather than deleting tests.

When infrastructure is involved and Docker is running, do a smoke run:
1. `docker compose up -d`
2. Start the app with the `local` profile on a free port.
3. Call one endpoint per feature with `curl`, and check that any messages arrived (e.g. `awslocal --region <region> sqs receive-message …`).
4. Stop the app and run `docker compose down`.

Offer `git init && git add -A && git commit -m "Initial implementation"`, but only run it if the user agrees.

## Step 8 — Summary

Tell the user in a few lines:
- Location, Spring Boot version, Java version, build tool
- The features built (the ticked checklist) and the assumptions made
- The dependencies added, split into Initializr and manual
- How to start it locally
- If AI was chosen: the provider, model, Spring AI version, the env var to export, and the `curl` command for `POST /ai/chat`
- Anything to watch, e.g. `SqsTemplate` auto-creating queues
- One sensible next step

## Rules

- Never ask which Spring Boot or Java version to use; always find the latest at run time.
- On macOS, always use `brew` for installs unless Homebrew is unavailable and the user declines to install it. Never trust a Homebrew tap without asking.
- Never overwrite an existing directory.
- Suggest dependencies from the description; never add them silently. The user confirms the final list.
- The description is the spec. Build every feature it asks for, end to end and tested; never stop at a skeleton. Don't build features it doesn't ask for or clearly imply.
- Set a `/goal` on the feature checklist before building, and never weaken or delete tests to meet it.
- Organise code by layer, as set out in [references/package-structure.md](references/package-structure.md).
- Always ask the AI question first. Never write API keys or real credentials into files; reference env vars only.
- Never hard-code an LLM model ID in Java code. It lives in config behind `${AI_MODEL:...}`.
