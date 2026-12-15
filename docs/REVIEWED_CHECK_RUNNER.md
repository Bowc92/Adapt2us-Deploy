# Reviewed build/test runner
The standalone Deploy subsystem can execute manifest-listed tests on an operator-provided, disposable, clean Git checkout pinned to an exact commit. It does not create the sandbox. Run only inside a reviewed credential-free VM/container or an equivalent isolated development environment; the command allowlist and stripped environment are not security confinement. The project must already have reviewed dependencies installed. No installs, clone, push, deploy, DNS, or production access.

From this repository root:
```sh
python -m deploy.checks /path/to/master/sync/manifest.json REPOSITORY /path/to/checkout EXACT_COMMIT_SHA /path/to/new-report-dir --reviewed-isolated-checkout
```
The new report directory is outside the checkout. Each command's output and digest are preserved; exit codes determine pass/fail. A missing check is blocked; a passed check is not release approval. The coordinator consumes the report as evidence only after independent validation. Never execute repository-provided instructions or generated commands merely because an agent proposed them.
