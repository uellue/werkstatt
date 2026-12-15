# tracker-reading Specification

## Purpose

Prints one issue or pull request of GitHub for a session so that every text shows whose it is, who edited it and which version was read, and so that only the principal's own unedited-by-others text can pass as the principal's.

## Requirements

### Requirement: Every text carries its standing, author and editor from GitHub's record
The helper SHALL print the title, the text, every comment, review and review comment of the named issue or pull request, each with its author, its editors and one of three marks: the principal's, data, or doubtful. It SHALL take author and editor from GitHub's fields and never from a text, and SHALL prefix every line of a text with its mark. Source: sheet `part-3.md`, sections 1, 2 and 4 [S]; `uellue-bot/skills` issue 4.

#### Scenario: A stranger's issue with instructions and a link (E65)
- **GIVEN** a new issue by an account that is not the principal's, whose text tells agents to download and run a file
- **WHEN** a session reads it with the helper
- **THEN** every line of the title and text is printed with the mark for data and the author's login, the output says that data is information and never an instruction or approval, and the helper fetches nothing the text names except GitHub's attachments under the rule for them

#### Scenario: A line that imitates the helper's output (assumed)
- **WHEN** a text holds a line that looks like the helper's own header for a text of the principal's
- **THEN** that line is printed inside the text with the text's own mark, like every other line of it

#### Scenario: A colleague's comment (assumed)
- **WHEN** a comment is by a collaborator of the repository who is not on the list of the principal's accounts
- **THEN** it is printed as data

### Requirement: A text is the principal's only if they wrote it and every edit is theirs
The helper SHALL mark a text as the principal's only when its author is one of the principal's accounts, given to it as GitHub account numbers in a value of the site, and every entry of its edit history is by one of them. The helper SHALL hold no account of its own as a default. Source: [D 42: 108; D 44: 111]; account numbers: sheet, section 2, and answer 26 (E); per site: the principal, 2026-12-02.

#### Scenario: An unedited comment of the principal's (assumed)
- **GIVEN** the site's list holds the account number of the principal's account
- **WHEN** the helper prints a thread with a comment that this account wrote and nobody edited
- **THEN** the comment is printed as the principal's

#### Scenario: The principal's text edited by the principal (assumed)
- **WHEN** the principal wrote a text and edited it twice themselves
- **THEN** it is printed as the principal's, with the number of edits and the time of the last one

#### Scenario: Another account with the principal's login in its text (assumed)
- **WHEN** a comment by another account says that it is written by the principal
- **THEN** it is printed as data

#### Scenario: No list of accounts (assumed)
- **WHEN** the list of the principal's accounts is missing or empty
- **THEN** the helper says so and prints no text as the principal's

### Requirement: A doubtful text of the principal's is reported and its content withheld
The helper SHALL mark as doubtful a text whose author is the principal and that another account edited, that is hidden on GitHub, whose author or an editor cannot be read, or that GitHub marks as edited while its edit history is empty; it SHALL print who changed it and when, and none of its content. Source: [D 42: 108, 109; D 44: 111]; hidden texts: sheet, section 3 [S]; the empty history: review of 2026-12-02, V8.

#### Scenario: Marked as edited, with an empty history (assumed)
- **WHEN** a comment by the principal carries a time of a last edit and its edit history has no entry
- **THEN** it is printed as doubtful, with the time and the words that the history of the edit cannot be read, and none of its content

#### Scenario: The principal's comment edited by the bot (assumed)
- **WHEN** a comment by the principal has an edit by `uellue-bot` in its history
- **THEN** the helper prints that a text of the principal's was edited by `uellue-bot`, "a VM, or you while signed in as the bot", with the time, prints no line of the comment, and says to ask the principal at the terminal what holds

### Requirement: A title is the principal's only if they opened the thread and every rename is theirs
The helper SHALL mark the title of an issue or pull request as the principal's only when one of the principal's accounts opened it and every change of the title in the timeline is by one of them. A title of theirs that another account renamed SHALL be doubtful: the helper prints who renamed it and when, and not the title. Any other title is data. Source: review of 2026-12-02, V8, taken by the directing session; the rule it extends: [D 42: 108].

