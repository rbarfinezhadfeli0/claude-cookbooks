# Documentation: eval_end_to_end.py

## File Metadata

- **Path**: `capabilities/retrieval_augmented_generation/evaluation/eval_end_to_end.py`
- **Type**: .py
- **Size**: 3353 bytes
- **Lines**: 90
- **Last Modified**: 2025-11-15T12:51:32.031863

## Original Source

```py
from typing import Dict, Union, Any
from anthropic import Anthropic
import re
import os


def evaluate_end_to_end(query, generated_answer, correct_answer):
    prompt = f"""
    You are an AI assistant tasked with evaluating the correctness of answers to questions about Anthropic's documentation.
    
    Question: {query}
    
    Correct Answer: {correct_answer}
    
    Generated Answer: {generated_answer}
    
    Is the Generated Answer correct based on the Correct Answer? You should pay attention to the substance of the answer, and ignore minute details that may differ. 
    
    Small differences or changes in wording don't matter. If the generated answer and correct answer are saying essentially the same thing then that generated answer should be marked correct. 
    
    However, if there is any critical piece of information which is missing from the generated answer in comparison to the correct answer, then we should mark this as incorrect. 
    
    Finally, if there are any direct contradictions between the correct answer and generated answer, we should deem the generated answer to be incorrect.
    
    Respond in the following XML format:
    <evaluation>
    <content>
    <explanation>Your explanation here</explanation>
    <is_correct>true/false</is_correct>
    </content>
    </evaluation>
    """

    client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    try:
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1500,
            messages=[
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": "<evaluation>"},
            ],
            temperature=0,
            stop_sequences=["</evaluation>"],
        )

        response_text = response.content[0].text

        # Use regex to extract explanation and is_correct
        explanation_match = re.search(r"<explanation>(.*?)</explanation>", response_text, re.DOTALL)
        is_correct_match = re.search(r"<is_correct>(.*?)</is_correct>", response_text, re.DOTALL)

        is_correct = True
        if explanation_match and is_correct_match:
            explanation = explanation_match.group(1).strip()
            is_correct = is_correct_match.group(1).strip().lower() == "true"
        else:
            raise ValueError("Could not extract explanation or is_correct from response")

        result = {
            "question": query,
            "correct_answer": correct_answer,
            "generated_answer": generated_answer,
            "is_correct": is_correct,
            "explanation": explanation,
        }

    except Exception as e:
        print(f"Unexpected error: {e}")
        result = {
            "question": query,
            "correct_answer": correct_answer,
            "generated_answer": generated_answer,
            "is_correct": False,
            "explanation": f"Unexpected error: {str(e)}",
        }

    return result


def get_assert(output: str, context) -> Union[bool, float, Dict[str, Any]]:
    correct_answer = context["vars"]["correct_answer"]
    query = context["vars"]["query"]
    result = evaluate_end_to_end(query, output, correct_answer)
    score = 1
    if not result["is_correct"]:
        score = 0

    return {"pass": result["is_correct"], "score": score, "reason": result["explanation"]}

```



## High-Level Overview

This file is located at `capabilities/retrieval_augmented_generation/evaluation/eval_end_to_end.py` in the repository. It is a Python script file.

**Module Documentation**:

You are an AI assistant tasked with evaluating the correctness of answers to questions about Anthropic's documentation.
    
    Question: {query}
    
    Correct Answer: {correct_answer}
    
    Generated Answer: {generated_answer}
    
    Is the Generated Answer correct based on the Correct Answer? You should pay attention to the substance of the answer, and ignore minute details that may differ. 
    
    Small differences or changes in wording don't matter. If the generated answer and correct answer are saying essentially the same thing then that generated answer should be marked correct. 
    
    However, if there is any critical piece of information which is missing from the generated answer in comparison to the correct answer, then we should mark this as incorrect. 
    
    Finally, if there are any direct contradictions between the correct answer and generated answer, we should deem the generated answer to be incorrect.
    
    Respond in the following XML format:
    <evaluation>
    <content>
    <explanation>Your explanation here</explanation>
    <is_correct>true/false</is_correct>
    </content>
    </evaluation>

## Detailed Walkthrough

**Functions Defined**: evaluate_end_to_end, get_assert

**Dependencies**: re, os, typing, anthropic

## Key Components

See source code for component details.

## Usage Examples

Import this module and use its classes/functions as needed. See inline documentation for details.

## Performance & Security Notes

⚠️ **Security**: Contains references to passwords/secrets - ensure proper handling

## Related Files

No explicit file references found.

## Testing

No specific test information available.

---
*Generated by Repo Book Generator v1.0.0*
