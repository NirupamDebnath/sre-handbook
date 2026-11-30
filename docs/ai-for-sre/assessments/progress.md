# AI Engineering Learning Progress

Last reviewed: 2026-11-30

This tracker records lesson understanding, assessment attempts and GitHub solution artifacts separately. An answer key or mentor-authored solution is useful study material, but is not evidence that the learner independently passed an assessment.

## Phase 1 — AI Fundamentals

| Topic | Status | Evidence so far | Knowledge gap / next action |
| --- | --- | --- | --- |
| AI vs ML vs deep learning | In progress | Introductory explanation and reference answer key documented | Complete a fresh quiz and explain examples independently |
| Traditional rules vs ML | In progress | Compared rule-based thresholding with learning patterns | Build a synthetic example and identify trade-offs |
| Training vs inference | In progress | Concepts introduced and discussed | Explain offline training vs online inference in an architecture |
| Artificial neurons, weights and bias | In progress | Worked single-neuron calculation; runnable implementation committed | Run/modify the lab and explain the forward pass |
| Forward propagation | In progress | Formula and two numeric outputs verified by unit tests | Explain the implementation without relying on the code comments |
| Loss functions | In progress | Concept introduced; reference answer documented | Compare prediction and target using a small numeric example |
| Backpropagation | In progress | Discussed gradient calculation and chain rule | Explain gradient computation independently |
| Gradient descent | In progress | Difference from backpropagation corrected | Work through a numeric gradient update |
| Overfitting and generalization | In progress | Concept introduced | Interpret training versus validation results |
| Data drift and concept drift | In progress | Distinguished input distribution changes from changed input-target relationship | Describe monitoring signals and a response plan |
| Transformers and RNNs | In progress | Conceptual comparison and reference flow documented | Explain sequence processing independently |
| Self-attention and Q/K/V | In progress | Attention formula and SRE analogy introduced; answer key documented | Explain Q/K/V as learned projections |
| Multi-head attention | In progress | Concept introduced | Explain why independent learned projections can be useful |
| Positional information | In progress | Concept introduced | Compare learned positional embeddings and RoPE at a high level |
| Causal masking and generation | In progress | Autoregressive generation introduced; reference flow documented | Explain causal masking without the answer key |
| Tokens and tokenization | Practiced | Lesson 4 written knowledge check completed with 3.7/4; learner ran the Python inspection lab across five input categories and shared results | Mastery still requires independently explaining unfamiliar identifier tokenization and the implications for prompt budgeting |
| Embeddings and vector representations | In progress | Lesson 5 introduced; local Sentence Transformers semantic runbook search lab committed on feature branch; learner assessment not yet submitted | Complete the semantic search lab and knowledge check; explain similarity scores and hybrid retrieval |

## Assessment record

| 2026-11-30 | Lesson 5 embedding knowledge check | Not submitted | No score recorded |

| Date | Assessment | Result | Notes |
| --- | --- | --- | --- |
| 2026-11-27 | Neural network written explanations | Provisional 3.2/4 conceptual score | Strong explanation of weights and drift; needed correction distinguishing backpropagation (gradient calculation) from gradient descent (parameter update). This is not a formal quiz result. |
| 2026-11-27 | Single-neuron numeric check | Arithmetic corrected and verified | Original weighted sum 0.690; after changing CPU weight to 0.20, the correct weighted sum is 0.405 (not 0.285). |
| — | Lesson 1 multiple-choice quiz | Answer key committed; learner attempt not submitted | No quiz score recorded |
| — | Lesson 2 multiple-choice quiz | Answer key committed; learner attempt not submitted | No quiz score recorded |
| — | Lesson 3 multiple-choice quiz | Answer key committed; learner attempt not submitted | No quiz score recorded |
| 2026-11-30 | Lesson 4 tokenization written knowledge check | 3.7/4 | Correct definitions of tokens, bytes, token IDs and embeddings; strong BPE explanation. Partial credit on Kubernetes identifiers: byte-level/subword tokenizers commonly split unfamiliar strings instead of treating them as out-of-vocabulary. |
| 2026-11-30 | Lesson 4 Python tokenization lab | Practiced; all five input categories reviewed | Kubernetes identifier + OOMKilled = 38 characters / 21 tokens; English incident text = 46 / 8; Latin-transliterated Bengali phrase = 17 / 5; Bengali Unicode phrase = 16 / 6; clean JSON = 42 / 17. All supplied runs passed the round-trip check. Earlier escaped-quote JSON-like input = 52 / 18; it was a different string containing literal backslashes, so compare it as a separate input rather than treating the count difference as a pure formatting effect. |

