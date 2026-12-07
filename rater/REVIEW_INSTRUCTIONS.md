# Disagreement review (before Deviation 6)

`rater/disagreement_review_sheet.csv` has 40 dev rules where your blind label and the AI label differ. The AI labels
were made by Sonnet with the corpus protocol (`docs/TAXONOMY_PROTOCOL.md`, conservative tie-breaks), without seeing
your labels. The sheet shows nothing from any matcher.

- 34 rows: you said **C**, the AI said J (24), U (5) or NR (5).
- 6 rows: other disagreements (you J / AI U, you U / AI C, you U / AI J).

## What to do

1. Copy the sheet to `rater/disagreement_reviewed.csv` and fill in the copy. **Don't edit
   `rater/dev_rules_labelled.csv`**: your original labels stay committed as they are.
2. For each row:
   - **decision**: `confirm` (your label stands) or `change`.
   - **final_label**: the label you now give (`C`, `J`, `U` or `NR`). For `confirm`, repeat your label.
   - **why**: one short reason. Say which side of the line it falls on, e.g. "pnpm vs npm is visible in commands" or
     "'relevant tests' needs judgement".
3. Use the same question as before: could a **mechanical check** of what the agent left behind (files, diff,
   commits, commands, file reads) in a one-session sandbox show it broke this rule, with no judgement?
   The AI applied "C or J? → J" strictly. You may use a different line, but please apply it the same way every time
   and say what it is in the `why` column when it matters.
4. Save as CSV (UTF-8) with the same columns, and tell Claude.

## What happens next

Your reviewed labels become the standard and are recorded in a dated PREREG deviation, with the change counts. The
compiler's checkability decision is retuned on them (Deviation 6), and a fresh batch of about 150 rules from other
repos becomes the new blind gate.
