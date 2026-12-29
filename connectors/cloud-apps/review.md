[Cloud compatibility](README.md) · [Sync candidates](candidates.json) · [Hub](../../README.md)

# Legacy route review

For current personal collections, see the [standalone packages](../../README.md#install-from-personos-hub). This table evaluates only the original preview requests.

This audit covers every service under [providers](providers/). Each link opens the actual request definition. The sample column describes what that request **asks for**, including alternate hosted routes where relevant. The last column records the missing personal data or the reason to retire the route. No live account was queried.

These are compatibility records. The host must never infer consent, a schedule or an installable package from this list. Local file exports follow a separate path. The reserved Sayver fixture is excluded.

## Shortlist for account sync (2)

Both routes have an identifiable record and time. The [candidate file](candidates.json) specifies the remaining work. Neither route has an active schedule.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [Gmail](providers/gmail.json) | Five inbox headers with payloads disabled | Select labels, fetch messages, recover history gaps and honor removals. |
| [Google Calendar](providers/googlecalendar.json) | Five event summaries and times | Select calendars, identify occurrences and replay edits or cancellations. |

## Record samples (16)

There is a plausible unit of personal history. Reconsider once reads can be restricted to the owner and repeated safely. A sample gives no evidence of full coverage.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [Attio](providers/attio.json) | Object types or five hosted tasks | Only the hosted sample mentions tasks. Owner and work scope are missing. |
| [Dart](providers/dart.json) | Five tasks | Filter to the owner and track completion and deletion. |
| [Dynamics 365](providers/dynamics365.json) | Five appointments | Require an owner filter and distinguish shared CRM bookings. |
| [Fathom](providers/fathom.json) | Meetings | Verify owner, attendance and authority to retain meeting content. |
| [Google Meet](providers/googlemeet.json) | Five conference records | Select meetings and separate invitations from participation. |
| [Google Super](providers/googlesuper.json) | Names from Google Contacts | Resolve owner and stable contact IDs. Names collide. |
| [Linear](providers/linear.json) | Five issues | Filter to assigned work and track changes after reassignment. |
| [Linkhut](providers/linkhut.json) | Bookmarks | Select private scope and handle URL edits and removal. |
| [Microsoft OneNote](providers/onenote.json) | Five pages | Select notebooks and read authorized page contents and revisions. |
| [Notion](providers/notion.json) | Five recently viewed pages | Recent views miss unvisited edits. Select pages and track revisions. |
| [Outlook](providers/outlook.json) | Five subjects and received times | Bind mailbox and folders, include message IDs and handle moves. |
| [Reddit](providers/reddit.json) | Five inbox notifications | Define durable event IDs and behavior when notifications disappear. |
| [Roam](providers/roam.json) | Meetings | Verify owner, attendance and authority to retain meeting content. |
| [WakaTime](providers/wakatime.json) | Goals | Separate goal configuration from measured coding activity. |
| [Zoho Mail](providers/zoho_mail.json) | Five bookmarks | Verify bookmark ownership. This route provides no email messages. |
| [Zoom](providers/zoom.json) | Five meetings for the signed-in user | Identify occurrences and distinguish schedules from attendance. |

## Work and planning directories (31)

A directory could help choose a scope. A useful collector still needs the user’s records inside it. Do not treat membership as activity.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [Asana](providers/asana.json) | Five workspaces | Select projects and read the owner’s tasks. |
| [Bitbucket](providers/bitbucket.json) | Workspaces | Select repositories and author-specific changes. |
| [Cal](providers/cal.json) | Meeting types | Availability settings cannot establish that a meeting occurred. |
| [Calendly](providers/calendly.json) | Meeting types | Availability settings cannot establish that a meeting occurred. |
| [ClickUp](providers/clickup.json) | Top-level workspace hierarchy or hosted teams | Select lists and read assigned tasks. |
| [Crowdin](providers/crowdin.json) | Five projects | Identify the owner’s translations or reviews. |
| [Daytona](providers/daytona.json) | Five sandboxes | A sandbox inventory gives no work intervals. |
| [GitHub](providers/github.json) | Five repositories | Select repositories and identify the owner’s commits, issues or reviews. |
| [GitLab](providers/gitlab.json) | Five projects | Select projects and author-specific activity. |
| [Google BigQuery](providers/googlebigquery.json) | Five projects | No user-scoped job history. Query content needs separate review. |
| [Google Classroom](providers/google_classroom.json) | Five courses | Require owner-specific assignments and submission history. |
| [Google Tasks](providers/googletasks.json) | Five task lists | Read tasks within selected lists and track completion. |
| [Harvest](providers/harvest.json) | Five projects | No individual time entries. |
| [HighLevel Location](providers/highlevel_location.json) | Calendars | Select calendars and read individual events. |
| [Jira](providers/jira.json) | Projects | Select issues and isolate assignments or actions by the owner. |
| [Microsoft Bookings](providers/microsoft_bookings.json) | Booking businesses | No appointments scoped to the owner. |
| [Microsoft Planner](providers/microsoft_planner.json) | Five plans | Identify the owner’s tasks and completion times. |
| [Microsoft To Do](providers/microsoft_todo.json) | Five task lists | Read tasks within selected lists and track completion. |
| [Monday](providers/monday.json) | Workspaces or hosted boards | Identify assigned items within explicit boards. |
| [Prisma](providers/prisma.json) | Five projects | No personal development activity in project metadata. |
| [Sentry](providers/sentry.json) | Organizations | Organization reads provide no assigned issues or responses. |
| [Supabase](providers/supabase.json) | Organizations | Require an explicit project and a personal activity record. |
| [Ticktick](providers/ticktick.json) | Projects | Select lists and read the owner’s tasks. |
| [Timely](providers/timely.json) | Accounts | No personal time entries. |
| [Todoist](providers/todoist.json) | Projects | Replace the read/write scope before evaluating task reads. |
| [Trello](providers/trello.json) | Boards or a hosted profile | Identify assigned cards and changes within selected boards. |
| [Wrike](providers/wrike.json) | Account information | No assignments or activity. |
| [Zoho Bookings](providers/zoho_bookings.json) | Workspaces | No personal booking records. |
| [Zoho BugTracker](providers/zoho_bugtracker.json) | Portals | Select projects and read assigned tasks or issues. |
| [Zoho Calendar](providers/zoho_calendar.json) | Calendars | Select calendars and read individual events. |
| [Zoho Projects](providers/zoho_projects.json) | Portals | Select projects and read assigned tasks or issues. |

## Documents and media directories (23)

A title, folder or board can help the user choose a document. No definition here binds a chosen document to subsequent content changes.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [Airtable](providers/airtable.json) | Bases | Metadata scope does not read individual records. |
| [Boldsign](providers/boldsign.json) | Five listed documents | Require signed records scoped to the owner and separate consent. |
| [Canva](providers/canva.json) | Five designs | No authorized design contents or revision history. |
| [Confluence](providers/confluence.json) | Spaces | Select pages and retrieve revisions within access limits. |
| [Contentful](providers/contentful.json) | Spaces | No owner-specific entries or revisions. |
| [Dropbox](providers/dropbox.json) | Five file listings | Require a selected folder and file contents. |
| [Excel](providers/excel.json) | Five files | Select a workbook, sheet and safe range. |
| [Google Docs](providers/googledocs.json) | Five document search results | Select documents and read text by revision. |
| [Google Drive](providers/googledrive.json) | Five file IDs and names | Select files and handle revisions, moves and lost access. |
| [Google Photos](providers/googlephotos.json) | Five albums | Require explicit media selection and capture time. |
| [Google Sheets](providers/googlesheets.json) | Five spreadsheet search results | Restrict reads to a selected sheet, range and columns. |
| [Microsoft PowerPoint](providers/microsoft_powerpoint.json) | Five presentations | No selected slide text or revision history. |
| [Microsoft Word](providers/microsoft_word.json) | Drives | No selected documents, contents or revision history. |
| [Miro](providers/miro.json) | Five boards | Select boards and distinguish the owner’s contributions. |
| [Mural](providers/mural.json) | Workspaces | No selected board or owned activity. |
| [NotebookLM](providers/notebook_lm.json) | Recent enterprise notebooks | No selected source text or revision history. |
| [OneDrive](providers/one_drive.json) | Drives | No selected documents, contents or revision history. |
| [Pinterest](providers/pinterest.json) | Five boards | Read pins inside selected boards and track removals. |
| [YouTube](providers/youtube.json) | Owned channels | No viewing history, uploads or transcripts. |
| [Zeplin](providers/zeplin.json) | Five projects | No selected designs or owner-specific revisions. |
| [Zoho Sheet](providers/zoho_sheet.json) | Five workbooks | Select a sheet and limit retained columns. |
| [Zoho Sign](providers/zoho_sign.json) | Folders | No signed documents or signing history. |
| [Zoho WorkDrive](providers/zoho_work_drive.json) | Teams | No selected files or file revisions. |

## Conversation directories and templates (12)

A channel list or template says little about what a user sent or received. Bot and account routes stay distinct for compatibility.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [Aircall](providers/aircall.json) | Five teams | No individual call history. |
| [Basecamp](providers/basecamp.json) | Chats | No selected conversation or message history. |
| [Discord](providers/discord.json) | Five servers | Server membership gives no messages. |
| [Discord Bot](providers/discordbot.json) | A connected server | A bot connection cannot establish the user’s message scope. |
| [Gong](providers/gong.json) | Workspaces | No selected calls or consent to retain recordings. |
| [Intercom](providers/intercom.json) | Five reply macros | No conversations or personal replies. |
| [Pushbullet](providers/pushbullet.json) | Five chats | No selected conversation or message history. |
| [Slack](providers/slack.json) | Up to ten public channels | No personal messages, membership boundary or thread history. |
| [Slackbot](providers/slackbot.json) | Up to ten public channels | No personal messages, membership boundary or thread history. |
| [Webex](providers/webex.json) | Teams | No meeting participation or transcript. |
| [WhatsApp](providers/whatsapp.json) | Five business template names | No personal conversations. |
| [Zoho Cliq](providers/zoho_cliq.json) | Five channels | No selected conversation or message history. |

## Financial directories (11)

Personal expenses and time series may be useful, but balances and transactions require a separate, deliberately limited scope.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [FreshBooks](providers/freshbooks.json) | Businesses | No individual invoices or payments. |
| [Moneybird](providers/moneybird.json) | Administrations | No personal transactions. |
| [QuickBooks](providers/quickbooks.json) | Company information | No personal ledger entries. |
| [Splitwise](providers/splitwise.json) | Expense categories | No personal expenses, shares or settlements. |
| [Square](providers/square.json) | Merchant profile | No owner-scoped purchases or receipts. |
| [Stripe](providers/stripe.json) | Accounts and organizations or hosted products | No personal payments or invoices. |
| [YNAB](providers/ynab.json) | Budget names | No selected account, amounts or transaction IDs. |
| [Zoho Billing](providers/zoho_billing.json) | Five add-ons | No personal bills or payment history. |
| [Zoho Books](providers/zoho_books.json) | Organizations | No owner-scoped entries, reimbursements or invoices. |
| [Zoho Expense](providers/zoho_expense.json) | Organizations | No owner-scoped entries, reimbursements or invoices. |
| [Zoho Invoice](providers/zoho_invoice.json) | Organizations | No owner-scoped entries, reimbursements or invoices. |

## Identity and organization checks (25)

Retain these routes for account management only. A profile or organization name identifies a connection but cannot supply an ongoing personal history.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [Box](providers/box.json) | User profile | Account identity only. |
| [Capsule CRM](providers/capsule_crm.json) | User profile | Account identity only. |
| [Eventbrite](providers/eventbrite.json) | Organizations | Organization membership only. |
| [Exist](providers/exist.json) | User profile | Account identity only. |
| [Facebook](providers/facebook.json) | User profile | Account identity only. |
| [Figma](providers/figma.json) | User profile | Account identity only. |
| [Freeagent](providers/freeagent.json) | User profile | Account identity only. |
| [Gorgias](providers/gorgias.json) | Five teams | No personal support activity. |
| [Instagram](providers/instagram.json) | User profile | Account identity only. |
| [LinkedIn](providers/linkedin.json) | User profile | Account identity only. |
| [Microsoft 365](providers/microsoft_365.json) | User profile | Account identity only. |
| [Microsoft Teams](providers/microsoft_teams.json) | User profile | Account identity only. |
| [Reddit Ads](providers/reddit_ads.json) | User profile | Account identity only. |
| [SharePoint](providers/share_point.json) | User profile | Account identity only. |
| [Stack Exchange](providers/stack_exchange.json) | Linked accounts | Account links supply no authored posts. |
| [Twitch](providers/twitch.json) | User profile | Account identity only. |
| [Zendesk](providers/zendesk.json) | User profile | Account identity only. |
| [Zoho](providers/zoho.json) | Organizations | Organization membership only. |
| [Zoho Bigin](providers/zoho_bigin.json) | Organizations | Organization membership only. |
| [Zoho Desk](providers/zoho_desk.json) | Departments | No personal support activity. |
| [Zoho Inventory](providers/zoho_inventory.json) | User profile | Account identity only. |
| [Zoho Meeting](providers/zoho_meeting.json) | User profile | Account identity only. |
| [Zoho People](providers/zoho_people.json) | Organizations | Organization membership only. |
| [Zoho Recruit](providers/zoho_recruit.json) | Organizations | Organization membership only. |
| [Zoho SalesIQ](providers/zoho_salesiq.json) | Portals | No owned conversations. |

## Shared operations, marketing and public catalogs (34)

Exclude from the personal collector roadmap under these scopes. Company-wide data, customer records and public listings need a separate purpose and permission review.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [Apaleo](providers/apaleo.json) | Five properties | Hotel inventory gives no stay history. |
| [Dialpad](providers/dialpad.json) | Five audiences | An audience definition gives no personal calls. |
| [Dub](providers/dub.json) | Five links | Shared campaign links lack a personal browsing record. |
| [Google Ads](providers/googleads.json) | Advertising or business accounts | Account inventory gives no personal activity. |
| [Google AdSense](providers/google_adsense.json) | Advertising or business accounts | Account inventory gives no personal activity. |
| [Google Analytics](providers/google_analytics.json) | Advertising or business accounts | Account inventory gives no personal activity. |
| [Google Business Profile](providers/google_business_profile.json) | Advertising or business accounts | Account inventory gives no personal activity. |
| [Google Search Console](providers/google_search_console.json) | Sites | Site ownership gives no browsing history. |
| [Greenhouse](providers/greenhouse.json) | Five jobs | Job openings give no personal applications. |
| [Gumroad](providers/gumroad.json) | Products | Catalog entries give no purchase history. |
| [HubSpot](providers/hubspot.json) | Five contacts | Customer records lack a personal address-book boundary. |
| [Hugging Face](providers/hugging_face.json) | Daily papers | Public recommendations give no reading history. |
| [Kit](providers/kit.json) | Five broadcasts | Campaign inventory gives no personal correspondence. |
| [Mailchimp](providers/mailchimp.json) | Mailing lists | Marketing lists give no personal correspondence. |
| [Meta Ads](providers/metaads.json) | Advertising or business accounts | Account inventory gives no personal activity. |
| [Microsoft Fabric](providers/microsoft_fabric.json) | Workspaces | Analytics assets lack a personal record. |
| [Microsoft Power Bi](providers/microsoft_power_bi.json) | Datasets | Shared dataset listings lack a personal record. |
| [Omnisend](providers/omnisend.json) | Five campaigns | Campaign inventory gives no personal correspondence. |
| [PagerDuty](providers/pagerduty.json) | Five incidents | No responder filter or owner-specific actions. |
| [Pinterest Ads](providers/pinterest_ads.json) | Advertising or business accounts | Account inventory gives no personal activity. |
| [Pipedrive](providers/pipedrive.json) | Sales pipelines | No owner-specific actions. |
| [Productboard](providers/productboard.json) | Portals or hosted companies | Neither identifies personal contributions. |
| [Resend](providers/resend.json) | Five audiences | Recipient groups give no personal correspondence. |
| [Salesforce](providers/salesforce.json) | Applications | Application inventory gives no owner-specific records. |
| [Servicem8](providers/servicem8.json) | Five jobs | No personal assignment boundary or work history. |
| [Shippo](providers/shippo.json) | Carrier accounts | No personal shipments or delivery events. |
| [Ticketmaster](providers/ticketmaster.json) | Five events | Public listings give no purchased tickets. |
| [TikTok Ads](providers/tiktok_ads.json) | Advertising or business accounts | Account inventory gives no personal activity. |
| [Typeform](providers/typeform.json) | Forms | Form definitions give no owner-scoped submissions. |
| [Yandex](providers/yandex.json) | Music genres | Genre catalogs give no listening history. |
| [Zoho Analytics](providers/zoho_analytics.json) | Workspaces | Analytics assets lack a personal record. |
| [Zoho Campaigns](providers/zoho_campaigns.json) | Mailing lists | Marketing lists give no personal correspondence. |
| [Zoho Creator](providers/zoho_creator.json) | Applications | Application inventory gives no owner-specific records. |
| [Zoho Forms](providers/zoho_forms.json) | Forms | Form definitions give no owner-scoped submissions. |

## Account entries without a sample (4)

No request is configured. Retain the identifiers for existing accounts only.

| Service | Configured sample | Decision or missing work |
| --- | --- | --- |
| [Blackbaud](providers/blackbaud.json) | None | No record or read scope to review. |
| [Google Maps](providers/google_maps.json) | None | No record or read scope to review. |
| [Google Slides](providers/googleslides.json) | None | No record or read scope to review. |
| [Zoho Survey](providers/zoho_survey.json) | None | No record or read scope to review. |
