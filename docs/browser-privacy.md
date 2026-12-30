<a name="personos-浏览器扩展隐私政策"></a>

# Chrome extension privacy policy

PersonOS · Chrome extension 0.5.2–0.5.3 · Updated December 30, 2026

This policy covers the official PersonOS Chrome extension, its local connector and optional clip sync. Other PersonOS modules and third-party modifications are outside its scope.

The extension uses Chrome Native Messaging to send clips to the authorized connector on your Mac. It saves clips locally first. You can clip without signing in to PersonOS or pairing a device. These versions do not read Chrome browsing history or log ordinary site visits.

## Previews and manual clips

Click the toolbar icon to preview a page you’ve allowed the extension to read. The side panel may refresh the preview when you switch tabs or a page loads. Even if you select a passage, the preview may read the full article. Manual clips require your confirmation.

- A clip can include the title, text, author, publication date, images, links, notes, tags and source URL. The extension removes URL fragments and most query parameters. Paths and content IDs may remain.
- A selection includes a little surrounding text to help locate it later. Screenshots capture the visible part of the tab. Check for sensitive information before saving.
- A video clip can include the playback position and current captions. The extension does not download media streams. A conversation clip can include loaded messages, their order and each participant’s role.

Previews may fetch images over HTTPS before you save. The image host sees the image URL and your IP address. Requests omit credentials and the referring page and reject redirects.

By default, the extension tries to save images offline with manual clips. It requests temporary site access as needed and attempts to release unused permissions afterward. Turning off **More → Save images offline** does not stop preview requests.

## Automatic saving

Both options are off by default. Manage them separately under **More → Automatic saving**.

- **Conversations.** Approve ChatGPT, Claude or Gemini separately. The extension watches the active conversation for changes. When updates stop, it checks the saved version and tries to save the title, URL and loaded messages. Messages that haven’t loaded may be missing.
- **New bookmarks.** The extension saves only the title and cleaned URL of each new web bookmark. It never scans existing bookmarks or opens bookmarked pages.

## Local storage and access

Chrome stores your settings and a log of the last 40 save attempts locally. They stay there until changed, overwritten or removed with the extension. The log records the time, type, outcome and chat service when applicable. It excludes titles, URLs and content. Restarting Chrome clears the hashes and IDs used to detect duplicates. If a local save fails, the extension does not keep the content for retry.

The connector logs access. With permission, the side panel can search up to 50 recent clips, show details and open originals. Upgrades preserve older records, including previously saved visits that may still appear in the panel.

Authorized apps and devices can read records within their library permissions. Locking the app protects the interface. Programs with file access may still read the library.

## Optional personal host sync

PersonOS Node sends eligible manual clips in the background only after you pair a host, allow it to receive clips and enable clip sync. By default, sync includes only new manual clips. You can choose to include earlier clips. Saving works offline and Node retries when the connection returns.

Sync can include titles, URLs, content, notes, tags and archived attachments from Chrome and Dia clips in the same library. It excludes automatically saved conversations and new bookmarks. You can turn sync off on the sending Mac or revoke permission on the host. Read access is separate.

## Permissions and deletion

Revoke permissions in Chrome or pause connector access on the Mac under **Authorization → Access permissions → Browser extension**. You can still preview authorized pages while access is paused.

Removing the extension clears its local storage. Disabling or removing it leaves saved clips in your Mac library. To delete them, choose **Record actions → Delete** on the Mac.

Deleting local records or disabling sync cannot recall shared or exported copies. Delete copies separately on each current or previously paired host. Backups, other devices and older attachments may need separate cleanup.

## Limited Use and contact

The extension complies with the Limited Use requirements of the [Chrome Web Store User Data Policy](https://developer.chrome.com/docs/webstore/program-policies/policies). Chrome user data is used only for clipping, retrieval and authorized sync. It is never sold, used for advertising, credit assessment or lending decisions, or provided to developers for human review.

Ask general questions in [PersonOS Hub Issues](https://github.com/2049lab/personos-hub/issues). Report privacy or security concerns [privately](https://github.com/2049lab/personos-hub/security/policy). Keep clips, screenshots, credentials and logs private.
