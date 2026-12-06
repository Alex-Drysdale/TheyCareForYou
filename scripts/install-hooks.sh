#!/bin/sh
root=$(git rev-parse --show-toplevel)
cp "$root/scripts/pre-commit" "$root/.git/hooks/pre-commit" && chmod +x "$root/.git/hooks/pre-commit" && echo "pre-commit hook installed"
