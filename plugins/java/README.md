# java

Java tooling for Claude Code.

| Skill | What it does |
| ----- | ------------ |
| [`/java:microservice`](skills/microservice/README.md) | Describe a Spring Boot microservice and get it built: generated, implemented, tested. Not just `spring init`: every feature you describe is built and tested, driven by a `/goal`. |

Each skill has its own README covering how it works, its requirements and how to customise it.

## Install

```
/plugin marketplace add ebronkhorst94/claude-plugins
/plugin install java@ebronkhorst94
```

## Settings

Set your team's defaults once so they're pre-selected by the skills:

```
/plugin configure java@ebronkhorst94
```

| Setting | Default | Used for |
| ------- | ------- | -------- |
| `default_group_id` | `com.example` | Group ID offered first for new services |
| `build_tool` | `Maven` | Build tool offered first (Maven, Gradle – Kotlin DSL, Gradle – Groovy) |
| `aws_region` | `eu-west-1` | Region in generated config and the LocalStack setup |

The skills still ask about each one, so you can override them every time.

## Layout

```
plugins/java/
├── .claude-plugin/plugin.json      manifest and settings
└── skills/
    └── microservice/               /java:microservice — see its README
```
