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
- [ ] Extraction evaluation and benchmarking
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

Wikipedia HTML extraction has been implemented, including
text serialization, table processing, mathematical notation,
preformatted code, and Unicode preservation.

All 13 initial regression tests pass.

Extraction quality and computational performance across the
Wikipedia corpus remain to be evaluated.

## Project Structure

- `src/`: extraction, data processing, model implementation,
  training, and inference.
- `tests/`: automated functional and regression tests.
- `benchmarks/`: computational performance and empirical
  evaluation.
