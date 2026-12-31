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

All 13 initial regression tests pass. Evaluation of 100,000
randomly sampled ZIM entries yielded a 99.88% extraction
success rate among eligible entries, with no extraction
exceptions.

See [Extraction Evaluation](benchmarks/extraction_results.md)
for methodology, results, and limitations.

The next development phase is corpus generation and partitioning.

## Project Structure

- `src/`: extraction, data processing, model implementation,
  training, and inference.
- `tests/`: automated functional and regression tests.
- `benchmarks/`: computational performance and empirical
  evaluation.
