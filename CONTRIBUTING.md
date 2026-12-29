# Contributing

Thanks for helping. Vega is a single-file front end (`VEGA.html`) plus a small stdlib-only Python launcher (`start_vega.py`) and a CAD runner (`cad_runner.py`).

## Ground rules

- **Privacy first.** No telemetry, analytics, tracking or new outside services without a clear reason, a line in `docs/PRIVACY.md` and `docs/THIRD_PARTY_NOTICES.md`, and an opt-in if the service is unofficial.
- **Never commit secrets or personal data.** No API keys, no `data/` folder, no `vega_state.json`, no screenshots showing keys or private chats.
- **Be honest in the UI.** Never show an unavailable integration as working, and never present an AI image as a photo.
- **Licences.** Only add code you may license under MIT or that has a compatible licence, keep attribution, and list new dependencies in `docs/THIRD_PARTY_NOTICES.md`.
- By submitting a contribution you agree it is licensed under the MIT Licence of this project.

## Running the tests

```
python -m unittest tests.test_cad_runner tests.test_launcher
```

The browser flow tests in `tests/flow*.py` need Playwright and Chromium (`pip install playwright && playwright install chromium`).

## Pull requests

Keep changes small and focused, describe what you tested, and update the docs when behaviour changes.
