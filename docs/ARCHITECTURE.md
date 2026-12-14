# ADAPT2US Deploy — engineering execution architecture

```mermaid
flowchart TD
    U[Independent Developer or Organization] --> A[ADAPT2US Deploy]
    C[Optional Cortex Orchestrator] --> A
    A --> P[Verified Identity and Entitlements]
    P --> Q[Release Policy and Planning]
    Q --> G[GitHub Repository Adapter]
    Q --> T[Template and Build Orchestrator]
    Q --> F[Cloudflare Inventory Adapter]
    T --> S[Isolated Tests and Security Review]
    F --> S
    S --> R{Verified Release Gates}
    R -->|Pass and authorized| D[Existing Deployment Pipeline]
    R -->|Blocked| B[Report and Repair]
    D --> M[Live Verification and Monitoring]
    M --> K[Rollback and Audit Evidence]
```

Current code implements planning and read-only inventory, not the future deployment pipeline. Deployment planning and execution must be separated. Independent authorization must be enforced by Deploy even when Cortex is the requester.

## Reuse strategy
Use official Cloudflare MCP and Skills for agent connectivity, Workers SDK (Wrangler/Miniflare) for tooling, Wrangler Action for protected CI/CD, workerd for portable local runtime, and Cloudflare Agents for optional persistent agents. Reference Saasflare, Better Auth, Micropreneur Starter, B2B SaaS Starter, Saasaloy, Hono, Cloudflare OS Starter and Agents Starter for SaaS architecture, account workflows, modular templates and APIs. See deploy/upstream.json for exact repositories. Verify licenses and pins before adopting code; avoid wholesale merging incompatible frameworks. No upstream source has been vendored.

## Product scope
Repository management, application generation, dependency/build/test checks, environment configuration, domain/hosting mapping, staging, production releases, monitoring, rollback, and AI-assisted development. Support optional local Lemonade and authorized OpenAI/Gemini adapters without required paid inference. Proposed hosted product at deploy.adapt2us.com; independent developer and business market; separate subscriptions or explicit workspace bundle rights. Public self-hosted licensing and hosted subscription access are distinct. Preserve zero-additional-spend default.

## Implementation milestones
1. CLI planner and read-only inventory (code committed; tests need execution).
2. Verified source/target binding and immutable evidence, versioned service contracts, authenticated API, tenant identity and product entitlements.
3. Isolated build runner, pinned template/toolchain adapters, GitHub checks, staging and protected deployment integration.
4. Dashboard, onboarding, authorized production promotion, post-release health checks, rollback and audit.
5. Independently marketable hosted product; validate security, reliability, licensing, cost and support before commercial release.
