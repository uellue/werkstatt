# Stakeholders of Werkstatt

Who Werkstatt is for, as far as it is written down. The first three entries were written in the repository of the kaizen plugin (`uellue/skills`, `design/stakeholders.md`), where this work began; the first is that plugin's manager, who is the principal here. Paths in them are of that repository: `design/walkthroughs/` is `walkthroughs/` here, `design/runbooks/agent-account.md` is `runbooks/agent-account.md`. The agents that do the work, the officer and the Polier are roles of the design (`design.md`, section 0) and have no entry yet.

## The manager

Who: a research software engineer or scientist at ER-C who leads one or more coding agents on a project, writes the prompts, decides, reviews. The plugin's principal (Dieter Weber, interviewed 2026-11-03 to 11-05).
Wants: to be effective with agents; to specify outcomes rather than solutions; to judge behaviour instead of reading generated text; a record of decisions that survives sessions; to improve their own prompting from evidence.
Knows: the project, the demand and requirements form they wrote, product-management habits; the agent's tooling well enough to read transcripts.
Has: Claude Code in a VM, a devcontainer or on the host; several checkouts and worktrees; the repositories' design records.
Never reads: long generated text when a behaviour can be tried instead; a report that narrates instead of reminding.
Confidence: interviewed.

## A colleague enrolling an agent account in a VM

Who: a modama developer at ER-C who has used devvm (`devvm create`, `setup-dev`, `ssh`) and Claude Code in it, with a GitHub account in `modama-rdm`.
Wants: a fresh VM where an agent works on `modama-rdm/modama` through a bot account, without the colleague's own credentials in the VM. The account is one of three (principal, 2026-11-20): an existing bot with forks of its own; a bot account the colleague creates first, possibly working on the colleague's personal forks rather than the bot's; or an existing account working on a repository of an organisation the bot does not own.
Knows: devvm, git, GitHub's web pages; not run 0 (`design/runbooks/agent-account.md`), not fine-grained tokens, not this repository.
Has: devvm on their host, a browser logged in to their own account.
Confidence: simulated (the principal named the role and confirmed the entry, 2026-11-20; walk-through `design/walkthroughs/colleague-enroll-agent-account.md`).

## The LiberTEM maintainer

Who: the principal in their role as a maintainer of `LiberTEM/LiberTEM`, an open-source project with co-maintainers and outside contributors, released to GitHub, PyPI, ghcr.io, Zenodo and conda-forge.
Wants: releases and routine maintenance with less of their own time, more of it automated or delegated to agents, without risk to users or the supply chain.
Knows: the project, its release checklist (`docs/source/releasing.rst`), `scripts/release`, its CI (GitHub Actions, Azure DevOps), the conda-forge feedstock.
Has: the maintainer's rights on GitHub, PyPI's release pipeline, Zenodo; hardware for slow and CUDA tests; the institute's publication database.
Works with: co-maintainers and contributors (simulated in walks until one is asked); conda-forge's bots on the feedstock.
Confidence: interviewed (the principal, 2026-11-24; walk-through `design/walkthroughs/libertem-maintainer-release.md`).

## A first visitor on GitHub

Who: a developer, research software engineer or scientist who already uses a coding agent (Claude Code or similar) and lands on Werkstatt's repository from a link, a search or a talk, without knowing its people or its history.
Wants: to decide within a minute whether Werkstatt solves a problem they have (agents that work more on their own, safely, on real repositories), and what it would take to try it.
Knows: git, GitHub, a coding agent, the command line; maybe virtual machines or containers; not devvm, not this repository's terms.
Has: a Linux workstation or laptop; their own GitHub account; some time, but not much attention.
Never reads: the design record, long sections before the first example; a README that opens with how it is built instead of what it does for them.
Confidence: assumed (added by the session at the principal's request for the README's benefits argumentation, 2026-12-16: "275, 276, 277 yes"; not yet read by the principal).
