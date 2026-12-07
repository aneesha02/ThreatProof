# ThreatProof

### An Auditable Framework for Reliability–Coverage Trade-offs in Cyber Threat Intelligence

![Python](https://img.shields.io/badge/Python-3.x-blue)
![Research](https://img.shields.io/badge/Project-AI%20Safety%20Research-purple)
![Track](https://img.shields.io/badge/Track%201-Threat%20Intelligence-orange)
![Status](https://img.shields.io/badge/Status-Research%20Prototype-yellow)

Developed for the **Threat Intelligence & Threat Modelling Hackathon, December 2026**, organized by Apart Research and Security Level 5 (SL5).

## Overview

ThreatProof is a compute-constrained, evidence-grounded framework for evaluating the reliability of LLM-generated cyber threat intelligence.

The project investigates whether structured claim verification, deterministic evidence checks, uncertainty preservation and evidence-first extraction can improve the reliability and coverage of strategic intelligence assessments.

Our case study uses historical public reporting concerning Volt Typhoon, a publicly attributed threat actor.

Rather than treating LLM-generated intelligence as inherently trustworthy, ThreatProof evaluates individual claims against their supporting evidence and records verification decisions.

## Problem Statement

**Track 1 — Threat Intelligence: A Profile with Receipts**

How can AI produce deep, sourced assessments of specific, well-resourced adversaries that an analyst can check and trust?

Existing LLM-based threat intelligence systems can generate unsupported claims, distort source uncertainty, misattribute information and produce incorrect classifications.

ThreatProof investigates these limitations through controlled architecture comparisons, integrity stress tests and verification-policy ablations.

## Theory of Change

Frontier AI infrastructure requires reliable strategic intelligence to inform defensive planning against well-resourced adversaries.

Evidence-grounded intelligence pipelines could reduce the manual burden on security analysts while making generated assessments easier to audit.

ThreatProof explores the conditions under which automated verification improves intelligence quality, where it fails and how much additional computation it requires.

## Research Objectives

- Evaluate four LLM-based intelligence architectures.
- Measure claim-level evidence fidelity and citation validity.
- Evaluate defensive MITRE ATT&CK classification.
- Investigate reliability–coverage and reliability–retention trade-offs.
- Measure the contribution of individual verification components.
- Evaluate feasibility on commodity GPU hardware.

## Architecture

| Architecture | Description |
|---|---|
| A — Vanilla | Direct LLM-based assessment generation |
| B — RAG | Retrieval-augmented assessment generation |
| C — Reviewer | Generator followed by a conventional LLM reviewer |
| D — ThreatProof | Structured generation with mechanical and semantic verification |

The research extension additionally evaluates strict verification, qualified verification, bounded revision, evidence-first extraction and component-level ablations.

### Conceptual Pipeline

```text
Public Source Corpus
        |
Evidence Retrieval / Fact Extraction
        |
Structured Candidate Claims
        |
Mechanical Evidence Validation
        |
Semantic Verification
        |
Uncertainty, Attribution and Scope Checks
        |
Defensive Classification
        |
Accept / Revise / Abstain
        |
Auditable Intelligence Assessment
        |
Evaluation and Cost Analysis
```

## Key Experimental Results

### V5 Architecture Comparison

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| Generated claims | 36 | 28 | 27 | 23 |
| Citation validity | 86.11% | 100% | 100% | 100% |
| AI-judged semantic support | 55.56% | 46.43% | 48.15% | 56.52% |
| Standalone mapping accuracy | 80% | 80% | 80% | 90% |
| Mean profile latency | 25.87 s | 19.59 s | 42.01 s | 30.85 s |

### Integrity Stress Testing

| Metric | Conventional Reviewer | ThreatProof |
|---|---:|---:|
| Classification accuracy | 68% | 74% |
| Supported-claim retention | 55% | 75% |
| False acceptance rate | 0% | 3.33% |

ThreatProof retained more supported claims but introduced one additional false acceptance.

### Evidence-First Research Extension

| Metric | Archived ThreatProof | Evidence-first |
|---|---:|---:|
| Generated claims | 23 | 22 |
| Jointly valid claims | 18 | 20 |
| AI-judged joint validity | 78.26% | 90.91% |
| Frozen-reference coverage | 25% | 50% |
| Nonempty assessment fields | 6/8 | 8/8 |

The evidence-first configuration recovered six of twelve frozen reference fact–field pairs, compared with three for archived ThreatProof.

These results are exploratory and conditional on the AI-generated reference inventory.

### Reliability–Coverage Analysis

![Reliability–Coverage Frontier](figures/frontier_frozen.png)

### Component Ablation

| Verification configuration | Actual verifier accuracy | Ideal gate unit-test accuracy |
|---|---:|---:|
| Mechanical only | 37.5% | 37.5% |
| Without mechanical checks | 50% | 75% |
| Without uncertainty gate | 62.5% | 87.5% |
| Full strict verification | 62.5% | 100% |

The ideal gate result uses supplied correct judgments and is not a measurement of actual LLM accuracy.

### Computational Feasibility

- V5 experiment executions: 172/172 successful.
- Peak reserved GPU memory: approximately 6.73 GiB.
- V5 generated claims evaluated: 114.
- Execution environment: Kaggle GPU notebooks.
- Model-based inference and evaluation using open-weight language models.

## Repository Structure

```text
ThreatProof/
├── README.md
├── requirements.txt
├── .gitignore
├── notebooks/
│   └── ThreatProof_Final_E2E.ipynb
├── src/
│   └── ThreatProof_V5plus_Correction.py
├── data/
│   ├── README.md
│   └── threatproof_input_manifest.json
├── results/
│   ├── README.md
│   ├── v5/
│   ├── extension_development/
│   ├── extension_test/
│   ├── correction_development/
│   └── correction_test/
├── figures/
└── docs/
    └── research_report.pdf
```

## Evaluation Methodology

ThreatProof evaluates the following dimensions:

- Mechanical citation validity.
- Semantic support.
- Assessment relevance.
- Uncertainty preservation.
- Joint claim validity.
- Reference fact–field coverage.
- Supported-claim retention.
- False acceptance.
- Classification precision, recall and F1.
- Inference latency, token consumption and GPU memory.

Original benchmark labels, supplementary AI annotations and corrected reference-matching results are retained separately.

## Limitations

- The study examines one publicly attributed adversary and a small historical corpus.
- Independent human validation remains incomplete.
- The generator and automated evaluator share model weights, introducing correlated evaluation bias.
- Different evaluation prompts produce substantially different judgments on identical claims.
- Reference coverage depends on a limited AI-generated inventory.
- Standalone ATT&CK classification results do not establish comprehensive end-to-end mapping accuracy.
- The targeted ablation benchmark contains eight constructed controls.
- Later experiments reuse previously inspected test data and are therefore exploratory.
- Statistical superiority over the baseline architectures has not been established.

## Responsible Disclosure and Dual-Use Considerations

ThreatProof is intended for defensive research and evaluation methodology.

The project does not aim to develop new offensive capabilities, identify exploitable weaknesses in specific facilities or provide operational attack instructions.

Although the underlying reporting is public, aggregating intelligence may introduce additional dual-use risks.

The repository and detailed experimental artifacts are retained privately pending the organizers' infohazard review. Public release requires appropriate review and team approval.


## Acknowledgements

We acknowledge Apart Research and Security Level 5 for organizing the Threat Intelligence & Threat Modelling Hackathon.

## LLM Usage Statement

LLM assistance was used for research brainstorming, code development, debugging, automated annotation and report drafting. Automated judgments are explicitly distinguished from independent human validation.

## License

Public licensing and distribution are pending team approval and infohazard review.