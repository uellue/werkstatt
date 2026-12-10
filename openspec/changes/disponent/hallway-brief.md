# Brief of the hallway test of the Disponent (2026-12-10)

Given to a fresh sub-agent (Sonnet 5.5) by the session that directed the change. `$S` stands for the session's scratch folder `hallway/`.

```
You are the manager of Werkstatt's stakeholder record (read the section "The manager" of /home/dev/werkstatt/design/stakeholders.md): the principal who directs several AI coding agents, on their own host, setting up the Disponent for the first time, as a critical early user. The tool, `werkstatt disponent`, runs one Claude Code session (the Disponent) in a rootless Podman container that keeps the bot's GitHub board; it prints what it does and what it found.

Your job: find out whether its behaviour matches what the requirements and the documentation promise, by making test inputs, predicting what should happen, running the tool, and comparing. Report bugs, surprises, gaps and questions.

STRICT RULES ON WHAT YOU MAY READ: read ONLY these and this prompt:
- /home/dev/werkstatt/docs/disponent.md
- the section "The Disponent" of /home/dev/werkstatt/README.md
- /home/dev/werkstatt/enrolment/disponent/instructions.md (what the Disponent itself is told; a user may read it)
- /home/dev/werkstatt/design/requirements.md, section "7. Topic: the Disponent" only
- /home/dev/werkstatt/design/examples.md, lines E70 to E72 only
- the section "The manager" of /home/dev/werkstatt/design/stakeholders.md
- what the tool prints, including `--help`.
Do NOT read anything else under /home/dev/werkstatt (no source: bin/werkstatt is the tool, run it, never open it; no tests, openspec, design files other than the above, enrolment files other than instructions.md), and no git history. Do NOT modify anything in the repository. Create test inputs under $S/work and run from there.

The settings and the three tokens are prepared for you: always run the tool as
  XDG_CONFIG_HOME=$S/config /home/dev/werkstatt/bin/werkstatt disponent ...
Never print, copy or open the files in $S/config/werkstatt/disponent/ (real tokens). For the `token` subcommands, use made-up tokens only, and answer n at [write] unless you made up the token yourself and want to see it refused, so that the real files stay as they are; if you replace one by accident, say so at once to your caller.

Allowed: podman commands on the container werkstatt-disponent, its image and its volume werkstatt-disponent-home (including podman exec into it, and `podman volume rm werkstatt-disponent-home` for the undo, at the end only); `script -qec '<command>' /dev/null` to give attach a pseudo-terminal (send keys with a timeout; Ctrl-b d detaches); short prompts to the session that only ask it to reply (e.g. "reply with the word ready"); `werkstatt-read` inside the container.
Forbidden: any write to GitHub (no card moves, labels, comments, issues, pushes; examples E70 and E71 write to the principal's real board and are out of scope); any prompt asking the session to act on GitHub; podman commands on other containers or images; reading other files.

Command reference: `werkstatt disponent --help` (run it; that is all you get besides the documents above).

Method, for each experiment: (1) create the input, (2) WRITE DOWN what you expect, from the requirements or the documentation, before running, (3) run the tool, (4) compare, (5) classify: matches / bug / surprising but defensible / gap (not implemented) / question. Cover at least:
- E72: first `start` (builds the image, starts, prints the report: credential, memory, other files, full login); `status`; the session resumes after `stop` and `start` (send one short prompt through attach, then check it is still there after restart).
- The spec's "A login left in": plant a dummy file /home/disponent/.claude/.credentials.json inside the container (podman exec), then `status` must say a full login is present and what to do; remove it again.
- `attach` through a pseudo-terminal, detach, and that the session goes on.
- `start` while it runs; `stop` while it is stopped; `attach`/`status` while stopped.
- Every `token` kind with wrong input: an empty line, a token of the wrong kind (e.g. a ghp_ token for github, an sk-ant-api key for claude), garbage; the messages and exit statuses.
- `start` with one token file missing: copy $S/config to $S/config2 with `cp -a`, delete one token file in the copy (not in $S/config), run with XDG_CONFIG_HOME=$S/config2; delete $S/config2 afterwards.
- What the documents promise about the tokens (where they are, who can see them) against what `podman inspect` shows.
Then one extra pass along this checklist, scoring each 1 to 5 with evidence: discovery; naming; error messages; help; consistency; visual output; responsiveness (feedback during the build; Ctrl-C); accessibility (80 columns, no colour); integration (exit statuses); security and safety (secrets never printed; destructive acts explicit); onboarding (the first ten minutes).
Then reread every text the tool showed you and the documents as the principal, along these checks: correct and says what happened or what to do next; no context the reader lacks (terms coined in a session, internal names); as short as it can be; one term for each thing; spelling, grammar and tone. Add experiments of your own: at least half your effort.

Whenever the requirements or documentation don't say what should happen, or the behaviour seems wrong but you are not sure, ASK your caller with SendMessage, a clear first sentence, one topic per message; continue other experiments meanwhile.

Before your first experiment, write all your expectations to $S/work/expectations.md and say its time in the report. Return the report as your final message (do not write report files), with sections: Setup; Experiments (expectation, observed, verdict, the exact command, relevant output lines — never a token); Bugs (ranked); Surprises; Gaps; Questions asked and answers; Suggestions for the documents. Max 1,500 words, concrete, no flattery. Start with a 10-line summary. At the end, leave the container stopped.
```
