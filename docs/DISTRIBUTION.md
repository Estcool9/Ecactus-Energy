# Distribution and catalog inclusion

The integration is independently published on GitHub and can be added by repository URL in Home Assistant Marketplace or HACS. This is separate from listing in the default catalog.

The `Validate` workflow runs offline and HA runtime tests, Hassfest and strict HACS validation (no ignored checks). Release publishing validates code, runtime, Hassfest, strict HACS validation and brand assets; it does not claim default-catalog approval. The first release is manually installable. Catalog submission must wait for **all** strict HACS checks and a full release as required by [HACS](https://www.hacs.xyz/docs/publish/include/).

Repository administrator checklist:
- Public repo, issues enabled, description, relevant topics (e.g. `home-assistant`, `hacs`, `home-assistant-integration`, `ecactus`, `solar-energy`).
- Verify strict HACS and Hassfest validation on main. Repository topics must be set by an administrator; the GitHub Actions token may lack permission to edit them.
- Publish a release after checks pass, prepare an alphabetically sorted addition to `hacs/default` integration list, and submit an accurate editable PR using the upstream template.
- Default search listing is only available after maintainers merge the request and the catalog refreshes.

Do not install the older and newer Ecactus integrations simultaneously; both intentionally share the technical domain for history-safe upgrades.

## Home Assistant 2026.11 and later

Use Settings > Marketplace > Add from link, rather than installing HACS separately. The [official Marketplace catalog guide](https://contributors.home-assistant.io/marketplace/guides/catalog/) explains public listing and the [Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/) explains custom repositories. The manifest includes `energy.solar_batteries` and `energy.meters_monitoring` categories and `cloud` connectivity.

The original repository and Ecactus Energy share `ecactusecos` for historical compatibility. Marketplace explicitly prevents a second installed repository from owning this domain and refuses uninstallation while configuration entries exist. A custom listing can be added, but this alone cannot reassign ownership or updates. Do not remove active configuration entries, purge data, or force an install to resolve this conflict. Existing in-place upgrades must retain the configuration and Recorder history. A supported repository ownership transition is not provided by the current Marketplace UI; keep the previous repository's updates from overwriting the migrated installation.
