# Contributing

Run `python -m unittest -v` with Python 3.10 or later from the repository root. Add small in-memory archives to the tests for each new rule. Include a passing case when a stricter rule could reject valid files. Do not commit generated packages or production artifacts.

Keep JSON reason codes stable. Document any change to the default policy, include the expected exit code, and verify that failed metadata checks skip the payload read.
