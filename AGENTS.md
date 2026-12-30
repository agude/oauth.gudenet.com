# AGENTS.md

Guidance for coding agents that work in this repository. `README.md` has the
rules for the files in `site/`.

- A push to `main` publishes `site/`. Never put a private key there.
- Do not move, rename, or delete a file in `site/` while an app uses its
  address.
- Use the `just` recipes, and run `just check` before every commit. Workflows
  call the same recipes and nothing else, apart from setup steps.
- Use uv for every Python operation. `exclude-newer = "7 days"` in
  `pyproject.toml` hides newer releases on purpose.
- Actions are pinned to a full commit SHA with a `# vX.Y.Z` comment, and each
  workflow starts from `permissions: {}`. zizmor enforces this.
