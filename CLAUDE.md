# harfiyen — project rules

Turkish diacritics restoration tool ("cok guzel" -> "çok güzel"). Public name: harfiyen. Folder name may differ; never rely on it.
Hand-off notes, measurements and open items: NOTES.md (a local working file, kept out of the git repo; read its top block first).

## Layout
- `python/harfiyen/` — shipped Python package (core.py is the reference of the shipped behaviour).
- `js/` — shipped JavaScript (harfiyen.js is a line-by-line port of core.py; classic script, no build, works from file://).
- `web/index.html` — the page (loads ../js/*.js with plain script tags).
- `spec/vectors.json` — examples both ports must reproduce. `tests/` — test_vectors.py, test_vectors.js, agreement.py.
- `tools/` — research + build scripts (need the downloaded corpora in a work directory passed as an argument; never hard-code paths).
- `bench/` — first comparison of existing tools (history).
- `extras/macos/` — ways to restore the selected text in any Mac app from the Services menu (built bundles live outside the repo: outside ties, see NOTES.md). make_service.py compiles service/*.swift into harfiyen.service, which runs js/harfiyen.js in JavaScriptCore and carries its own copy of the JS files (rebuild after an engine or data change; a rebuild also drops its Accessibility permission). It has two entries: one keeps formatting (RTF/RTFD in and out) where the app offers its selection to Services; one is offered in every app and copies and pastes by keyboard (for apps like WhatsApp; needs the Accessibility permission). make_quick_action.py writes an Automator workflow: plain text only, calls the Python package of the checkout by path.

## Rules
- Python and JS must give identical output. After any change to core.py or harfiyen.js: `python3 tests/test_vectors.py`, `node tests/test_vectors.js`, and `python3 -I tests/agreement.py <workdir>` (0 differences).
- The data file is generated: change tools/build_data.py and rebuild, never edit harfiyen-data.* by hand. Both copies come from one build.
- The context models are trained on single sentences with the shipped `core.features`; it must never look outside the sentence (`core.sentences`). Any feature change means: re-extract, retrain, rebuild, port to JS.
- Tune on DEV sets only (tools/lab_shipped.py <workdir> dev). The TEST sets are for a final report, not for choosing settings.
- Nothing private may enter this repo (records, names or messages of real people, material from other projects): no examples, no test data, no word lists. The repo is public.
- No dependencies in the shipped code (Python stdlib only; JS no packages). Ask before adding any.
- Commit locally after every tested step (user's decision, 2026-12-07). Publishing (git push, PyPI, npm, GitHub Pages) only with the user's explicit yes, each time.
- Code, comments, commit messages, notes: English. Page text: Turkish. README.md is Turkish and README.en.md is its English twin: change both together (same sections, same numbers).
