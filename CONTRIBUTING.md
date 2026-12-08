# Contributing

Issues and pull requests are welcome.

## Workflow

1. Fork the repository and branch from `main` (`feature/…`, `bugfix/…` or `task/…`).
2. Make your change, with tests where it changes behaviour.
3. Check it locally:
   ```bash
   pipx run ruff check . && pipx run ruff format --check .
   python3 -m unittest discover -s plugins/<plugin>/scripts -t plugins/<plugin>/scripts
   claude plugin validate . && claude plugin validate plugins/<plugin>
   ```
4. Open a pull request against `main`. CI must pass and a maintainer must approve
   before it is squash-merged.

## Adding a plugin

- Put it in `plugins/<name>/` with a `.claude-plugin/plugin.json` and a `README.md`.
- Add an entry to `.claude-plugin/marketplace.json` and the table in the root `README.md`.
- Keep it focused: one plugin, one job, no extra dependencies unless essential.
- Python code targets 3.9+ and puts tests in `scripts/tests/` so CI picks them up.

## Licence

By contributing you agree that your contributions are licensed under the
[Apache 2.0 licence](LICENSE).