## Hands-on artifact record

| Exercise | Artifact status | Evidence | Learner evidence / mastery |
| --- | --- | --- | --- |
| AI incident assistant design | Artifact complete — merged to main | docs/ai-for-sre/labs/incident-assistant-design.md includes architecture, inputs, output contract, investigation flow, safety and acceptance criteria | Reference solution is available; no independent learner submission recorded |
| Single-neuron Python implementation | Artifact complete — merged to main; 7 tests pass locally and in CI | labs/ai-for-sre/single-neuron/neuron.py, test_neuron.py, and README include implementation, tests and run instructions | Arithmetic discussed; learner execution/independent modification not yet reported |
| Transformer architecture flow | Artifact complete — merged to main | docs/ai-for-sre/labs/transformer-flow.md includes Mermaid flow and explanation | Reference solution is available; independent learner explanation not assessed |
| Tokenization inspection | Artifact complete — merged to main via PR #4 | Lesson page, lab guide, Python source, five unit tests, requirements and README merged in commit 8d71a5efabded644b3f9bce584877d07b6278323 | Learner ran the script against five input categories, including separate escaped-quote and clean JSON variants; all supplied round-trip checks passed. Clean JSON result: 42 characters / 17 tokens; escaped-quote variant: 52 / 18. |
| Semantic runbook search | Committed on feature branch; PR validation pending | Lesson 5 page, local Sentence Transformers search script, unit tests, requirements and README added on lesson-5-embeddings-20261130 | Reference artifact only; learner has not run or independently changed the lab yet |

GitHub Actions for PR #4 passed: MkDocs strict build, all seven single-neuron tests and all five tokenization tests. A local clone/test run was not available in this session because the environment could not resolve github.com.

## Hands-on artifact completion policy

A hands-on artifact is complete when the required implementation and/or documentation is committed to the repository and its relevant checks pass.

- Coding tasks normally require runnable source, tests, and a README with commands and expected output.
- Design/reasoning tasks normally require a Markdown solution with diagrams, assumptions, trade-offs, safety and acceptance criteria.
- Mixed tasks require both code and documentation when both are necessary for reproducibility and review.
- Prefer a branch and pull request, then merge to main after review and CI. A branch-only solution is committed/in review, not merged.
- Artifact completion is tracked separately from learner mastery. A committed reference solution does not prove the learner can independently explain or implement it.

## Learning status definitions

- **Not started:** the topic has not been introduced.
- **In progress:** lesson material has been discussed or read; assessment/practice evidence is incomplete.
- **Practiced:** the learner completed an exercise and can explain the result.
- **Mastered:** the learner can independently explain, implement and pass a practical assessment.

## Next actions

1. Complete the Lesson 5 semantic runbook search lab and explain the retrieval rankings.
2. Complete the Lesson 5 knowledge check.
3. Review Lessons 1–3 answer keys, then take fresh quizzes without referring to the keys.
3. Review the answer keys for Lessons 1–3, then take fresh quizzes without referring to the key.
4. Run the single-neuron lab locally and modify the input/weights; explain the results.
5. Explain the incident-assistant and transformer-flow designs in your own words.
6. Complete Lesson 5 semantic runbook search lab and knowledge check.
