# Carbon Evidence Pathway

A local research tool for task-conditioned building-carbon accounting requirements and evidence preparation. The current release contains 23 accounting rules, 15 standard-reference content categories, and 29 distinct information types associated with nine measures in CCER—06—001—V01.

Repository: https://github.com/popersonerkigi-creator/carbon-evidence-pathway

## Run

Python 3.10+; no third-party Python dependencies.

```bash
python app.py --port 8765
```

Open `http://127.0.0.1:8765`. The interface is currently Chinese. This is a Python-backed application, not a static GitHub Pages application. The built-in server is intended for local use.

## Workflow

Define the comparison task and common conditions, record applicability for all 23 rules, generate the data inventory, record each item's availability and source, and update the comparison state. Optional CCER preparation produces a deduplicated, measure-conditioned plan with four routes: direct reuse, methodology-specific transformation, life-cycle-only information, and additional CCER evidence.

Transformation means generating requests for boundary, period, parameter, formula or evidence changes. It does not automatically recalculate LCA results as creditable CCER reductions. Applicability and evidence states are entered by the user; the tool does not verify documents or confer certification.

The office preset reproduces the initial 12 applicable, nine not applicable and two unconfirmed factors. Its data fields remain unconfirmed; further project information is supplied by the user. This interface does not recalculate the article's net-carbon estimates.

```bash
python -m unittest discover -s tests -v
```

The release also includes a [synthetic wall-insulation example](examples/wall-insulation-codex/README-codex.md): input, four scenario reports, a browser screenshot, a replay script and eight automated checks. All project information and evidence states are fictional; this example is not manuscript evidence or research process data.

```bash
python examples/wall-insulation-codex/replay-codex.py
```

Code is MIT-licensed. Lucide is vendored with its license. The release includes only manuscript results and the operating tool, not screening, extraction, merging or adjudication process data. Results configuration licensing is described separately in `DATA-LICENSE-codex.md`; no independent redistribution license has yet been assigned. Copyrighted PDFs and individual questionnaire responses are excluded. The final article citation and archival identifier can be added when available.
