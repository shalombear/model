# Model

An experimental language modeling system designed to train a
transformer from scratch using a local Wikipedia corpus.

## Objectives

- Develop an end-to-end language modeling pipeline.
- Implement a decoder-only transformer using PyTorch.
- Evaluate model performance and computational efficiency.
- Establish a reproducible training and benchmarking framework.
- Investigate the integration of graph-structured knowledge into
  neural language models.

## Development Roadmap

- [x] Environment configuration
- [x] Wikipedia text extraction
- [x] Extraction evaluation and benchmarking
- [ ] Corpus generation and partitioning
- [ ] Tokenizer development and evaluation
- [ ] Transformer architecture implementation
- [ ] Training infrastructure
- [ ] Pilot training and resource evaluation
- [ ] Model training
- [ ] Model evaluation
- [ ] Inference and text generation
- [ ] Knowledge graph integration

Testing, benchmarking, documentation, and reproducibility are
maintained throughout development.

## Current Status

Wikipedia text extraction has been implemented and evaluated.

Evaluation of 100,000 randomly sampled ZIM entries yielded a
99.88% extraction success rate among eligible entries, with no
extraction exceptions.

See [Extraction Evaluation](benchmarks/extraction_results.md)
for methodology, results, and limitations.

Structured metadata extraction has been implemented. The
following components have been implemented and tested:

- Batched ZIM archive reading and redirect detection.
- Article classification and preliminary corpus eligibility.
- Hierarchical section indexing.
- Context-aware hyperlink extraction.
- Structured and hierarchical list extraction.
- Disambiguation candidate extraction.
- Glossary and terminology extraction.
- Navigation and related article extraction.
- Infobox and semantic attribute extraction.
- Structured table extraction.
- Wikidata identifiers, geographic coordinates, and authority
  control identifiers.
- Mathematical expression extraction.
- Linguistic notation and language metadata extraction.
- Bibliographic citations, references, and external resources.

The current functional and regression test suite contains
625 passing test cases.

Corpus generation, sharded dataset serialization, and downstream
consolidation remain under development. Archive-scale validation
and performance benchmarking of the expanded extraction pipeline
remain pending.

The current functional and regression test suite contains
185 test cases.

## Extraction Pipeline

```mermaid
flowchart TD
    A[ZIM entry] --> B{Valid non-redirect HTML entry?}
    B -->|No| C[Return None]
    B -->|Yes| D[Parse HTML]
    D --> E{Main namespace?}
    E -->|No| C
    E -->|Yes| F{Article container present?}
    F -->|No| C
    F -->|Yes| G[Remove unwanted elements]
    G --> H[Protect preformatted content]
    H --> I[Recursive text and notation serialization]
    I <-->|Table processing| J[Table serialization]
    I --> K[Normalize whitespace and characters]
    K --> L[Restore preformatted content]
    L --> M[Return extracted text]
```


## Corpus Generation

The planned pipeline separates archive extraction from downstream
consolidation, allowing corpus text and structured metadata to be
collected during a single archive traversal.

```mermaid
flowchart TD
    A[Wikipedia ZIM archive] --> B[Batched archive reader]
    B --> C[Extraction workers]
    C --> D{Entry type}
    D -->|Native redirect| E[Extract alias]
    D -->|Non-HTML| F[Extract entry metadata]
    D -->|HTML| G[Parse HTML]
    G --> H{HTML redirect?}
    H -->|Yes| E
    H -->|No| I[Classify article and index sections]
    I --> J[Extract structured metadata]
    J --> K[Extract corpus text where eligible]
    E --> L[Sharded dataset writers]
    F --> L
    K --> L
    L --> M[Intermediate datasets]
    M --> N[Consolidation]
    N --> O[Resolve redirects and relationships]
    O --> P[Finalize article classifications]
    P --> Q[Determine corpus eligibility]
    Q --> R[Deterministic partitioning]
    R -->|95%| S[Training corpus]
    R -->|2.5%| T[Validation corpus]
    R -->|2.5%| U[Test corpus]
    P --> V[Consolidated metadata]
    W[Supplemental HTML articles] --> G
```

## Project Structure

- `src/`: extraction, data processing, model implementation,
  training, and inference.
- `tests/`: automated functional and regression tests.
- `benchmarks/`: computational performance and empirical
  evaluation.
- `tools/`: archive inspection and development utilities.
