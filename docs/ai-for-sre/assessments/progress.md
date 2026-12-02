# AI Engineering Learning Progress

Last reviewed: 2026-12-02

This tracker records lesson understanding, assessments and GitHub solution artifacts separately. A mentor-authored reference solution is not proof of independent learner mastery.

## Phase 1 — AI Fundamentals

| Topic | Status | Evidence so far | Next action / knowledge gap |
| --- | --- | --- | --- |
| AI vs ML vs deep learning | In progress | Introductory lesson and reference answer key documented | Complete a fresh quiz and explain examples independently |
| Traditional rules vs ML | In progress | Compared rule-based thresholding with learning patterns | Build a synthetic example and identify trade-offs |
| Training vs inference | In progress | Concepts introduced and discussed | Explain training versus inference in an architecture |
| Artificial neurons, weights and bias | In progress | Worked single-neuron calculation; implementation and tests committed | Independently modify the lab and explain the forward pass |
| Forward propagation | In progress | Formula and outputs verified by unit tests | Explain the implementation without relying on comments |
| Loss, backpropagation and gradient descent | In progress | Concepts introduced; distinction between gradient calculation and parameter update corrected | Work through a numeric gradient update |
| Overfitting and generalization | In progress | Concepts introduced | Interpret training versus validation results |
| Data drift and concept drift | In progress | Distinguished input-distribution change from changed input-target relationship | Describe monitoring signals and response |
| Transformers and RNNs | In progress | Conceptual comparison and reference flow documented | Explain sequence processing independently |
| Self-attention and Q/K/V | In progress | Attention formula and SRE analogy introduced; answer key documented | Explain Q/K/V as learned projections |
| Multi-head attention and positional information | In progress | Concepts introduced | Explain why heads and position information are useful |
| Causal masking and generation | In progress | Autoregressive generation introduced; reference flow documented | Explain causal masking independently |
| Tokens and tokenization | Practiced | Lesson 4 knowledge check: 3.7/4; learner ran the Python lab on five input categories and shared results | Mastery still requires an independent explanation of unfamiliar identifier tokenization and prompt-budget implications |
| Embeddings and vector representations | Practiced | Lesson 5 written knowledge check: 3.1/4 (2026-11-30); learner successfully ran live semantic search on 2026-12-02 using all-MiniLM-L6-v2, generated 384-dimensional embeddings, indexed five synthetic runbooks, and tested three natural-language queries. The semantically relevant runbook ranked first in all three runs. Learner explicitly identified cosine scores as ranking signals, not confidence probabilities. | Hybrid retrieval explanation assessed at 3.5/4: correctly explained that vector search alone is not dependable for exact terms and gave HTTP 503 versus 501 as an example. Refinement: embeddings may place both 5xx codes close because they are semantically related, which is exactly why exact status-code filtering/matching must preserve the literal distinction. Next, build or inspect a small hybrid retrieval implementation and verify retrieved guidance against current telemetry |

## Assessment record

| Date | Assessment | Result | Notes |
| --- | --- | --- | --- |
| 2026-11-27 | Neural-network written explanations | Provisional 3.2/4 conceptual score | Strong explanation of weights and drift; initially conflated backpropagation with gradient descent. Not a formal quiz score. |
| 2026-11-27 | Single-neuron numeric check | Arithmetic corrected and verified | Original weighted sum 0.690; after changing CPU weight to 0.20, the correct weighted sum is 0.405. |
| — | Lesson 1 multiple-choice quiz | Not submitted | Answer key is available; no score recorded |
| — | Lesson 2 multiple-choice quiz | Not submitted | Answer key is available; no score recorded |
| — | Lesson 3 multiple-choice quiz | Not submitted | Answer key is available; no score recorded |
| 2026-11-30 | Lesson 4 tokenization written knowledge check | 3.7/4 | Correct definitions of tokens, bytes, token IDs and embeddings; strong BPE explanation. Partial credit on the details of how unfamiliar identifiers are represented. |
| 2026-11-30 | Lesson 4 Python tokenization lab | Practiced | Kubernetes identifier + OOMKilled = 38 characters / 21 tokens; English incident text = 46 / 8; Latin-transliterated Bengali = 17 / 5; Bengali Unicode = 16 / 6; clean JSON = 42 / 17. All supplied runs passed round-trip checks. Escaped-quote JSON-like input = 52 / 18 because it contained literal backslashes and was a different input string. |
| 2026-11-30 | Lesson 5 embeddings written knowledge check | 3.1/4 | Correct understanding of semantic similarity and contextual/sentence embeddings. Needs precision on token versus token ID, cosine similarity as a vector measure, and why exact keyword/metadata retrieval complements semantic retrieval. Also explain that retrieved runbooks are hypotheses to verify against current telemetry. |
| 2026-12-02 | Lesson 5 live semantic-search lab — initial query | Successful; no numeric assessment score | Loaded sentence-transformers/all-MiniLM-L6-v2; embedding dimension 384; indexed five synthetic runbooks. Top three: RB-DB-001 (0.6345), RB-KAFKA-005 (0.2228), RB-MEM-002 (0.1965). Learner correctly noted that similarity scores are ranking signals, not confidence probabilities. |
| 2026-12-02 | Lesson 5 semantic paraphrase retrieval — two additional queries | Both successful; relevant runbook ranked first in both | Database query: “Application requests are failing because database connections are not being released and the connection limit is reached” → RB-DB-001 (0.7394), RB-MEM-002 (0.3498), RB-TLS-004 (0.1884). Kafka query: “Kafka consumers are falling behind and message processing latency is increasing” → RB-KAFKA-005 (0.8174), RB-HPA-003 (0.2471), RB-DB-001 (0.2077). These runs demonstrate paraphrase retrieval. Similarity values are query-specific ranking signals and should not be compared as calibrated confidence across different queries. Hugging Face unauthenticated warning was non-fatal; model loaded successfully. |
| 2026-12-02 | Lesson 5 exact-identifier semantic retrieval | Successful top-1 match; no numeric assessment score | Query `RB-DB-001` returned RB-DB-001 / Database connection pool exhaustion first (0.1783), followed by RB-MEM-002 (0.0724) and RB-KAFKA-005 (0.0025). Exact ID happened to rank first in this five-document corpus, but the lower score than natural-language paraphrase queries illustrates that vector similarity is not a reliable deterministic identifier lookup contract. Production design should combine exact ID/keyword lookup and metadata filters with vector retrieval. |
| 2026-12-02 | Lesson 5 hybrid retrieval conceptual assessment | 3.5/4 | Learner correctly stated that exact keywords may not rank reliably with vector search alone and recommended combining vector with lexical/keyword retrieval. Example: HTTP 503 versus HTTP 501. Precision correction: embeddings may consider both semantically similar as 5xx responses, but that does not mean they are interchangeable; exact status-code matching or metadata filtering must preserve the distinction. Practical hybrid implementation and merge/ranking strategy remain to be demonstrated. |

