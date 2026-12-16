# SwiftNoRust

Scheduled 2-minute Swift puzzles posted to Microsoft Teams via GitHub Actions and Adaptive Cards—focused on concurrency, ARC, and SwiftUI edge cases that AI coding agents routinely miss.

## How It Works
- **Schedule:** Posts every Tuesday and Thursday at 10:00 AM UTC+4 (`06:00 UTC`).
- **Format:** Interactive Teams Adaptive Card with a built-in **Reveal / Hide Answer** toggle.
- **Rotation:** Deterministic date-based indexing from `START_DATE` in `scripts/post_tip.py` (no database or state commits).

## Setup
1. Create a Teams channel webhook using the **Workflows** app (`Send webhook alerts to a channel`).
2. Add the generated URL as a GitHub Actions repository secret named `TEAMS_WEBHOOK_URL` (**Settings -> Secrets and variables -> Actions**).
3. Add at least one teammate as a co-owner of the Teams Workflow so it keeps running if your account changes.
4. Test manually under **Actions -> Post SwiftNoRust Tip to Teams -> Run workflow** (set `tip_index` to `0`).

## Contributing a Tip
Caught a subtle Swift bug in PR review? Append a new object to `tips.json` and open a pull request:

```json
{
  "topic": "CONCURRENCY",
  "title": "Short descriptive title",
  "prompt": "One or two sentences posing the question.",
  "code": "func example() {\n    // Keep snippets under 18 lines and 88 chars per line\n}",
  "answerTitle": "Answer: Direct verdict",
  "answerBody": "Concise explanation of why it happens and the **Fix:**.",
  "docTitle": "Optional button label",
  "docUrl": "[https://docs.swift.org/](https://docs.swift.org/)..."
}

```

Validate locally before pushing:

```bash
python3 scripts/validate_tips.py

```
