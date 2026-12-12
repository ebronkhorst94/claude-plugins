# Spring AI setup

Read this only if the user chose AI in 3-AI. The goal is a basic request/response with an LLM working out of the box, on top of whatever AI features the checklist asks for.

1. **Version**: if Initializr added the Spring AI BOM, keep the version it chose. Otherwise run `resolve-versions.sh maven org.springframework.ai spring-ai-bom 15` and pick the newest version in the line that matches Spring Boot: **Spring AI 2.x for Spring Boot 4.x**, **1.1.x for Spring Boot 3.5**. Import `org.springframework.ai:spring-ai-bom` in `<dependencyManagement>` (Maven) or as `platform(...)` (Gradle), and add the provider starter **without** a version.
2. **Web**: the chat endpoint needs `web` (or `webflux`). Add it if it isn't already selected, and say so.
3. **Configuration** in `application.yml`. Secrets always come from env vars and are never written into the file:

   | Provider | Properties |
   |---|---|
   | Anthropic | `spring.ai.anthropic.api-key: ${ANTHROPIC_API_KEY}`, `spring.ai.anthropic.chat.options.model: ${AI_MODEL:<id>}`, `spring.ai.anthropic.chat.options.max-tokens: 1024` |
   | OpenAI | `spring.ai.openai.api-key: ${OPENAI_API_KEY}`, `spring.ai.openai.chat.options.model: ${AI_MODEL:<id>}` |
   | Bedrock | `spring.ai.bedrock.aws.region: ${AWS_REGION:<region>}`, `spring.ai.bedrock.converse.chat.options.model: ${AI_MODEL:<id>}`. Credentials come from the standard AWS chain, so no key goes in the file. |
   | Ollama | `spring.ai.ollama.base-url: ${OLLAMA_BASE_URL:http://localhost:11434}`, `spring.ai.ollama.chat.options.model: ${AI_MODEL:<id>}`. Add an `ollama` service to `compose.yaml`. |

   Property names occasionally change between Spring AI versions. Check them against the reference docs for the version you resolved before writing them.
4. **Code**, placed by layer (see [package-structure.md](package-structure.md)):
   - `config/AiConfig`: a `@Bean ChatClient chatClient(ChatClient.Builder builder)` that calls `.defaultSystem(...)` with a one-line system prompt describing the service's purpose (from the 3b description).
   - `service/AiService`: `String ask(String prompt)`, implemented as `chatClient.prompt().user(prompt).call().content()`.
   - `controller/AiController`: `POST /ai/chat` taking `{"message": "..."}` and returning `{"reply": "..."}`, with request and response records in `model/dto/` and `@NotBlank` on `message`.
   - If memory was chosen, add `MessageChatMemoryAdvisor` with the auto-configured `ChatMemory` as a default advisor, and take an optional `conversationId` in the request.
5. **Tests must not call a real LLM.** In `src/test/resources/application.yml`, set a dummy key (e.g. `spring.ai.anthropic.api-key: test-key`) so the context starts, and replace `ChatClient`/`AiService` with `@MockitoBean` in a `@WebMvcTest` for `AiController`.
6. **README**: add the required env vars (`ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / AWS credentials, `AI_MODEL`) and a sample call:
   `curl -s localhost:8080/ai/chat -H 'Content-Type: application/json' -d '{"message":"Say hello"}'`

Never hard-code a model ID in Java code; it lives in config behind `${AI_MODEL:...}`.
