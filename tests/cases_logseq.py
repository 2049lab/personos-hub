"""Synthetic local Logseq file graph for the installed ZIP worker contract."""


def cases():
    return {
        "logseq": dict(
            job=dict(account="local"),
            directory={
                "logseq/config.edn": b"{:journals-directory \"journals\"}",
                "journals/2026_05_03.md": b"- TODO Check seedlings\n- DONE Harvest radishes\n",
                "pages/Orchard.org": b"* NOW Plant apple trees\n** WAIT Order mulch\n",
                "pages/Diary.md": b"public:: false\n- Excluded text",
                "assets/Attachment.md": b"- Excluded attachment",
            },
            expected=["Journal · 2026-05-03", "Check seedlings", "DONE 1", "Page · Orchard",
                      "Plant apple trees", "WAIT 1"],
        ),
    }
