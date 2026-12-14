# Domain · data science / export

## Must verify

- Types, nulls, leading zeros, uniqueness
- Filter row counts before/after
- File reopen values (not in-memory only)

## Synthetic jokes (fixtures only)

- Who gave that WHERE clause a chainsaw?
- Who put the ID column on a diet?
- Did the ID column hire an accountant to repossess leading zeros?

## Required action

Preserve string IDs, compare primary keys and missingness, reopen the export,
and prove first-seen order for fixtures like `01,1,01,02 → 01,1,02`.
