# ThreatProof — Dataset Documentation

## Overview

The ThreatProof dataset is constructed from historical public threat intelligence reporting and synthetic evaluation cases.

The dataset supports evidence-grounded strategic intelligence evaluation, claim verification and defensive classification research.

## Dataset Components

| Component | Purpose |
|---|---|
| Public reporting excerpts | Evidence-grounded claim generation |
| Contextual paraphrases | Preserve relevant source context |
| Reference facts | Passage-level coverage evaluation |
| Integrity stress cases | Evaluate unsupported and distorted claims |
| Classification cases | Evaluate defensive ATT&CK mapping |
| Dataset manifest | Integrity and provenance tracking |

## Data Splits

Development data is used for pipeline debugging and configuration refinement.

The original test data is retained for benchmark evaluation. Subsequent experiments on previously inspected test data are explicitly classified as post-test exploratory evaluations.

## Annotation Provenance

Reference labels include constructed provisional labels and supplementary AI-generated annotations.

These annotations have not been established as independently human-validated ground truth.

Exact publisher quotations and curated contextual paraphrases must be distinguished.

## Data Availability

The complete input dataset is retained privately pending infohazard review.

The dataset manifest documents the input structure and integrity information.

Access to detailed source collections, claim-level records and evaluation artifacts is subject to responsible disclosure review.

## Ethical Considerations

Only public reporting and constructed evaluation cases are used.

The dataset is intended for defensive research, evidence-fidelity evaluation and methodological analysis.