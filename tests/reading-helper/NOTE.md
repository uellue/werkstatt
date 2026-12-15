# Test data of the reading helper

GitHub's answers that `tests/test_reading_helper.py` plays back to `werkstatt-read`.

**Real**, recorded on 2026-12-03 with `record.py` in this folder (the helper's own requests, through `gh` with the build machine's read access; nothing was written on GitHub). The account numbers in them are GitHub's, used as data; each test passes its own list of the principal's accounts.

| File | Thread | What it holds |
|---|---|---|
| `werkstatt-4.json` | `uellue-bot/werkstatt` issue 4 | the principal's text, edited once by the principal; a comment of the bot's, edited by the bot |
| `werkstatt-5.json` | `uellue-bot/werkstatt` issue 5 | a comment of the principal's deleted by the bot (the timeline's `CommentDeletedEvent`) |
| `werkstatt-12.json` | `uellue-bot/werkstatt` issue 12 | comments of both accounts; one of the bot's edited |
| `werkstatt-16.json` | `uellue-bot/werkstatt` issue 16 | two unedited comments of the principal's; the issue the VM's session reads |
| `werkstatt-19.json` | `uellue-bot/werkstatt` issue 19 | the principal's replies that quote the bot's text, each edited once by the principal |
| `skills-pr-2.json` | `uellue-bot/skills` pull request 2 | an HTML comment in the pull request's text; nine reviews of both accounts with sixteen review comments |

Re-record one with `python3 -I tests/reading-helper/record.py OWNER/REPO NUMBER tests/reading-helper/FILE.json`.

The recordings predate the field `bodyHTML` (GitHub's rendering, asked for since 2026-12-15): played back, they test the helper without a rendering, which then marks quotes by the Markdown rules alone and says so. The cross-check against a rendering is tested with built answers (class `CrossCheck`).

**Built**: every other case is made in the test file by the functions of its section "Built answers" (`text`, `thread`, `renamed`, `deleted`, `answer`), in the form of the real answers: a deletion by the principal's own account, the principal's comment edited by the bot, a hidden (minimized) comment, a missing author, a title of the principal's renamed by the bot, a text marked as edited with an empty history, a draft mark, a quote, a question edited after an answer, an incomplete page, further pages, an error. No live case exists of another account editing the principal's text.

**Attachments** are never downloaded in a test: `Reading.http_get` in the test file answers from a table of addresses (404 for any other), in place of the helper's `http_get`. The redirect of a public repository's attachment to `github-production-user-asset-6210df.s3.amazonaws.com` was seen on 2026-12-15 with `curl -sS -o /dev/null -D -` on an attachment named in a public README (uellue-bot/werkstatt#118).
