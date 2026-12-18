# Historical Examination-Driven Adaptive Curriculum Planning

This repository implements a Data Structures and Algorithms (DSA) workflow that processes historical examination material, maps questions to syllabus topics, estimates topic importance, and builds a curriculum plan with instructional-hour allocations. A separate recalibration workflow accepts instructor feedback and produces revised module-hour plans.

## Repository contents

### Examination papers and answer keys

All examination material used in this project is provided in two combined PDF files at the repository root:

| File | Contents |
|---|---|
| [`DSA_All_Question_Papers.pdf`](DSA_All_Question_Papers.pdf) | All 6 question papers in one file (11 pages): CAT-I G1, CAT-I B1, CAT-I B2, CAT-I G2, CAT-II B1 and CAT-II B2. |
| [`DSA_All_Answer_Keys.pdf`](DSA_All_Answer_Keys.pdf) | All 8 answer keys in one file (51 pages): CAT-1 A1, CAT-1 A2, CAT-1 C2 (question paper and key together), CAT-2 C1, CAT-2 C2, CAT-2 C2+TC2, CAT-II G1 and CAT-II G2. |

Each paper starts on a new page and has its own bookmark, so you can jump to it from the PDF sidebar. In the CAT-I G1 paper, some lines are struck through in red in the original Word file; the combined file shows them as normal text so that every question is readable.

**These are the only question papers and answer keys this project will share.** No further papers will be added to this repository or shared on request.

The individual source files that the combined PDFs were made from are also kept at the repository root:

- `B2_CATI_QP.pdf`
- `BCSE202L-A1- Key.pdf`
- `BCSE202L-A2- Key.pdf`
- `C1_DSA_CAT-2_KEY.docx`
- `C2 SLOT - CAT 1_QP_Key.pdf`
- `C2_DSA_CAT-2_KEY.pdf`
- `C2_TC2_CO.docx`
- `CAT-1 B1 SLOT DSA QP.pdf`
- `CAT-I QP -G1.doc`
- `CAT2_G1_Key.doc`
- `CATII_B1_QP.pdf`
- `CATII_B2_QP.pdf`
- `CATI_G2.pdf`
- `CAT_II_G2_DSA_2019 Key.doc`

The processing script reads supported documents from `data/` and currently accepts PDF and DOCX. To run it, copy the individual source files you want to process into `data/`. Use the individual files rather than the combined PDFs, because the script treats each input file as one paper. Legacy `.doc` files are included in the repository inventory but are not among the extensions handled by the current automated ingestion script.

### Question-to-topic mapping

Every question in the two combined PDFs has been mapped to a syllabus topic in [`DSA_Questions_Bloom_Topic_Mapping.xlsx`](DSA_Questions_Bloom_Topic_Mapping.xlsx). The spreadsheet lists 112 unique questions, one per row, with the primary topic, its confidence score and any secondary topics. Exact duplicate questions were removed; questions that differ in values or wording are kept as separate rows.

The topics and confidence scores were produced by running this repository's own `map_topic()` function (`utils.py`) on each question, using the hybrid method described below. No values were assigned by hand.

**Topic selection.** For each question, every syllabus topic receives a fused score that combines curriculum keyword rules with semantic similarity from the `all-MiniLM-L6-v2` sentence-embedding model:

```text
fused score S = 1.2 × rule score + 3.5 × embedding similarity
```

The topic with the highest fused score becomes the primary topic. Up to two other topics are kept as secondary topics when their fused score is at least `max(1.0, S_primary − 0.75)`, or at least 2.5 when the primary score is 4 or more. If the rule and embedding evidence is too weak, the question is marked `UNKNOWN` instead of being forced into a topic.

**Confidence score.** The confidence of the primary topic is calculated by `compute_confidence()`:

```text
confidence = min(0.98, 0.25
                 + 0.20 if a direct curriculum rule matched
                 + min(0.35, 0.05 × S)
                 + min(0.25, 0.35 × max(0, E))
                 + 0.10 if the question has at least 8 words
                 + 0.10 if answer text is available)
```

Here `S` is the primary topic's fused score and `E` is its embedding similarity. The value is rounded to two decimals, and `UNKNOWN` questions receive 0.20. For questions taken from answer keys, the answer text was extracted with the repository's `parse_entries()` and passed to the mapper, as the pipeline does. The score shows how strongly the evidence supports the chosen topic; it is not a probability that the mapping is correct.

The spreadsheet has three sheets:

- **Mapping**: each question with its primary topic and confidence, and its secondary topics.
- **Details**: the source paper and question number, the fused score, rule score and embedding similarity behind each primary topic, the fused scores of secondary topics, and whether answer text was used.
- **Method**: the formulas above and how they were applied.

