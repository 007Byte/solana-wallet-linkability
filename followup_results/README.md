# Follow-up results (branch `explore/h1-followups`)

Result files and the log (`followup_log.csv`) of the exploratory follow-up tests. Exploratory, development window. Rules: `docs/followups/SECOND_SESSION_BRIEF.md`; records: `docs/followups/FOLLOWUP_REGISTER.md`.

| File | Record | What | Status |
|---|---|---|---|
| `followup_log.csv` | all | one row per logged follow-up test (parameters and aggregates, no addresses); row count = multiplicity denominator | 160 rows after F-03 (F-01 104, F-02 37, F-03 19) |
| `followup_group_recurrence.md` | F-01 | group-level recurrence on dev: reproduction gate, deciding variant, sensitivity checks, grid, group counts | exploratory, verified by `scripts/verify_followup_group_recurrence.py` |
| `followup_followers.md` | F-02 | repeat followers (mirror of H1) on dev: reproduction gate, deciding cell, 1-hour horizon, grid, follower-crowd balance | exploratory, verified by `scripts/verify_followup_followers.py` |
| `followup_turnover.md` | F-03 | crowd turnover among earlier buyers on dev: first-time and <= 2 prior-token shares, burn-in, time-adjusted residual, H1 with turnover covariates | exploratory, verified by `scripts/verify_followup_turnover.py` |
