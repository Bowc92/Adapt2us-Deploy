# Open-source AI integration scope

Additive candidate register. No dependency installation, upstream import, live connector, data transfer or change to runtime behavior. Preserve existing standalone behavior, permissions, licensing and product ownership. Do not download or execute unreviewed code or weights. Use only explicitly authorized versioned adapters; all candidate versions/licenses/SBOM remain pending. Public distributions require separate review.

| Blueprint | Capability | Candidate upstream |
|---|---|---|
| O4 | Container and hosting | [Podman](https://github.com/containers/podman); [Caddy](https://github.com/caddyserver/caddy); [Dokku](https://github.com/dokku/dokku); [Distribution](https://github.com/distribution/distribution) |
| O4 | Provisioning and configuration | [OpenTofu](https://github.com/opentofu/opentofu); [Ansible](https://github.com/ansible/ansible); [Forgejo](https://github.com/forgejo/forgejo) |
| O5/C5 | SBOM, scanning, signing | [Syft](https://github.com/anchore/syft); [Trivy](https://github.com/aquasecurity/trivy); [Cosign](https://github.com/sigstore/cosign) |
| G4/O4 | Monitoring and backups | [Prometheus](https://github.com/prometheus/prometheus); [Restic](https://github.com/restic/restic); [OpenTelemetry](https://github.com/open-telemetry/opentelemetry-python) |

G = Gemini; O = OpenAI; C = Claude. Each row is a target capability, not proof of implementation. Use synthetic fixtures, verify existing tests, isolate optional feature integration and document rollback. No automatic paid fallback.