Across the 112 questions, 110 were mapped to a topic, with confidence scores from 0.62 to 0.98 (mean 0.96); 2 questions were returned as `UNKNOWN`. Secondary topics have no separate confidence score in this method; their fused scores are listed on the Details sheet.

### Main code and data

- `main.py`, `utils.py`, `config.py`: document processing, question parsing, topic mapping, and Bloom-level rules.
- `analysis.py`: aggregation of mapped question records into topic frequencies, confidence/Bloom-weighted scores, normalized topic importance, and rankings.
- `curriculum.py`: topic difficulty estimates, prerequisite-aware topic ordering, and hour allocation for the configured DSA syllabus.
- `syllabus_topic_data.json`, `question_for_pattern.json`: structured topic and question-related data used by the project.
- `syllabus_recalibration/`: instructor-feedback parser, deterministic module-hour redistribution engine, report exporters, and input snapshots.
- `reproducibility/`: evaluation utility, manuscript-reported result summary, reported recalibration scenarios, known model configuration, and templates for the evaluation labels and faculty ranking.
- `Copy of deepseek-coder-1.3b-base.ipynb`, `DSA_Syllabus_Chatbot.ipynb`: exploratory notebooks; they are separate from the main command-line pipeline.

## Analysis workflow

The main pipeline has three command-line stages. Run them from the repository root and in order.

### 1. Extract and classify examination questions

Put the PDF/DOCX papers or answer keys you want to process in `data/`, then run:

```bash
python main.py
```

For each supported input document, the program extracts text, detects question/answer structure, maps each parsed question to a primary and optional secondary topic, estimates mapping confidence, assigns a Bloom level, and writes a JSON file under `output/`.

The question record includes the question text, answer text when extracted, topic labels, confidence, Bloom label, source type, and mapping score details. Parsing and classification are automated estimates; review them before treating them as validated labels.

### 2. Aggregate topic evidence

```bash
python analysis.py
```

The analysis stage reads per-document JSON records in `output/` and writes topic analysis as JSON and CSV. Its implemented question contribution is:

```text
contribution = Bloom weight × mapping confidence × topic-role weight
```

Bloom weights are Remember=1, Understand=2, Apply=3, Analyze=4, Create=5. A primary topic has role weight 1.0; a secondary topic has role weight 0.45. Records below the configured confidence threshold are excluded. The implementation also applies configured low-frequency penalties and core-topic boosts, then normalizes scores to relative percentages and ranks topics. The detailed values and evidence references are included in the analysis output.

### 3. Generate a topic-level curriculum

```bash
python curriculum.py
```

The curriculum stage uses the topic-analysis output, configured topic-to-module membership, and a manually configured prerequisite graph. It places prerequisites before dependent topics when both are included, estimates topic difficulty from Bloom distribution, normalized importance/frequency, and configured topic boosts, and allocates the requested total hours using quarter-hour increments. The default total is 45 hours and the minimum allocation is one hour per included topic. JSON and CSV outputs are written under `output/`.

Prerequisites are explicitly configured domain knowledge. They are not automatically discovered from textbooks or examination text. If a prerequisite is missing from the selected topic set, the output can report it as unavailable; inspect the generated plan for coverage and ordering.

## Instructor-guided module recalibration

The separate `syllabus_recalibration/` workflow starts from the checked-in curriculum and topic-analysis snapshots and creates a seven-module plan. It uses configured book weights and PYQ-derived module scores. The LLM interprets instructor feedback and drafts a narrative; the redistribution engine performs the hour calculations.

The module score used by the engine is:

```text
weight = 0.6 × normalized PYQ score + 0.4 × book weight
```

The engine supports instructor-stated actual hours, priority modules, reduction/donor modules, a fixed 45-hour total, minimum module hours, a maximum growth factor, quarter-hour rounding, and difficulty reclassification from the ratio of actual to original hours. With an overrun, requested donor modules are reduced first; if their available reducible hours do not cover the overrun, additional eligible modules may be reduced to preserve the total. Review the parsed instruction, warnings, adjustment log, and final totals.

The local language-model settings present in the current code are LM Studio’s OpenAI-compatible endpoint at `http://localhost:1234/v1` and model identifier `qwen2.5-coder-3b-instruct`. The model must be loaded and the local API server running. The parser includes a limited deterministic fallback for supported prompt forms when model output is invalid; this fallback is not a general-purpose natural-language parser. Outputs should be reviewed by an instructor.

## Setup