## Hands-on artifact record

| Exercise | Artifact status | Evidence | Learner evidence / mastery |
| --- | --- | --- | --- |
| AI incident assistant design | Artifact complete — merged to main | docs/ai-for-sre/labs/incident-assistant-design.md includes architecture, inputs, output contract, investigation flow, safety and acceptance criteria | Reference solution available; independent learner submission not recorded |
| Single-neuron Python implementation | Artifact complete — merged to main; 7 tests pass locally and in CI | labs/ai-for-sre/single-neuron/neuron.py, test_neuron.py and README | Arithmetic discussed; independent modification not reported |
| Transformer architecture flow | Artifact complete — merged to main | docs/ai-for-sre/labs/transformer-flow.md | Reference solution available; independent learner explanation not assessed |
| Tokenization inspection | Artifact complete — merged to main via PR #4 | Lesson page, lab guide, Python source, five unit tests, requirements and README | Learner ran five input categories; all supplied round-trip checks passed |
| Semantic runbook search | Artifact complete — merged to main via PR #5 | Lesson 5 page, CPU Sentence Transformers script, nine unit tests, requirements, lab guide and README; merge commit a56183f | Learner successfully ran live inference locally on 2026-12-02 and shared top-three rankings for three natural-language queries plus exact identifier `RB-DB-001`. Expected database and Kafka runbooks ranked first for paraphrased queries; exact ID also ranked first in this five-document corpus (0.1783). Deterministic metadata/keyword retrieval and independent code changes are not yet evidenced; no mastery claim |

GitHub Actions for PR #4 passed the strict MkDocs build, all seven single-neuron tests and all five tokenization tests. GitHub Actions for PR #5 passed the strict MkDocs build, the existing single-neuron and tokenization tests, and all nine semantic-search unit tests. The nine embeddings tests use deterministic vectors and do not download the model; live model inference is recorded separately as learner lab evidence.

## Hands-on artifact completion policy

A hands-on solution is artifact-complete when its necessary source and/or documentation is committed to the repository and relevant validation passes.

- Coding tasks normally require runnable source, tests and a README with setup/run instructions and expected output.
- Design/reasoning tasks normally require Markdown with diagrams, assumptions, trade-offs, safety and acceptance criteria.
- Mixed tasks require both code and documentation when both are needed for reproducibility and review.
- Prefer a branch and pull request, then merge to main after review and CI.
- Artifact completion is distinct from learner mastery. A committed reference solution does not prove independent implementation.

## Learning status definitions

- **Not started:** no lesson work recorded.
- **In progress:** material has been introduced or studied; practical or assessment evidence is incomplete.
- **Practiced:** the learner completed an exercise and can explain the result.
- **Mastered:** the learner can independently explain, implement and pass a practical assessment.

## Next actions

1. Implement or inspect a small hybrid-retrieval example that combines exact runbook-ID/status-code matching with vector similarity, then describe how duplicate candidates are merged and ranked (for example, reciprocal rank fusion).
2. Explain why the retrieved DB connection-pool runbook is only an investigation lead; identify current connection-pool metrics, application errors/logs, database-side connection counts and recent deployment/configuration events needed to confirm or reject it as the incident cause.
3. Take fresh Lesson 1–3 quizzes without referring to the answer keys.
4. Continue to vector databases and RAG after embeddings are practiced and assessed.
