# Carbon Evidence Pathway

[中文](README.md)

**Conditional carbon accounting rules and data governance from building decarbonization appraisal to credit verification**  
从建筑减碳方案比选到碳信用核证的条件化核算规则与数据治理  
Manuscript version of 2026-12-04.

A local research tool for task-conditioned building-carbon accounting requirements and evidence preparation. The current release contains 23 conditional accounting rules, 15 standard-reference content categories, and 29 distinct information types associated with nine measures in CCER-06-001-V01.

Repository: https://github.com/popersonerkigi-creator/carbon-evidence-pathway

| Manuscript framework | Application |
|---|---|
| Comparative LCA logic | Set the service and study period, record which life-cycle activities change, and check common comparison conditions. |
| Value of Information (VoI) decision principle | Trace a missing input to the judgement it affects and its candidate data providers. Use independently calculated ranking thresholds to prioritise verification. |
| Boundary Object mechanism | Link the same information item to its use in option comparison, the relevant verification clause, the evidence source and the stage at which the evidence is needed. |

## Run

Python 3.10+; no third-party Python dependencies.

```bash
python app.py --port 8765
```

Open `http://127.0.0.1:8765`. Use the language switch for Chinese or English. CSV reports follow the interface language. JSON preserves the original assessment and stable field names. User-entered records retain their original wording. This is a Python-backed application, not a static GitHub Pages application. The built-in server is intended for local use.

## Workflow

Define the comparison task and common conditions, record applicability for all 23 rules, generate the data inventory, record each item's availability and source, and update the comparison state. Optional CCER preparation produces a deduplicated, measure-conditioned plan with four routes: **Direct reuse**, **Methodology-aligned conversion**, **LCA-only retention**, and **New verification evidence**.

The executable credit-preparation workflow covers China’s CCER-06-001-V01. The manuscript discusses the other crediting programmes. Conversion means generating requests for boundary, period, parameter, formula or evidence changes. It does not automatically recalculate LCA results as creditable CCER reductions. Applicability and evidence states are entered by the user; the tool does not verify documents or confer certification.

For Annex A measures 7–9, the base list has 27 items before other activity-specific additions. Item 28 (I29) applies when the project installs a chiller (heat pump) or a multi-split air-conditioning (heat-pump) unit that uses a hydrofluorocarbon (HFC) refrigerant. The current tool lists I29 whenever any of measures 7–9 is selected. Check the equipment type and refrigerant against the project inventory before including leakage emissions under [Section 6.4, Equation (6)](https://www.mee.gov.cn/xxgk2018/xxgk/xxgk06/202512/W020251223502007241623.pdf).

The office preset reproduces the initial 12 applicable, nine not applicable and two unconfirmed factors. Its data fields remain unconfirmed; further project information is supplied by the user. The reference table presents the office and hospital ranking thresholds and the preferred option on either side. The paper derived them by sensitivity analysis under the stated conditions. Enter the lower and upper bounds of a parameter to see which option leads or whether the interval spans a threshold. New projects require their own calculations.

```bash
python -m unittest discover -s tests -v
```

The release also includes a [synthetic wall-insulation example](examples/wall-insulation/README.md): input, four scenario reports, a browser screenshot, a replay script and eight automated checks. All project information and evidence states are fictional; this example is not manuscript evidence or research process data.

```bash
python examples/wall-insulation/replay.py
```

Code is MIT-licensed. Lucide is vendored with its license. The release includes only manuscript results and the operating tool, not screening, extraction, merging or adjudication process data. Results configuration licensing is described separately in `DATA-LICENSE.md`; no independent redistribution license has yet been assigned. Copyrighted PDFs and individual questionnaire responses are excluded. Publication and archival identifiers can be added once assigned.
