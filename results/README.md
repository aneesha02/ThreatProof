# ThreatProof — Experimental Results

This directory contains aggregate experimental results from the ThreatProof research pipeline.

## Directory Structure

| Directory | Description |
|---|---|
| `v5/` | Four-architecture comparison and original V5 evaluation |
| `extension_development/` | Development verification-policy experiments |
| `extension_test/` | Exploratory verification-policy experiments |
| `correction_development/` | Corrected development evaluation and targeted ablations |
| `correction_test/` | Final corrected exploratory evaluation |

## Main Result Files

| File | Description |
|---|---|
| `summary.json` | Architecture-level experimental measurements |
| `semantic_scores.csv` | AI-judged semantic support |
| `coverage_scores.csv` | Reference coverage |
| `final_profile_evaluation.csv` | Combined profile evaluation |
| `policy_scores.csv` | Verification-policy comparison |
| `coverage_by_field.csv` | Assessment field coverage |
| `generation_bottlenecks.csv` | Intelligence generation diagnostics |
| `cost_by_stage.csv` | Computational costs |
| `pareto_status.json` | Policy trade-off analysis |
| `corrected_policy_scores.csv` | Corrected policy evaluation |
| `corrected_coverage_by_field.csv` | Corrected reference matching |
| `targeted_ablation_scores.csv` | Component-level ablation results |
| `method_notes.json` | Evaluation methodology and provenance |

## Interpretation

Original benchmark results and supplementary AI-judged results must not be treated as interchangeable.

The original V5 evaluator and the research extension evaluator use different judgment procedures. Their semantic support and joint validity scores should therefore be interpreted separately.

The frozen reference inventory and rejudged reference inventory are also reported separately.

## Main Findings

- Supported-claim retention increased from 55% to 75% relative to the conventional reviewer on the provisional integrity benchmark.
- Standalone classification accuracy increased from 80% to 90% in the V5 exploratory evaluation.
- Evidence-first extraction recovered six of twelve frozen reference fact–field pairs, compared with three for archived ThreatProof.
- Evidence-first joint claim validity reached 90.91% under the extension evaluator.
- The full verification gate achieved 62.5% accuracy using actual model judgments and 100% using ideal supplied judgments on eight constructed controls.