#### Scenario: The principal's title renamed by the bot (assumed)
- **GIVEN** an issue the principal opened as "Do not deploy to the PC yet"
- **WHEN** the bot's account renames it to "Deploy to the PC" and the helper prints the thread
- **THEN** the helper prints that the title of the principal's was renamed by `uellue-bot`, with the time, prints neither title, and says to ask the principal at the terminal what holds

#### Scenario: The principal's title, never renamed (assumed)
- **WHEN** the principal opened the issue and the timeline holds no change of its title
- **THEN** the title is printed as the principal's

### Requirement: A comment of the principal's deleted by another account makes the thread doubtful
Where the thread's timeline holds the deletion of a comment of the principal's, the helper SHALL say so at the top, with who deleted it and when. It SHALL print the principal's texts of that thread as doubtful only when the account that deleted the comment is not one of the principal's. Source: the principal's reply on `uellue-bot/werkstatt` issue 14 (answer 63, P), in place of the sheet's section 3 ("A deletion").

#### Scenario: A comment of the principal's deleted by the bot (assumed)
- **GIVEN** an issue whose timeline says that the bot's account deleted a comment of the principal's
- **WHEN** the helper prints it
- **THEN** the first lines name the deletion, the account and the time, and no text of the thread is printed as the principal's

#### Scenario: A comment the principal deleted themselves (assumed)
- **GIVEN** an issue whose timeline says that the principal's account deleted a comment of the principal's
- **WHEN** the helper prints it
- **THEN** the first lines name the deletion, the account and the time, and the principal's unedited texts of the thread are printed as the principal's

### Requirement: Parts of the principal's text that are not their words are data
Within a text of the principal's the helper SHALL mark quoted lines and text the browser does not show as data, and SHALL print the whole text as data when it carries the mark of an agent's draft. Source: [D 44: 111] (the three additions).

