<p align="center">
  <img src="assets/jev-header.svg" alt="Jev subagent router: 51% lower cost, 65% fewer tokens, +164 ms median latency, same 8.0 quality score" width="100%">
</p>

# jev-subagent-router

Pick the right Claude model and effort level for every subagent, automatically.

Each time Claude Code launches a subagent, this plugin asks
[TypeSafe's Jev](https://typesafe.ai) decision model two questions about the task:

- **Model:** `haiku`, `sonnet` or `opus`, choosing the cheapest that will do the job reliably
- **Effort:** `low`, `medium`, `high` or `xhigh` for that model

It starts in **shadow mode**: it logs what it would choose and changes nothing.
Once you trust its picks, switch to **enforce mode** and it sets the subagent's
model and effort for you.

## Benchmark

The numbers in the header come from 12 tasks on this repo, with Claude Opus 5.5
as orchestrator. The benchmark compares the `subagent-driven-development` skill
choosing subagent models against "use a subagent" with this plugin in enforce
mode. Most of the saving comes from dispatching fewer subagents. Jev's part is
picking the right model for each one: the judge rated its choice right-sized on
11 of 12 tasks, against 7 of 12.

## Requirements

- Claude Code
- Python 3.9+ as `python3` on your `PATH` (standard library only, nothing to install)
- A TypeSafe API key, or an OpenRouter key with access to Jev

## Install

In Claude Code:

```
/plugin marketplace add ebronkhorst94/claude-plugins
/plugin install jev-subagent-router@ebronkhorst94
```

Add your key to `~/.claude/settings.json` (all projects) or
`.claude/settings.local.json` (one project):

```json
{
  "env": {
    "TYPESAFE_API_KEY": "your-key"
  }
}
```

To use OpenRouter instead, also set
`"TYPESAFE_BASE_URL": "https://openrouter.ai/api"` and `"JEV_MODEL": "typesafe/jev-latest"`.

Restart Claude Code.

## Check it works

1. Ask Claude to do something with a subagent, for example
   *"use an Explore subagent to list the Python files in this repo"*.
2. Run `/jev-subagent-router:report`.

You should see one call with Jev's model and effort pick. If you see an error
instead, the report shows the reason (missing key, timeout, etc.).

## Usage

**Shadow mode (default).** Use Claude Code as normal for a while, then run
`/jev-subagent-router:report` to see:

- which models and effort levels Jev picked
- how often it agreed with the model Claude chose itself
- confidence and latency

**Enforce mode.** Add `"JEV_ROUTER_MODE": "enforce"` to the same `env` block and
restart. Jev's picks are now applied, except when:

- its confidence is below `JEV_MIN_CONFIDENCE`
- Claude already chose the model or effort explicitly for that subagent
- the subagent will not run on Jev's model. Effort is picked for a specific
  model, so it is only applied together with it.

If Jev is slow, unreachable or gives no usable answer, the subagent runs
unchanged. The plugin never blocks your session.

## High-stakes guardrail

Some work is never routed to a cheap model or low effort. Jev is told to treat a
task as high-stakes, and pick **opus** with at least **high** effort, when it
requires judging, changing or deciding something in:

- security of code or infrastructure, including infrastructure-as-code
- authentication, authorisation, secrets and credentials
- compliance, regulatory or policy work (SOC 2, ISO 27001, GDPR, HIPAA, PCI DSS)
- payments, ledgers and financial calculations
- personal data, data retention or deletion, and data migrations
- incident response and production infrastructure changes

A review or audit in these areas counts even if it only reads files. Listing or
summarising files there, with no judgement about their safety or correctness,
does not. The list lives in `HIGH_STAKES` in
[`scripts/jev_router/policy.py`](scripts/jev_router/policy.py).

## Settings

All settings are environment variables. Set them in the `env` block of your
Claude Code settings.

| Variable | Default | Description |
|---|---|---|
| `TYPESAFE_API_KEY` | none | Required. API key for TypeSafe or OpenRouter |
| `JEV_ROUTER_MODE` | `shadow` | `enforce` applies Jev's picks |
| `JEV_MIN_CONFIDENCE` | `0.6` | Minimum confidence to apply a pick (model and effort checked separately) |
| `JEV_RESPECT_EXPLICIT` | `1` | `0` lets Jev override a model or effort Claude set explicitly |
| `JEV_SEND_PROMPT` | `1` | `0` sends only the subagent type and short description, never the prompt |
| `JEV_MAX_PROMPT_CHARS` | `6000` | Prompts longer than this are truncated before sending |
| `JEV_TIMEOUT_S` | `4` | Request timeout in seconds |
| `JEV_ROUTER_LOG` | `~/.claude/jev-router/log.jsonl` | Where decisions are logged |
| `JEV_ROUTER_DISABLE` | `0` | `1` turns the plugin off without uninstalling it |
| `TYPESAFE_BASE_URL` | `https://api.typesafe.ai` | API endpoint |
| `JEV_MODEL` | `jev-latest` | Jev model id |

## Privacy

To make a decision, the plugin sends the subagent's type, its short description
and its prompt (truncated) to TypeSafe, or to OpenRouter if configured. Prompts
can contain code and file contents from your project.

- Set `JEV_SEND_PROMPT=0` to send only the type and description.
- Set `JEV_ROUTER_DISABLE=1` in a project's `.claude/settings.local.json` to
  turn the plugin off for that project.

Decisions are logged locally to `JEV_ROUTER_LOG`. Nothing else leaves your machine.

## Customising the routing

What counts as a haiku, sonnet or opus task, and what each effort level means,
is defined in [`scripts/jev_router/policy.py`](scripts/jev_router/policy.py).
To change it, fork this repository and install from your fork.

## Limitations

- Enforce mode depends on Claude Code accepting `model` and `effort` overrides
  on subagent launches. Confirm it by checking a subagent's model in the
  transcript (ctrl+o) after enabling enforce mode.
- The report's "looks failed" outcome is a keyword heuristic, not a real quality
  signal.

## Development

```
scripts/
  cli.py              entry point: route | outcome | report
  jev_router/
    config.py         settings from environment variables
    policy.py         questions and criteria sent to Jev
    jev.py            Jev API client
    decision.py       which picks to apply (pure)
    hooks.py          PreToolUse / PostToolUse handlers
    log.py            JSONL decision log
    report.py         log summary
  tests/
```

Run the tests from the plugin folder:

```bash
python3 -m unittest discover -s scripts -t scripts
```

## Uninstall

```
/plugin uninstall jev-subagent-router@ebronkhorst94
```

Your log at `~/.claude/jev-router/` is not removed.

## Licence

[Apache 2.0](../../LICENSE)
