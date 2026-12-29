# Cloud compatibility

This package keeps older accounts manageable. No cloud provider in this directory has a collection binding. Its resource list must never determine the number of available collectors.

## Review

The checked-in definitions cover 158 services. Of those, 154 define a sample request. Blackbaud, Google Maps, Google Slides and Zoho Survey only define an account entry. The separate Sayver fixture uses a reserved test host. These counts describe the legacy configuration, with no claims about live service availability.

Only [Gmail and Google Calendar](candidates.json) are shortlisted for development. Mail and events have a clear owner and time. Before release, bind each account and scope separately, implement incremental reads and test duplicates, interruption, account changes, cancellations and revocation. Both candidates have an empty collection list.

| Existing route | What the code actually obtains | Review decision |
| --- | --- | --- |
| [Gmail](providers/gmail.json) | A five-message sample, plus legacy [message lookup](node/gmail.mjs) | Evaluate mailbox and label sync |
| [Google Calendar](providers/googlecalendar.json) | Five event summaries with start and end times | Evaluate event and recurrence sync |
| [Slack](providers/slack.json), [GitHub](providers/github.json), [WhatsApp](providers/whatsapp.json) | Public channels, repositories or business templates | These do not identify the owner's messages or work |
| [Google Tasks](providers/googletasks.json), [Microsoft To Do](providers/microsoft_todo.json) | Lists of task lists | Individual tasks and changes are missing |
| [Todoist](providers/todoist.json) | A project list with a read/write scope | Collection requires a narrower permission review |
| Profiles, team directories, marketing accounts, public feeds | Account metadata or shared resources | Keep outside personal collection |

Other definitions stay available for old accounts only. A provider can return to review with a specific personal record, identity scheme, least-privilege scope and evidence for replay and withdrawal. The catalog rejects query and preview as collection capabilities.

## Maintenance

- [providers/](providers/) contains the legacy definitions keyed by slug. [provider-order.json](provider-order.json) preserves the host order. [Icons](resources/Icons/) match each slug.
- [fixtures/sayver.json](fixtures/sayver.json) is only for offline tests. Release builds remove this row.
- [candidates.json](candidates.json) is a human-reviewed shortlist. A new provider does not enter it automatically.
- [resources/catalog.json](resources/catalog.json) is generated for older hosts. The host stages the three files in [node/](node/) together with [sayver.mjs](../sayver/sayver.mjs) under its Pico resource directory. The host owns dependency versions and credentials.

From this directory, rebuild the compatibility resource after a definition changes. Review the diff with the source and icon.

```sh
python3 -IB providers.py --write
python3 -IB providers.py
python3 -IB check-icons.py --check
python3 -IB -m unittest discover -s tests -p test_providers.py
```

Validation is offline. It never calls tools from provider definitions.
