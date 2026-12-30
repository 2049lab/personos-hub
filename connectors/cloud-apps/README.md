# Cloud compatibility

This package keeps older accounts manageable. No cloud provider in this directory has a collection binding. Its resource list must never determine the number of available collectors.

## Current integrations

[Current routing for each of the 158 legacy entries](../../docs/coverage.zh-CN.md) shows which packages can poll accounts, which share a connection and which remain unimplemented. The earlier preview review below describes the old handlers only.

Check the [installable Hub](../../README.md#install-from-personos-hub) for the standalone read-only connectors. These use their own permissions and stable record IDs. Old account grants never transfer to new collectors.

## Local exports

On Mac, choose the matching profile and authorize a dedicated folder. PersonOS processes files you export. These profiles cannot call the service, read a token or change an old account. Each guide links to upstream export instructions.

[Mail](../mail-exports/README.md) · [Calendars](../calendar-exports/README.md) · [Contacts](../contact-exports/README.md) · [Notes](../note-exports/README.md) · [Transcripts](../transcript-exports/README.md) · [Tables](../table-exports/README.md)

## Legacy accounts

[Read the full route review](review.md) for the configured requests and missing capability for every service. The 158 definitions include 154 sample requests and four account entries. The Sayver test fixture is excluded.

| Decision | Services | Reason |
| --- | ---: | --- |
| Keep on the [account sync shortlist](candidates.json) | 2 | Gmail and Google Calendar have identifiable records. Incremental reads, scope changes, replay and withdrawal still need testing. |
| Revisit with an owner filter | 16 | Samples include issues, meetings or other plausible personal records. |
| Keep directories outside collection | 77 | Work, documents, conversations and financial containers need item-level access. |
| Retire from discovery | 63 | Identity checks, shared operations, public feeds and entries without a read route do not establish personal activity. |

Existing accounts retain their original slugs, order and connection definitions for management and revocation. A provider can return to review with a concrete personal record, least-privilege scope, identity scheme, trigger and tests.

## Maintenance

- [providers/](providers/) contains the legacy definitions keyed by slug. [provider-order.json](provider-order.json) preserves the host order. [Icons](resources/Icons/) match each slug.
- [fixtures/sayver.json](fixtures/sayver.json) is only for offline tests. The mock registration must return the requested PersonOS client name and exact loopback callback. Release builds remove this row.
- [candidates.json](candidates.json) is a human-reviewed shortlist. A new provider does not enter it automatically.
- [resources/catalog.json](resources/catalog.json) is generated for older hosts. The host stages the three files in [node/](node/) together with [sayver.mjs](../sayver/sayver.mjs) under its Pico resource directory. The host owns dependency versions and credentials.

From this directory, rebuild the compatibility resource after a definition changes. Review the diff with the source and icon.

```sh
python3 -IB providers.py --write
python3 -IB providers.py
python3 -IB check-icons.py --check
python3 -IB -m unittest discover -s tests -p test_providers.py
```

Validation is offline. It never calls tools from provider definitions. On macOS the suite also compiles the [profile fixtures](tests/ExportProfilesCheck.swift) against the actual file parsers and checks replay behavior.
