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

See [Extraction Evaluation](benchmarks/extraction/extraction_results.md)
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

The corpus generation pipeline has been implemented and tested.
It integrates archive traversal, redirect detection, article
classification, structured metadata extraction, and corpus text
extraction.

Supplemental HTML articles are incorporated into the same pipeline.
Intermediate datasets are serialized into size-bounded JSONL shards,
with manifest-based provenance, record counts, byte counts, SHA-256
checksums, and extraction error reporting.

The current functional and regression test suite contains
731 passing test cases.

Archive-scale validation, performance benchmarking, downstream
consolidation, and corpus partitioning remain pending.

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

The corpus generation pipeline separates archive extraction from
downstream consolidation, allowing corpus text and structured metadata
to be collected during a single archive traversal.

The current implementation uses sequential, batched archive traversal
and shared HTML parsing. Structured metadata is extracted before
destructive text preprocessing.

Supplemental HTML articles are processed through the same extraction
pipeline after archive traversal.

Parallel extraction, downstream consolidation, redirect resolution,
final classification, and deterministic corpus partitioning remain
planned extensions.

```mermaid
flowchart TD
    A[Wikipedia ZIM archive] --> B[Batched archive reader]
    B --> C{Entry type}
    C -->|Native redirect| D[Extract alias]
    C -->|Non-HTML| E[Extract entry metadata]
    C -->|HTML| F[Parse HTML]
    F --> G{HTML redirect?}
    G -->|Yes| D
    G -->|No| H[Classify article and index sections]
    H --> I[Extract structured metadata]
    I --> J[Extract corpus text where eligible]
    D --> K[Sharded dataset writers]
    E --> K
    J --> K
    W[Supplemental HTML articles] --> F
    K --> L[Intermediate datasets]
    K --> M[Generation manifest]

    subgraph Planned consolidation
        N[Resolve redirects and relationships]
        N --> O[Finalize article classifications]
        O --> P[Determine corpus eligibility]
        P --> Q[Deterministic partitioning]
        Q -->|95%| R[Training corpus]
        Q -->|2.5%| S[Validation corpus]
        Q -->|2.5%| T[Test corpus]
        O --> U[Consolidated metadata]
    end

    L -.-> N
```

### Intermediate Datasets

Corpus generation produces separate datasets for article content,
entry metadata, redirects, and structured knowledge extraction.

- `entries`: archive and article properties.
- `aliases`: native and HTML redirects.
- `text`: extracted corpus text.
- `sections`: hierarchical article sections.
- `links`: contextual hyperlink records.
- `lists`: structured and hierarchical lists.
- `disambiguation`: disambiguation candidates.
- `glossaries`: terms and definitions.
- `navigation`: navigational relationships.
- `infoboxes`: structured fields and semantic attributes.
- `tables`: structured tabular data.
- `entities`: entity identifiers and geographic coordinates.
- `expressions`: mathematical expressions.
- `linguistics`: linguistic notation and language metadata.
- `citations`: bibliographic citations.
- `references`: references and citation occurrences.
- `external_links`: external resource links.
- `errors`: extraction failures.

Each dataset is serialized into sequentially numbered UTF-8 JSONL
shards. Shard sizes are configurable, with individual records
preserved across shard boundaries.

The generation manifest records source archive provenance,
execution parameters, elapsed time, completion status, dataset
statistics, and SHA-256 checksums for individual shards.

Redirect resolution, final corpus eligibility, and partitioning
are deferred to downstream consolidation.

## Project Structure

- `src/`: extraction, data processing, model implementation,
  training, and inference.
- `tests/`: automated functional and regression tests.
- `benchmarks/`: computational performance and empirical
  evaluation.
- `tools/`: archive inspection and development utilities.
