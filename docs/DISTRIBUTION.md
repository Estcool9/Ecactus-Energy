# Distribution and catalog inclusion

The integration is independently published on GitHub and can be added by repository URL in Home Assistant Marketplace or HACS. This is separate from listing in the default catalog.

The `Validate` workflow runs offline and HA runtime tests, Hassfest and strict HACS validation (no ignored checks). Release publishing validates code, runtime, Hassfest, strict HACS validation and brand assets; it does not claim default-catalog approval. The first release is manually installable. Catalog submission must wait for **all** strict HACS checks and a full release as required by [HACS](https://www.hacs.xyz/docs/publish/include/).

Repository administrator checklist:
- Public repo, issues enabled, description, relevant topics (e.g. `home-assistant`, `hacs`, `home-assistant-integration`, `ecactus`, `solar-energy`).
- Verify strict HACS and Hassfest validation on main. Repository topics must be set by an administrator; the GitHub Actions token may lack permission to edit them.
- Publish a release after checks pass, prepare an alphabetically sorted addition to `hacs/default` integration list, and submit an accurate editable PR using the upstream template.
- Default search listing is only available after maintainers merge the request and the catalog refreshes.

Do not install the older and newer Ecactus integrations simultaneously; both intentionally share the technical domain for history-safe upgrades.
