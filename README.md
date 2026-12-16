<div align="center">

<h1>claude-plugins</h1>

<a href="https://github.com/ebronkhorst94/claude-plugins/actions/workflows/ci.yml"><img src="https://github.com/ebronkhorst94/claude-plugins/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
<a href="https://github.com/ebronkhorst94/claude-plugins/releases/latest"><img src="https://img.shields.io/github/v/release/ebronkhorst94/claude-plugins?sort=semver" alt="Latest release"></a>
<a href="LICENSE"><img src="https://img.shields.io/github/license/ebronkhorst94/claude-plugins" alt="License"></a>
<a href="https://code.claude.com/docs/en/plugins/overview"><img src="https://img.shields.io/badge/Claude_Code-plugin_marketplace-D97757" alt="Claude Code plugin marketplace"></a>

</div>

Small, focused plugins for Claude Code. Each plugin does one job, ships with its
own documentation and tests, and is safe by default: anything that changes how
Claude works starts in an observe-only mode until you opt in.

## Install

Add the marketplace once, then install any plugin from it:

```
/plugin marketplace add ebronkhorst94/claude-plugins
/plugin install <plugin>@ebronkhorst94
```

Pull in new versions with `/plugin marketplace update ebronkhorst94`.

## Plugins

| Plugin | What it does | Version |
| ------ | ------------ | ------- |
| [jev-subagent-router](plugins/jev-subagent-router) | Picks the model (haiku, sonnet, opus) and effort level for each subagent using TypeSafe's Jev, with a guardrail that keeps security, compliance and other high-stakes work on opus. Shadow mode by default. | 0.2.0 |
| [java](plugins/java) | Java tooling. `/java:microservice` builds a Spring Boot microservice from your description: not just `spring init`, but every described feature implemented and tested, driven by a `/goal`. | 0.2.0 |
| [video](plugins/video) | Video editing for talking-head footage. `/video:transcribe` turns raw footage into a transcript with a time for every word, using Whisper on your own machine. | 0.2.0 |

Each plugin's README covers its requirements, settings and privacy notes.

## Repository layout

```
.claude-plugin/marketplace.json   marketplace manifest listing every plugin
plugins/<name>/                   one folder per plugin, with its own README
.github/workflows/ci.yml          lint and tests for every plugin
```

## Contributing and security

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the
workflow, local checks and how to add a plugin.

Report vulnerabilities privately through
[GitHub security advisories](https://github.com/ebronkhorst94/claude-plugins/security/advisories/new),
not public issues.

## Licence

[Apache 2.0](LICENSE)
