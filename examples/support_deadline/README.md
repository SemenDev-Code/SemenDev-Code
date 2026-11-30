# Support deadline

Calculate when a ticket's response time runs out. This example follows one office's local calendar, Monday to Friday from 09:00 to 17:00, with an optional list of holidays.

```sh
python -m examples.support_deadline.deadline 2026-06-12T16:30 90 --holiday 2026-06-15
```

This prints `2026-06-16T10:00:00`. Thirty minutes count on Friday, Monday is a holiday and the remaining hour starts Tuesday at 09:00. The input is local office time without an offset.
