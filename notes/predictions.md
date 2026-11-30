# Predictions: data/new-signups.csv (Lesson 14.4)

The model checks each field's shape:

- **group** is one of our three names: `enterprise-chro`, `it-compliance`, `mid-market-hr`
- **joined_on** is a real date

Not checked yet (comes with Lesson 14.5): **email** looks like an email,
**consent** is not empty. For now both are plain `str`.

Aimon's guesses, written **before** any code runs. For each row, write
`accepted` or `rejected`, and for a rejected row, the reason (which field).

| # | Row (as Marketing sent it) | My guess | Reason if rejected |
| - | -------------------------- | -------- | ------------------ |
| 1 | `Fatima,Hassan,fatima.hassan@example.com,ENTERPRISE-CHRO,18/09/2026,waitlist form` | rejected | date format is wrong (and group: uppercase is not an exact match) |
| 2 | `Sofia,Martins,,enterprise-chro,09/07/2026,waitlist form` | rejected | date format is wrong |
| 3 | `Nadia,Petrova,nadia.petrova@example.com,MID-MARKET-HR,24/09/2026,waitlist form` | rejected | date format is wrong |
| 4 | `Amara,Diallo,amara.diallo@example.com,IT-COMPLIANCE,13-Oct-26,` | rejected | date format is wrong |
| 5 | `Tom,Becker,tom.becker@example.com,enterprise-chro,22/09/2026,waitlist form` | rejected | date format is wrong |
| 6 | `Priya,Raman,priya.raman@example.com,It-Compliance,2026.09.03,waitlist form` | rejected | date format is wrong |
| 7 | `Ravi,Menon,ravi.menon@example.com,IT COMPLIANCE,"Oct 06, 2026",waitlist form` | rejected | date format is wrong |
| 8 | `Daniel,Okafor,daniel.okafor@example.com,mid-market-hr,05.09.2026,waitlist form` | rejected | date format is wrong |

**How many rows will be accepted?** 0

Aimon's rules: the group must match a name exactly (uppercase is not
an exact match); the date must be in our format, `YYYY-MM-DD`.

## After running (fill in later)

What the model really did, and where my guess was different
(written by Claude at Aimon's request, from `uv run mailroom import data/new-signups.csv`):

| # | Name | Real result | Real reason(s) | Guess right? |
| - | ---- | ----------- | -------------- | ------------ |
| 1 | Fatima Hassan | rejected | group, joined_on | yes |
| 2 | Sofia Martins | rejected | joined_on | yes |
| 3 | Nadia Petrova | rejected | group, joined_on | half: missed group |
| 4 | Amara Diallo | rejected | group, joined_on | half: missed group |
| 5 | Tom Becker | rejected | joined_on | yes |
| 6 | Priya Raman | rejected | group, joined_on | half: missed group |
| 7 | Ravi Menon | rejected | group, joined_on | half: missed group |
| 8 | Daniel Okafor | rejected | joined_on | yes |

**Accepted: 0**, as guessed.

- The date guess was right for all 8: none is `YYYY-MM-DD`.
- The group rule ("uppercase is not an exact match") was right, but it was
  only applied to row 1. Rows 3, 4, 6 and 7 break it too.
- Real problems the model does **not** report yet: row 2 has an empty
  email, row 4 has empty consent (those checks come with Lesson 14.5).
- Row 7 is misread: `"Oct 06, 2026"` has a comma inside quotes, and
  `.split(",")` cuts it in two, so the model sees the date as `"Oct 06`.
  Reading quoted commas needs the `csv` module (not learned yet).
