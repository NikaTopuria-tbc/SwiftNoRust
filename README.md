# SwiftNoRust

Scheduled 2-minute Swift puzzles posted to Microsoft Teams via GitHub Actions and Adaptive Cards. They cover Swift, ARC, concurrency, SwiftUI, UIKit, Foundation, and more.

## How It Works
- **Schedule:** Posts every Tuesday and Thursday at 10:00 AM UTC+4 (`06:00 UTC`).
- **Format:** Interactive Teams Adaptive Card with a built-in **Reveal / Hide Answer** toggle.
- **Rotation:** Deterministic date-based indexing from `START_DATE` in `scripts/post_tip.py`, using the Tbilisi (`Asia/Tbilisi`, UTC+4) calendar date (no database or state commits).

## Curriculum
The first year has 105 slots: the launch card on December 17, 2026, and 104 Tuesday/Thursday cards through December 16, 2027. The launch card stays at index `0`; the rest progress through **Beginner+** (practical framework gotchas), **Intermediate** (lifecycle, cancellation, and data flow), and **Advanced** (isolation, ownership, and identity). Frameworks are mixed throughout.

## Setup
1. Create a Teams channel webhook using the **Workflows** app (`Send webhook alerts to a channel`).
2. Add the generated URL as a GitHub Actions repository secret named `TEAMS_WEBHOOK_URL` (**Settings -> Secrets and variables -> Actions**).
3. Add at least one teammate as a co-owner of the Teams Workflow so it keeps running if your account changes.
4. Test manually under **Actions -> Post SwiftNoRust Tip to Teams -> Run workflow** (set `tip_index` to `0`).

## Contributing a Tip
Caught a subtle Swift bug in PR review? Append a new object to `tips.json` and open a pull request. Pick one of `Beginner+`, `Intermediate`, or `Advanced`. Keep snippets short (they may omit setup), ask one question with a concrete outcome, and explain why it happens and how to fix it. Link to primary documentation when available. Avoid reordering tips that have already aired: the array position determines the posting date.

```json
{
  "topic": "CONCURRENCY",
  "difficulty": "Intermediate",
  "title": "Short descriptive title",
  "prompt": "One or two sentences posing the question.",
  "code": "func example() {\n    // Keep snippets under 18 lines and 88 chars per line\n}",
  "answerTitle": "Answer: Direct verdict",
  "answerBody": "Concise explanation of why it happens and the **Fix:**.",
  "docTitle": "Optional button label",
  "docUrl": "https://docs.swift.org/swift-book/documentation/the-swift-programming-language/concurrency/"
}

```

Validate locally before pushing:

```bash
python3 scripts/validate_tips.py

```