Python 3.10 or later is recommended. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r syllabus_recalibration/requirements.txt
```

The topic mapper uses Sentence Transformers with the configured `all-MiniLM-L6-v2` model and loads the model from the local cache (`local_files_only=True`). Make sure that model is available locally before running `main.py`; the current code does not fetch it automatically. The recalibration package uses the OpenAI Python client to communicate with LM Studio.

## Recalibration command

Start LM Studio’s local server with the configured model loaded. Then run from the recalibration directory:

```bash
cd syllabus_recalibration
python pipeline.py "Graphs took 8 hours instead of 4 hours. Keep the 45-hour course total fixed, reduce time mainly from Hashing and Searching and Sorting, and do not increase any other module."
```

The pipeline prints the parsed adjustment, module allocations, hour deltas, conservation total, adjustment log, warnings, and narrative. It exports CSV, HTML, DOCX, and PDF outputs to `syllabus_recalibration/output/`.

The recalibration stage consumes the checked-in `adaptive_curriculum.json`, `topic_analysis.json`, and `book_weights.json` snapshots; it does not automatically regenerate those snapshots. To use newly analyzed examination data, first run the main analysis stages and deliberately update the recalibration input snapshots as appropriate.

## Reproducibility and manuscript results

The supplied manuscript reports an evaluation on 200 expert-verified DSA examination questions drawn from 30 VIT papers and describes use of 20 DSA syllabi. It reports:

- Topic mapping: 89.5% accuracy and 88.8% Macro-F1.
- Bloom classification: 86.0% accuracy and 85.0% Macro-F1.
- Topic ranking compared with faculty ranking: Spearman correlation 0.82, Top-5 overlap 80%, Top-10 overlap 90%, and mean rank difference 1.7 across 20 topics.

These aggregate values are transcribed from the manuscript into `reproducibility/reported_results.json`; they have not been independently recomputed from the repository. The repository does not currently contain a distinct 200-row expert-labeled evaluation dataset, corresponding gold labels and predictions, or the faculty reference ranking. The question papers and answer keys in this repository are not a substitute for those annotation artifacts. `reproducibility/evaluation_labels_template.csv` and `faculty_ranking_template.csv` are empty schemas, not data.

Use the provided evaluation utility with an approved labeled CSV:

```bash
python reproducibility/evaluate_labels.py approved_labels.csv --truth topic_true --prediction topic_pred
python reproducibility/evaluate_labels.py approved_labels.csv --truth bloom_true --prediction bloom_pred
```

The utility reports accuracy, macro precision, macro recall, and Macro-F1. It does not recreate manuscript metrics unless the matching question-level labels and predictions are supplied.

The two 45-hour recalibration cases reported in the manuscript are recorded in `reproducibility/recalibration_experiments.json`. They preserve the paper’s reported figures and are not generated outputs asserted to be reproducible from every prompt/model run. Known model identifiers and implementation settings are in `reproducibility/model_configuration.json`; unavailable versions, artifact revisions, evaluation splits, seeds, and runtime details are explicitly marked as unreported.

## Data rights and privacy

The question papers and answer keys in this repository, listed under [Examination papers and answer keys](#examination-papers-and-answer-keys), are the complete set shared by this project. No further question papers or answer keys will be added, shared or leaked, and requests for more papers will not be fulfilled. Please do not upload or contribute additional examination papers to this repository.

The `data/` input directory and generated `output/` directory are ignored by Git, so papers you copy into `data/` to run the pipeline locally, and the outputs generated from them, are not committed by default.

Do not describe automatically generated labels as expert-verified ground truth. Keep gold labels and predictions distinct, document annotators and adjudication where appropriate, and remove personal or sensitive information before publishing any evaluation data.

## Limitations

- The current topic vocabulary, extraction behavior, topic prototypes, and prerequisite graph are configured for the DSA example; arbitrary subjects need their own configuration and validation.
- PDF/DOCX parsing can fail on scans, unusual layouts, tables, or multi-column documents and should be checked against the source papers.
- Topic mapping, confidence, and Bloom classification are automated estimates and can be wrong.
- Examination frequency measures historical assessment emphasis; it is not a complete measure of pedagogical importance or student learning.
- The prerequisite graph is manually configured and the recalibration stage does not infer prerequisites.
- Recalibration prompt interpretation depends on the local model or limited fallback parser. Validate adjustments and the final allocation before use.
- The reported recalibration scenarios demonstrate allocation behavior; they do not establish improved learning outcomes.

## License

No software license is included. Unless a license is added, reuse of the code is not granted by default. Examination documents may carry separate copyright and redistribution restrictions.
