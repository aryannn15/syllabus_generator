# Historical Examination-Driven Adaptive Curriculum Planning

This repository contains a Python implementation for analyzing past examination questions and producing a syllabus plan informed by examination evidence. The workflow combines question-to-topic mapping, Bloom cognitive-level labels, topic importance analysis, prerequisite-aware ordering, and instructional-hour allocation. A separate recalibration workflow accepts instructor feedback and exports an updated plan.

## What is implemented

### Examination analysis

1. Place supported question papers and answer keys (`.pdf` or `.docx`) in `data/`.
2. Run `python main.py` to extract text, identify question/answer entries, map questions to syllabus topics, assign a Bloom level, and write one JSON result per input document to `output/`.
3. Run `python analysis.py` to aggregate the question results into topic frequencies and weighted importance scores. The score uses Bloom level, mapping confidence, and primary/secondary topic role; configured topic boosts and noise adjustments are also applied. Results are written as JSON and CSV.
4. Run `python curriculum.py` to allocate the configured course-hour total across topics, assign difficulty estimates, and order topics subject to the prerequisite relationships configured in the code. The default course total is 45 hours, with allocations in quarter-hour increments. Results are written as JSON and CSV.

The topic vocabulary, matching rules, and syllabus configuration are specific to the included DSA example and are not automatically learned for arbitrary courses.

### Instructor-guided recalibration

The `syllabus_recalibration/` directory contains a second workflow. It loads the analysis and curriculum data, creates seven course modules, accepts instructor feedback through a local OpenAI-compatible LLM service, redistributes hours with deterministic code, and exports CSV, HTML, DOCX, and PDF reports.

The LLM is used to interpret instructor instructions and draft a narrative. Hour calculations and constraints are handled by the redistribution engine. Start LM Studio with a compatible model and API server available at `http://localhost:1234/v1`; the configured model identifier is `qwen2.5-coder-3b-instruct`. If the model is unavailable or returns invalid structured output, parsing may fall back to limited deterministic prompt extraction. Review parsed adjustments and generated allocations before using them.

## Requirements

Python 3.10 or later is recommended. Create and activate a virtual environment, then install the root dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Install the recalibration dependencies as well:

```bash
python -m pip install -r syllabus_recalibration/requirements.txt
```

The semantic mapper uses Sentence Transformers and may download its configured embedding model on first use. The recalibration workflow uses a local LM Studio server for natural-language instruction parsing and narrative generation.

## Running the workflows

From the repository root, run the examination analysis stages in order:

```bash
python main.py
python analysis.py
python curriculum.py
```

To run instructor-guided recalibration, first start the local model server, then run the pipeline from its directory:

```bash
cd syllabus_recalibration
python pipeline.py "Graphs took 8 hours instead of 4 hours. Keep the 45-hour course total fixed and reduce time from Hashing and Searching and Sorting."
```

The pipeline writes the recalibrated plan under `syllabus_recalibration/output/`. Actual filenames and formats are printed when the run completes. If a user states a fixed total, actual teaching hours, donor modules, or modules that must not increase, inspect the parsed instruction and adjustment log; ambiguous instructions or invalid model output can affect the result.

## Inputs and outputs

- `data/`: local examination documents. This directory is ignored by Git; add your own documents.
- `output/`: generated question mappings, topic analysis, and curriculum reports. This directory is ignored by Git.
- `syllabus_recalibration/adaptive_curriculum.json` and `topic_analysis.json`: input snapshots used by recalibration.
- `syllabus_recalibration/book_weights.json`: configured book-derived module weights used by recalibration.
- `syllabus_recalibration/output/`: exported recalibration reports; generated output is not tracked.

The repository includes sample structured outputs and source examination documents. Check permissions and copyright before redistributing examination materials or derived datasets.

## Method summary

For a question, topic mapping combines curriculum-specific keyword/rule evidence with semantic similarity between question/answer text and topic descriptions. The mapper records a primary topic, optional secondary topics, confidence, and a Bloom label. Topic analysis accumulates weighted evidence using the Bloom level, confidence, and topic role. Curriculum planning then applies configured topic-to-module mappings and prerequisite edges, estimates difficulty from cognitive-level and importance/frequency signals, and distributes the configured total hours.

Recalibration uses a module-level weight of `0.6 × PYQ score + 0.4 × book weight`, with optional priority boosts, a minimum-hour floor, a maximum growth factor, quarter-hour rounding, and a total-hour conservation adjustment. Instructor actual hours are treated as fixed inputs subject to the configured minimum. Prerequisite sequencing applies in the topic-level curriculum stage; the module-level recalibration stage does not infer new prerequisite relationships.

## Relationship to the manuscript

The manuscript reports an evaluation involving 20 DSA syllabi, 30 VIT examination papers, and 200 expert-verified questions. It reports topic-mapping accuracy of 89.5% (Macro-F1 88.8%), Bloom classification accuracy of 86.0% (Macro-F1 85.0%), and agreement measures for topic ranking against faculty rankings. These are manuscript-reported experimental results; the repository does not include a complete evaluation dataset or scripts that reproduce every reported metric from a clean checkout.

The manuscript also discusses downstream explanations and practice questions. The principal reproducible code path in this repository is the analysis, ranking, curriculum allocation, and instructor-feedback recalibration workflow described above. Do not treat reported experimental metrics or downstream demonstrations as automatically reproducible through the command-line pipeline without the corresponding evaluation data, model configuration, and generation components.

Supplementary reproducibility files are in `reproducibility/`. They include the aggregate metrics exactly as reported in the manuscript, the two reported module-hour scenarios, an evaluation script, blank schemas for question-level labels and faculty rankings, and the model settings that can be verified from the current source. The question-level evaluation set and faculty ranking were not available in the repository when these materials were prepared; templates are deliberately empty and do not stand in for those data.

### Examination data and redistribution permission

The repository contains source examination documents in `data/` locally, but this directory is ignored by Git. Do not add or publish those papers, answer keys, or question-level derivatives unless redistribution permission has been confirmed with the rights holder. The expert-verified 200-question evaluation records and their ground-truth labels were not located as a distinct dataset. Once permission and the approved annotation set are available, place the approved, de-identified records in a documented data package and update the evaluation commands to point to it.

The exact evaluation-time model artifact and complete runtime configuration were not recorded in the available source. The known identifiers are documented in `reproducibility/model_configuration.json`; missing versions, revisions, and runtime details are marked there rather than inferred.

## Limitations

- Topic vocabularies, aliases, thresholds, boosts, and prerequisite relationships require subject-specific configuration and review.
- Bloom levels and mapping confidence are automated estimates and can be wrong; the outputs should be checked by a domain expert.
- PYQ frequency indicates historical assessment emphasis, not a complete measure of educational value or student learning.
- The recalibration prompt interpreter is model-dependent. Review its parsed adjustments, constraints, warnings, and final hour totals.
- Hour allocations are recommendations for instructor review, not evidence that a curriculum improves learning outcomes.

## License and data

No license file is currently provided. Unless a license is added, reuse of this repository’s code is not granted by default. Examination papers and other source materials may have separate rights and should not be redistributed without permission.
