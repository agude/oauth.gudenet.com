# Task runner for oauth.gudenet.com. Run `just` to list the recipes.

set shell := ["bash", "-euo", "pipefail", "-c"]

# List the recipes.
default:
    @just --list

# Install the locked development environment.
sync:
    uv sync --locked

# Regenerate uv.lock after changing dependencies in pyproject.toml.
lock:
    uv lock

# Run every read-only static check.
lint:
    uv run --locked ruff check .
    uv run --locked ruff format --check .
    uv run --locked actionlint
    uv run --locked zizmor --pedantic --quiet .

# Apply the formatter and the safe lint fixes.
format:
    uv run --locked ruff format .
    uv run --locked ruff check --fix .

# Type-check the scripts and the tests.
type-check:
    uv run --locked mypy scripts tests

# Run the test suite. Extra arguments go to pytest.
test *args:
    uv run --locked pytest {{ args }}

# Check the files in site/ against the rules in README.md.
check-site:
    uv run --locked scripts/check_site.py site

# Run every check that CI runs on the source tree.
check: lint type-check test check-site

# Check that the public server returns the files in site/ as Bluesky needs them.
check-live:
    uv run --locked scripts/check_site.py --live site

# Install the pre-commit hook, which runs `just lint`.
hooks-install:
    #!/usr/bin/env bash
    set -euo pipefail
    hooks_path="$(git config --get core.hooksPath || true)"
    if [[ -z "$hooks_path" ]]; then
        uv run --locked pre-commit install
        exit 0
    fi
    # Print a path with symbolic links resolved. Its last components may not
    # exist yet.
    canonical() {
        local path="$1" suffix=""
        while [[ ! -d "$path" ]]; do
            suffix="/$(basename "$path")$suffix"
            path="$(dirname "$path")"
        done
        printf '%s%s\n' "$(cd "$path" && pwd -P)" "$suffix"
    }
    # `pre-commit install` refuses to run while core.hooksPath is set, so
    # write a hook that calls the pre-commit runner at Git's effective path.
    # A hooks directory outside this repository is shared with other
    # repositories, and this project's hook must not replace theirs.
    hooks_dir="$(canonical "$(git rev-parse --path-format=absolute --git-path hooks)")"
    top="$(canonical "$(git rev-parse --show-toplevel)")"
    git_dir="$(canonical "$(git rev-parse --path-format=absolute --git-common-dir)")"
    case "$hooks_dir/" in
        "$top/"* | "$git_dir/"*) ;;
        *)
            echo "hooks-install: core.hooksPath is $hooks_path, which is outside this repository." >&2
            echo "hooks-install: Call 'just lint' from the pre-commit hook there, or give this" >&2
            echo "hooks-install: repository its own: git config core.hooksPath .git/hooks" >&2
            exit 1
            ;;
    esac
    hook="$hooks_dir/pre-commit"
    content="$(printf '%s\n' \
        '#!/usr/bin/env bash' \
        '# Installed by `just hooks-install`.' \
        'exec uv run --locked pre-commit run --hook-stage pre-commit')"
    if [[ -f "$hook" && "$(cat "$hook")" == "$content" ]]; then
        echo "hooks-install: already installed at $hook"
        exit 0
    fi
    if [[ -e "$hook" || -L "$hook" ]]; then
        backup="$(mktemp "$hook.backup.XXXXXX")"
        mv "$hook" "$backup"
        echo "hooks-install: moved the existing hook to $backup"
    fi
    mkdir -p "$(dirname "$hook")"
    printf '%s\n' "$content" > "$hook"
    chmod +x "$hook"
    echo "hooks-install: installed $hook"

# Remove tool caches and the virtual environment.
clean:
    rm -rf .mypy_cache .pytest_cache .ruff_cache .venv
