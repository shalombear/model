# Extraction Evaluation

## Methodology

Extraction was evaluated using two complementary methods:

- Automated regression tests using controlled HTML fixtures.
- Random sampling of ZIM entries to evaluate extraction reliability,
  throughput, and resident memory consumption.

Random sampling was performed without replacement using fixed
random seeds. Sample sizes of 1,000, 10,000, and 100,000 entries
were used to assess reliability and performance at increasing scale.

Redirects, non-HTML entries, and unavailable article placeholders
were excluded from the extraction success-rate calculation.

## Functional Validation

The extraction pipeline passed all 13 initial automated regression
tests, covering:

- Inline text and paragraph separation.
- Nested list serialization.
- Table serialization, captions, column spans, and row spans.
- Nested tables and infobox formatting.
- Mathematical notation.
- Preformatted code preservation.
- Unicode and multilingual text preservation.
- Removal of unwanted HTML elements.

## Reliability Results

The final evaluation sampled 100,000 ZIM entries using random
seed 42.

| Classification | Count |
|---|---:|
| Native redirects | 54,081 |
| HTML redirects | 6,204 |
| Non-HTML entries | 2,707 |
| Unavailable articles | 5 |
| Missing content | 0 |
| Empty text | 44 |
| Successful extractions | 36,959 |
| Exceptions | 0 |
| **Total** | **100,000** |

Of the 37,003 eligible entries, 36,959 produced nonempty text,
yielding an extraction success rate of 99.88%.

## Performance Results

| Sample size | 1,000 | 10,000 | 100,000 |
|---|---:|---:|---:|
| Elapsed time (s) | 0.986 | 12.969 | 83.930 |
| Entries/sec | 1,014.46 | 771.05 | 1,191.47 |
| Articles/sec | 387.52 | 278.35 | 440.36 |
| Initial RSS (MiB) | 250.12 | 250.50 | 256.80 |
| Peak observed RSS (MiB) | 302.43 | 309.36 | 319.36 |
| RSS increase (MiB) | 52.31 | 58.86 | 62.56 |

All measurements used random seed 42.

An earlier run of the 100,000-entry sample completed in
135.113 seconds.

## Analysis

Peak observed resident memory increased modestly as sample
size increased, suggesting relatively stable memory consumption.

Execution throughput varied between runs. The available
measurements do not establish a definitive performance trend
or isolate the causes of runtime variability.

## Limitations

- Successful extraction does not guarantee content fidelity
  or completeness.
- Empty-text entries were not exhaustively investigated.
- Increasing sample sizes may contain overlapping entries.
- Performance measurements were not repeated under controlled
  cache conditions.
- Periodic RSS measurements may omit transient memory peaks.
- Random-access throughput is not necessarily representative
  of sequential corpus generation.
- Regression tests do not exhaustively cover Wikipedia HTML structures.

## Conclusions

The extraction pipeline demonstrates sufficient functional
reliability and computational efficiency to proceed with
corpus generation.

Further optimization will be driven by observed defects
and computational bottlenecks.