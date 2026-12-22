# Contributing

- Do not commit real exports (`*.zip` is ignored): they may contain company data. Use only test Jobs with synthetic data.
- Every change to the scripts needs a test in `tests/` (`python -m unittest discover tests`).
- If a real export confirms or contradicts an assumption about the native format, update `docs/LIMITS.md` and the guides in `references/`.
- In issues, state: exact Studio version, Java version, components used, export options.
