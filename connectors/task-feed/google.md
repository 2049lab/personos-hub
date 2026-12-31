[Scheduled task feed](README.md) · [Exporter](../../shared/snapshots/google.py) · [Offline tests](../../shared/snapshots/test_google.py)

<a name="中文指南"></a>

# Google Workspace scheduled export

This optional script exports one snapshot per `run` command. PersonOS reads the files without launching `gws`, receiving its credentials or calling a model.

| Grant | Window | Saved data | Google read scopes |
| --- | --- | --- | --- |
| `gmail` | First page(s) of the current inbox | Subject, From header and receipt time. No message body, preview or attachment. | [gmail.metadata](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get) |
| `calendar` | Ongoing and upcoming primary calendar events over 14 days, ordered by start | Title and start time. All-day events use midnight in the calendar time zone. | [calendar.calendarlist.readonly](https://developers.google.com/workspace/calendar/api/v3/reference/calendarList/get) and [calendar.events.readonly](https://developers.google.com/workspace/calendar/api/v3/reference/events/list) |

## Set up a job

Sign in to the [Google Workspace CLI](https://github.com/googleworkspace/cli) yourself and verify the active account. Keep the CLI configuration outside the export folder.

On macOS, run the commands from `shared/snapshots/` with Python 3.11. Replace the example email with your primary address. The `grant` command checks that it matches the signed-in account. Grant and run only the service you want.

```sh
folder="$HOME/Documents/PersonOS-Google"
python3 -IB google.py grant gmail "$folder" --account you@example.invalid
python3 -IB google.py run gmail "$folder" --limit 30
```

To include the calendar, grant it separately.

```sh
python3 -IB google.py grant calendar "$folder" --account you@example.invalid
python3 -IB google.py run calendar "$folder"
```

Inspect the output locally. If **Scheduled task feed** is already installed in PersonOS, select this dedicated directory.

Use your existing scheduler for the `run` command only. The script does not install a scheduler. Use absolute paths to Python, the script and the folder. Give the job the same user, trusted `PATH` and CLI configuration. For a command-only Agent job, disable model processing and keep the output local.

## Limits and withdrawal

- Each run replaces `gmail.posfeed` or `calendar.posfeed` atomically. The default window is 50 candidates. Set `--limit` to 1–2,000. A run follows up to 50 pages, performs one metadata request per inbox candidate and accepts files up to 8 MiB. A limit warning means additional results were available. Busy accounts can miss changes between runs. Long labels are shortened to fit the feed.
- The exporter checks the [Gmail identity](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users/getProfile) or primary calendar before and after the read. It binds requests to the verified address. Each folder keeps a local account digest and separate grant markers. Use a new folder for a different account. Account and item identifiers are hashed. Titles and sender headers are readable and may contain personal information. Only use a private directory.
- A failed request, invalid page, unexpected account or revoked grant leaves the previous feed untouched. The job returns a nonzero exit code. A valid empty window replaces the feed with an empty array. Removing rows does not remove records already imported into PersonOS.
- Disable the corresponding scheduled job and revoke the local grant. A run already in progress checks the grant again before publishing. To stop ingestion, disconnect the folder in PersonOS. Revoking access leaves existing files and imported records in place. Manage Google authorization separately in your Google account.

```sh
python3 -IB google.py revoke gmail "$folder"
python3 -IB google.py revoke calendar "$folder"
```

The [tests](../../shared/snapshots/test_google.py) use simulated CLI responses. Run `python3 -IB test_google.py` without a Google account.
