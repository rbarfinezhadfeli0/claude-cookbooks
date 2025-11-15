# Documentation: tests.yaml

## File Metadata

- **Path**: `capabilities/summarization/evaluation/tests.yaml`
- **Type**: .yaml
- **Size**: 4786 bytes
- **Lines**: 170
- **Last Modified**: 2025-11-15T12:51:32.077863

## Original Source

```yaml
- vars:
    input: file://../data/sample-lease1.txt
    ground_truth: file://../data/sample-lease1-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py

- vars:
    input: file://../data/sample-lease2.txt
    ground_truth: file://../data/sample-lease2-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py

- vars:
    input: file://../data/sample-lease3.txt
    ground_truth: file://../data/sample-lease3-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py

- vars:
    input: file://../data/sample-lease4.txt
    ground_truth: file://../data/sample-lease4-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py

- vars:
    input: file://../data/sample-lease5.txt
    ground_truth: file://../data/sample-lease5-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py

- vars:
    input: file://../data/sample-lease6.txt
    ground_truth: file://../data/sample-lease6-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py

- vars:
    input: file://../data/sample-lease7.txt
    ground_truth: file://../data/sample-lease7-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py

- vars:
    input: file://../data/sample-lease8.txt
    ground_truth: file://../data/sample-lease8-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py

- vars:
    input: file://../data/sample-lease9.txt
    ground_truth: file://../data/sample-lease9-summary.txt
  assert:
    - type: icontains-all
      value:
        - 'parties involved'
        - 'property details'
        - 'term and rent'
        - 'responsibilities'
        - 'consent and notices'
        - 'special provisions'
    - type: python
      value: file://custom_evals/llm_eval.py
    - type: python
      value: file://custom_evals/rouge_eval.py
    - type: python
      value: file://custom_evals/bleu_eval.py
```



## High-Level Overview

This file is located at `capabilities/summarization/evaluation/tests.yaml` in the repository. It is a YAML configuration file.

YAML configuration file defining settings and parameters for the application.

## Detailed Walkthrough

Detailed content analysis available in source code above.

## Key Components

Key components are documented in the source code above.

## Usage Examples

This configuration file is loaded by the application at runtime.

## Performance & Security Notes

No specific performance or security concerns identified.

## Related Files

No explicit file references found.

## Testing

No specific test information available.

---
*Generated by Repo Book Generator v1.0.0*
