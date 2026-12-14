# Deploy and The Unbreakable release subsystem
**Architecture reconciliation — 2026-12-13.** Target design, not a production audit. Historical references are not competing product requirements. Current owner decisions and framework v1.1 govern.

Preserve historic engineering gateway, supervised self-improvement, isolated worktrees, bounded sandboxing, evidence-backed builds, immutable releases, rollback and restore. AOC observes and recovers agent tasks; AI Builder authors; Cortex coordinates objectives. Use official GitHub and Cloudflare connector, Wrangler, Miniflare, workerd and reviewed upstream candidates. No deployment from locally asserted evidence alone; independently verify target, test, cost, permissions, source, approval and rollback. Existing copies in Cortex and master are compatibility snapshots. No mandatory Cortex dependency.

## Recovered architecture (Mermaid reconstruction)
```mermaid
flowchart TD
 A[Independent developer or authorized Cortex] --> B[Deploy release plan]
 B --> C[GitHub source and verified commit]
 C --> D[Isolated build and tests]
 B --> E[Provider inventory and domain mapping]
 D --> F{Release gates}
 E --> F
 F -->|Pass and approved| G[Existing protected deployment pipeline]
 F -->|Blocked| H[AOC recovery and review]
 H --> B
 G --> I[Verify actual release and health]
 I --> J[Evidence and rollback readiness]
```

## Historical register references
- P004 — adap2us v0.6.6 action gateway checkpoint (historical status: PARTIALLY WORKING)
- P017 — Engineering Control Center (historical status: PARTIALLY WORKING)
- P018 — Goose and bridge integrations (historical status: PARTIALLY WORKING)

These are scoped summaries and reconstructed diagrams, not a complete verbatim chat export. Retain original documents and existing repo architecture, test evidence, source, branches and licenses. Recover unavailable files in authorized private staging; never infer a source migration or current runtime readiness from this record. No production writes or paid resources. Product-owned data and independent operation take priority; use versioned authenticated adapters.