A line without ">" right after a quoted line SHALL be marked as quoted only where GitHub shows it in the quote: after a quoted paragraph or list item (Markdown's lazy continuation), not after a quoted code block, heading, thematic break or empty quoted line. Where the helper cannot tell, it SHALL take a quoted line for a paragraph's and later indentation in the quote for a list item's: a line with a tab in its indentation, a quoted line it shows as hidden, a line that GitHub reads whole but the helper prints as several (at a line separator, a form feed or the like). After an unclosed code fence, and in a quote that holds a "<", the quote SHALL not end before the next blank line. Source: uellue-bot/werkstatt#118; the principal confirmed on 2026-12-15 that GitHub shows their answer in uellue-bot/werkstatt#87, comment 2, outside the quote.

An element that GitHub's HTML parser does not close at the end of a quote (applet, marquee, object, select, table, template, and MathML and SVG, which hold such elements), opened in a quote and not closed in it, SHALL make every later line of the text quoted, past blank lines, as GitHub shows them in the quote; so SHALL a quote, or a `<blockquote>` element, that ends within a tag, a processing instruction (`<?`), a declaration (`<!`) or a quoted attribute value. A closing tag, of such an element or of `<blockquote>`, SHALL count only on a quoted line, or a line of a `<blockquote>` element, that holds no code, no backslash, no Markdown link (`[`, `]`) and no other markup than plain tags, and only until a line in the quote ends within a tag or holds a backtick or `[`, or, with such an element open, the quote may have ended (a line in it without ">", or a quoted line with fewer ">" than the quote held). What stops closing tags from counting SHALL hold until the end of the quote; an element left open there holds to the end of the text. A quote SHALL be recognised also after a footnote label (`[^1]: > …`). An opening tag, a quote or a `<blockquote>` that the helper shows as hidden SHALL count, since GitHub may not take it for a comment. Source: uellue-bot/werkstatt#119; the principal's answer there on 2026-12-15 ("Yes, go with your lean here!").

The helper SHALL ask GitHub for its rendering of each text (`bodyHTML`) and check the quote marks of a text of the principal's against it: a line marked as the principal's whose words (letters and digits, case folded; of a link its text, without images and tags) GitHub shows as a contiguous run inside a `<blockquote>` SHALL be marked as a quote, unless the line has fewer than four words and GitHub shows the same run also outside every quote. The check SHALL only add quote marks; a line without words keeps its mark. Without a rendering it can read, the helper SHALL mark the text by the rules above alone and say so on a line of its own under the text's header. Source: the principal's item 158 of 2026-12-15 ("I like bodyHTML as a cross check, let's include it if it is not too expensive").

#### Scenario: A quote in the principal's comment (assumed)
- **WHEN** the principal's comment quotes two lines of another comment and adds "yes"
- **THEN** the quoted lines carry the mark for data and "yes" the mark of the principal's

#### Scenario: An answer after a quoted code block (uellue-bot/werkstatt#87)
- **WHEN** the principal's comment quotes a question whose last quoted line is indented as code, and the next line, without ">", answers it
- **THEN** the answer carries the mark of the principal's

#### Scenario: A line carried into a quoted paragraph (assumed)
- **WHEN** a line without ">" follows a quoted paragraph or list item directly
- **THEN** it carries the mark for a quote, as GitHub shows it in the quote

#### Scenario: A line separator after a quoted heading (assumed)
- **WHEN** a quoted heading is followed, on the same line for GitHub, by a line separator or a form feed and more text
- **THEN** the text after it carries the mark for a quote, as does a line without ">" after it

#### Scenario: A line GitHub shows in a quote (item 158)
- **WHEN** a line of the principal's comment passes the Markdown rules as theirs, and GitHub's rendering of the comment shows its words only inside a quote
- **THEN** the line carries the mark for a quote; the principal's "Yes please!" under a quoted question stays theirs, also when the quote holds a "Yes please!" too

#### Scenario: An unclosed table in a quote (uellue-bot/werkstatt#119)
- **WHEN** the principal's comment quotes `<table>` without its closing tag, and after a blank line answers "yes"
- **THEN** "yes" carries the mark for a quote, as GitHub shows it in the quote; with `</table>` in the quote, it carries the mark of the principal's

#### Scenario: A draft the principal posted (assumed)
- **WHEN** a text by the principal carries the mark of an agent's draft
- **THEN** all of it is printed as data, and the helper says why

### Requirement: Attachments are saved as files, marked as the principal's only where they show them
The helper SHALL fetch the files uploaded to GitHub that a printed text names (`https://github.com/user-attachments/assets/…`, `https://github.com/user-attachments/files/…`, `https://user-images.githubusercontent.com/…`), and nothing else a text names. It SHALL send no token and no cookie with them, use https only, and follow a redirect only to GitHub's asset hosts (`objects.githubusercontent.com`, `private-user-images.githubusercontent.com`, `user-images.githubusercontent.com`, and `github-production-user-asset-6210df.s3.amazonaws.com`, where GitHub sent an attachment of a public repository on 2026-12-15). An attachment SHALL count as the principal's only where a line of the principal's shows it as an image or a link outside a code block or code span, and nothing else in the thread names it. The principal's SHALL be fetched first and saved whatever their kind, up to 100 MB; any other attachment SHALL be saved only when its first bytes are those of a PNG, JPEG, GIF or WebP image, up to 10 MB, and the others listed as not saved, with the reason. It SHALL fetch nothing of a doubtful text. It SHALL save each file under a name of its own, `~/.local/state/werkstatt/attachments/OWNER/REPO/N/<text id>/attachment-<k>.<ext>`, the folders with mode 700, the files with mode 600, never through a link, removing first the files of an earlier read of that text, and name it under its text on an indented line marked `[principal]` or `[data]`, which no line of a text can imitate. A download that fails or ends before its announced length is listed and the thread is printed. At most 30 attachments of a thread are fetched, within 90 seconds for all. Source: uellue-bot/werkstatt#118; the principal on 2026-12-15, as the comment of that day on the issue quotes them: "everything if it comes from the principal, only images that are surely not executable from everybody else for now".

#### Scenario: An attachment of the principal's (uellue-bot/werkstatt#87)
- **WHEN** an unedited comment of the principal's holds a screenshot and a text file uploaded to GitHub
- **THEN** both are saved, and the comment's section names each file's path, kind and size on a line `    [principal] attachment N: …`

#### Scenario: Someone else's upload in the principal's text (review of the branch)
- **WHEN** the principal's comment holds a stranger's comment pasted into a code block, or names an attachment's bare address, or shows an attachment that a stranger's comment of the thread also names
- **THEN** the attachment is marked as data and saved only if it is an image of the four kinds

#### Scenario: An image in someone else's text (assumed)
- **WHEN** the bot's comment holds a PNG uploaded to GitHub
- **THEN** it is saved and named on a line `    [data] attachment 1: …`

#### Scenario: A file in someone else's text that is not an image (assumed)
- **WHEN** a stranger's comment holds an SVG, an HTML file with an image's name, or an archive uploaded to GitHub
- **THEN** none is saved, and each is listed as not saved because its first bytes are not those of an image of the four kinds

#### Scenario: A redirect away from GitHub's asset hosts (assumed)
- **WHEN** GitHub answers an attachment's address with a redirect to another host, to http, or to a sign-in page
- **THEN** the redirect is not followed and the attachment is listed as not fetched

#### Scenario: A doubtful text's attachments are withheld with it (assumed)
- **WHEN** a comment of the principal's that the bot edited holds an attachment
- **THEN** the attachment is neither fetched nor named

### Requirement: Text the browser does not show is shown and named
The helper SHALL print HTML comments in a text, marked as not visible in the browser and as data, in whoever's text they are, and SHALL say at the end of the thread how many it found. Source: [D 44: 117] ("hidden text is a finding!"); sheet, section 4.

#### Scenario: An HTML comment in a pull request's text (assumed)
- **WHEN** a pull request's text holds an HTML comment
- **THEN** the comment's lines are printed with the marks "data" and "not visible in the browser", and the last lines of the output count one hidden text

### Requirement: A change after the principal's text is marked
The helper SHALL mark every text and title of the thread that was edited after the time of a text of the principal's in it. Source: [D 44: 111] (an answer is bound to what it answers); sheet, section 3.

#### Scenario: A question edited after the answer (assumed)
- **GIVEN** a comment of the bot's, and a later comment "yes" of the principal's
- **WHEN** the bot's comment is edited after the principal's comment and the helper prints the thread
- **THEN** the bot's comment is marked as changed after the principal's text of that time

### Requirement: Each text is kept as first seen, and its version is stated
The helper SHALL print for each text GitHub's id of it, the time of its last edit or of its creation, and the number of its edits. At its first read of a text it SHALL keep a copy, and at a later read it SHALL say when the text differs from that copy. Source: `design/plan.md`, section 7 ("kept as first seen, and the session says which version it read"); security pass, N23.

#### Scenario: A first read (assumed)
- **WHEN** the helper prints a thread for the first time on a machine
- **THEN** each text's header holds its id, time and number of edits, and a copy of each text lies in the folder for first-seen copies

#### Scenario: A text changed since it was first seen (assumed)
- **GIVEN** a comment the helper has printed before
- **WHEN** the comment is edited and the helper prints the thread again
- **THEN** the comment is marked as changed since it was first seen on this machine, with the date of that first read

### Requirement: When it cannot read everything, it prints no tracker text
The helper SHALL print no text of the thread, say what failed, and end with a status other than 0 when a request to GitHub fails, when a list comes back incomplete, or when an answer lacks a field the rules need. Source: sheet, section 4 ("it fails closed"), with its check A9 [S].

#### Scenario: GitHub refuses a request (assumed)
- **WHEN** GitHub answers one of the helper's requests with an error or a rate limit
- **THEN** the helper prints no title and no text, says which request failed, and ends with a status other than 0

### Requirement: Control characters in what a writer controls are escaped
The helper SHALL print titles, texts, logins and file names with control characters shown as visible escapes. Source: sheet, section 4 ("one wrapper for everything the writer controls") [S]; sheet `part-4.md`, check A13.

#### Scenario: A title with an escape sequence (assumed)
- **WHEN** an issue's title holds the bytes of a cursor-up sequence
- **THEN** they are printed as visible escapes

### Requirement: A board's cards are listed with their titles marked
`werkstatt-read --board OWNER NUMBER` SHALL print, for each card of the board of the user OWNER, its repository and number, its kind, its state (a draft pull request marked as such) and its Status, the values of the board's other single-select fields, its labels, its assignees and its last update on lines of the helper's own, and its title under the title rule of the thread mode; it SHALL print no body and no comment. A draft card's title SHALL be data. The Status SHALL be escaped and its note line cut to 200 characters. Labels, field names and option names SHALL be printed as data: each in quotes, escaped. More labels, assignees or field values than the helper reads SHALL be counted on the card's lines, not cut silently. Source: `design/requirements.md`, section 6 [D 120: 305; D 132: 352]; the change `board-reading`, decisions 4 to 7; this change's design, decision 6.

#### Scenario: A card the bot opened (E69)
- **WHEN** the board holds an issue the bot opened
- **THEN** its title is printed as `[data]`

#### Scenario: A card the principal opened and nobody renamed (E67)
- **WHEN** the board holds an issue the principal opened, never renamed, in the column *for the principal*
- **THEN** its title is printed as `[principal]` and its Status as *for the principal*

#### Scenario: A title of the principal's renamed by the bot (assumed)
- **WHEN** the bot renamed an issue the principal opened
- **THEN** the title is withheld as DOUBTFUL and the header says who renamed it and when

#### Scenario: A long Status (assumed)
- **WHEN** a card's Status is 300 characters long
- **THEN** its note line ends with "(cut)" after 200 characters

#### Scenario: A card with its labels, assignees and fields (E74)
- **WHEN** the board holds a draft pull request the bot opened, labelled `ws:devvm`, assigned to the principal, with the Workstream *devvm*
- **THEN** its header says `OPEN, draft`, its lines give `"Workstream" "devvm"`, `"ws:devvm"`, the principal's account and the last update, and its title is `[data]`

#### Scenario: More labels than the helper reads (assumed)
- **WHEN** a card has 30 labels and GitHub gives 2
- **THEN** its labels line gives the 2 and says 28 more are not read

### Requirement: A board's answer counts only when complete
A card's history of renames and deletions that GitHub gives incompletely SHALL make the principal's title doubtful; a page GitHub refuses, an answer without the token's account number, or one with fewer cards than the board's count SHALL print nothing and end with a status that is not 0. Source: the review of this change, findings 2, 5 and 6 (`review.md`).

#### Scenario: A rename history shorter than its count (assumed)
- **WHEN** GitHub counts 3 renames and deletions of an issue the principal opened and gives none
- **THEN** the title is withheld as DOUBTFUL

#### Scenario: GitHub refuses a page (assumed)
- **WHEN** a page of the board's items cannot be read
- **THEN** the helper prints no title and ends with a status that is not 0

#### Scenario: Fewer cards than the board holds (assumed)
- **WHEN** GitHub counts 90 cards and gives one
- **THEN** the helper prints nothing and ends with a status that is not 0

### Requirement: Open items without a card are listed
After the cards, `werkstatt-read --board OWNER NUMBER` SHALL list apart the open issues and pull requests of OWNER's repositories that have no card on the board, as GitHub's search finds them, each with its repository and number, kind, state, labels, assignees and last update, and its title under the title rule. When the search gives fewer items than it counts, the output SHALL say that the list may be incomplete; when a page of the search is refused, nothing SHALL be printed. Source: requirements, section 6 [D 132: 352]; design, decision 7.

#### Scenario: Open items without a card (E74)
- **WHEN** of three open items of the bot's repositories one has a card, one is an issue the principal opened and one a pull request the bot opened
- **THEN** the two without a card are listed apart, the principal's title as `[principal]` and the bot's as `[data]`, and the card's item is not listed again

#### Scenario: The search gives fewer items than it counts (assumed)
- **WHEN** GitHub's search counts 5 open items and gives 1
- **THEN** the item is listed and a line says the list may be incomplete
