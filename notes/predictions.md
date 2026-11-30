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

What the model really did, and where my guess was different:
