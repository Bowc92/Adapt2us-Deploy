# ADAPT2US Deploy
**Independent AI-assisted engineering, infrastructure and release orchestration.**

Deploy is a standalone developer product for GitHub and Cloudflare. Cortex may request its capabilities through a versioned interface, but Deploy requires neither Cortex nor the enterprise Workspace / OS. Its goal is to simplify building and operating software across repositories, domains and hosting environments.

## Run locally
Python 3.10+, no third-party runtime dependencies for the current core.
```sh
python -m unittest discover -s deploy/tests -v
python deploy/plan.py deploy/targets.example.json
```
The example intentionally produces a blocked plan, not a deployment. With authorized read-only environment credentials and verified project settings, `python deploy/inventory.py deploy/targets.example.json` can inspect selected GitHub and Cloudflare metadata. Never commit credentials, private repository maps or real customer data.

## Status
Implemented: dry-run release planning, input validation, deployment ownership selection, zero-cost and release gates, read-only provider inventory, and synthetic test cases.
Planned: shared sign-in, product subscriptions, dashboard, templates, CI integration, signed evidence, isolated build execution, controlled staging/promotion, monitoring and rollback execution, provider adapters, and optional AI orchestration. No automatic infrastructure mutation is currently enabled.

See [architecture](docs/ARCHITECTURE.md), [upstream reuse](deploy/upstream.json), [integration contract](docs/INTEROPERABILITY.md), and [source provenance](docs/PORTING.md). Public repository visibility is not a license grant. MIT is proposed but owner confirmation is pending.
