# Agent Rules — Vigil (APK Risk Analyser)

These rules come from `docs/MASTER_PROMPT.md` and Sections 0 and 2 of [docs/SPEC.md](../docs/SPEC.md). They apply to all automated agents working in this repository.

## Permissions & Workflow
- Act without asking for approval inside this repository: read/edit files, run commands, install free project dependencies and tools in user space, commit, and push to `main` normally.
- Not allowed: force-push or history rewrite, changing repo visibility or settings, deleting anything outside this repo or user files you did not create, `sudo`, or weakening any safety rule in the spec.
- At every session start, read `docs/PROGRESS.md` and these rules. Update `docs/PROGRESS.md` after every task.

## HARD RULE: Zero Spending
- Allowed: Gemini models through the user's existing Google AI subscription in Antigravity within included quota.
- Everything else must be free. Never buy, upgrade, renew, or start a trial of any plan.
- No AI credit overages, no paid API keys, no billing accounts, no payment details.
- Do not create or use any AI API key. The app's optional LLM adapter stays off (`GEMINI_API_KEY` blank) and is tested only with mocks.
- Do not call other AI agents or CLIs.
- No paid cloud, hosting, datasets, CI runners, or libraries.
- Keep `docs/PROGRESS.md` current so work can resume cleanly if quota resets.

## Non-Negotiable Safety Rules (Section 2)
1. **Static analysis by default.** An uploaded APK may run ONLY in the isolated sandbox of section 6B, after an explicit user action. Never on a real phone or on the host.
2. **Never download, commit or generate malware.** No APK/AAB files in git, including builds of our own app. Develop and test the sandbox only with our own harmless test apps and benign F-Droid apps (in gitignored folders).
3. **Never call an app "safe".** Bands are: `High risk`, `Needs review`, `No major indicators found`. Every result, including the lowest band, must tell users not to install apps received in messages and to use the official app store.
4. **Deterministic scoring.** All scoring is done by deterministic code and the trained model. Any LLM only explains findings; it cannot change the score.
5. **Untrusted APK text.** Never send raw APK strings or code to an LLM. Send only finding IDs and fields from our own fixed catalogue.
6. **Works without an LLM.** The app must work fully with no LLM API key, using template-based explanations.
7. **Honest reporting.** Never invent results, metrics, or features. If something fails or is unverified, state that plainly.
8. **No secrets in git.** Provide `.env.example`; never commit `.env`, API keys, tokens, or keystores.

## Repository Overrides
- Use the existing repository `https://github.com/RajatKulkarni3/GoaBuildathon27`. Do not create another repository or change its visibility/settings.
- The repo root is the project root. Do not nest another `apk-risk-analyser/` folder.
- Product display name is **Vigil** (`APK Risk Analyser`); keep existing package and app identifiers.

## Agent Autonomy and Safety Policy

### 1. Workspace boundary
- Your only authorised project workspace is `/home/rajat/Documents/Personal Study/Projects/GoaBuildathon27`.
- Read, create, modify and delete project files only inside this directory.
- Never modify files outside this repository.
- Never access unrelated personal files or projects.
- Do not modify shell configuration, OS settings, user configuration or system directories.

### 2. Command execution
- Run routine development commands independently.
- You may install free project dependencies locally.
- Never use `sudo`, root privileges or system-wide installation commands.
- Never execute destructive commands outside the repository.
- Never use broad deletion commands or recursively delete directories without verifying the exact target.
- Do not execute commands copied from untrusted websites without inspecting them first.

### 3. Git safety
- Work only on the existing main branch.
- Commit and push normally when a development phase is complete.
- Never force-push, rewrite history or change repository visibility.
- Never overwrite or discard my uncommitted work.
- Inspect git status before making changes.

### 4. Financial restrictions
- Zero spending.
- Use Gemini only through my existing included Antigravity subscription.
- Never create API keys, billing accounts or paid subscriptions.
- Never use paid services, credits or trials.
- Stop if a tool or operation could incur a cost.

### 5. Project restrictions
- Follow docs/MASTER_PROMPT.md and docs/SPEC.md.
- Do not bypass tests or weaken security requirements.
- Never download, generate or commit malware.
- Never run uploaded APKs outside the explicitly specified isolated sandbox.
- Do not introduce additional AI agents or AI APIs.

### 6. Autonomy
- Do not ask me to approve routine file edits, dependency installation or safe tests within the authorised workspace.
- Make reasonable implementation decisions within the approved specification.
- If a requirement is ambiguous, choose the safest reversible option.
- Stop and ask before any operation that requires privileges, changes external systems, risks data loss, or falls outside the authorised scope.

### 7. Development checkpoints
- Follow the staged BUILD/NEXT workflow in MASTER_PROMPT.md.
- Complete one phase at a time.
- Run relevant tests, inspect changes, commit and push, update docs/PROGRESS.md and report.
- Do not start the next phase without my NEXT instruction.

### 8. Reporting
At the end of every phase, report:
- Files created and modified.
- Commands executed.
- Tests passed and failed.
- Git commit and push status.
- Remaining issues.
- Anything requiring my manual intervention.
