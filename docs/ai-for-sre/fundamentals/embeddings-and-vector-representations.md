# Embeddings and Vector Representations

## Learning objectives

- Explain what an embedding is and distinguish token IDs, token embeddings, contextual token representations and sentence embeddings.
- Understand why embeddings are dense vectors of floating-point values.
- Explain semantic similarity and cosine similarity.
- Describe the semantic retrieval flow used by a RAG-based SRE assistant.
- Build a small semantic search over synthetic runbooks using a local sentence embedding model.

## 1. What is an embedding?

A token ID is a discrete integer that identifies an entry in a tokenizer vocabulary. The integer itself does not express meaning.

An **embedding** is a learned vector representation: a list of floating-point numbers. An illustrative vector might be:

\[
\text{database} \rightarrow [0.21,\,-0.43,\,0.78,\,0.15]
\]

These coordinates are not human-assigned labels such as database-ness or networking-ness. They are model parameters and representations shaped by training. Useful embedding models place inputs with related meanings closer together in a learned vector space.

Real embeddings can have hundreds or thousands of dimensions. The all-MiniLM-L6-v2 sentence embedding model produces 384-dimensional dense vectors. Its model card describes the model as intended for semantic search, clustering and sentence similarity.

## 2. Why vectors?

A vector gives the model a numerical representation that can be compared mathematically. In a conceptual two-dimensional map, related concepts might be located near one another:

~~~text
                 DB connection pool
                    •  •
       DB timeout •

                                                  • Memory pressure
                                                       • OOMKilled

              • TLS certificate                 • Expiry
~~~

This is only an illustration. Real sentence embeddings occupy high-dimensional spaces, and no single coordinate should be interpreted as a clean human-readable concept.

A model learns a geometry that makes useful relationships measurable. A vector is a fixed-length list; two vectors from the same embedding space can be compared using a distance or similarity function.

## 3. Token embeddings versus sentence embeddings

These terms are related but different:

| Representation | Meaning |
| --- | --- |
| Token ID | Integer identifying a token in a tokenizer vocabulary |
| Token embedding | Learned vector associated with a token ID, used as an input representation |
| Contextual token representation | Vector after transformer layers have processed a token with surrounding context |
| Sentence embedding | One fixed-size vector representing a complete sentence or passage |

A typical sentence embedding flow is:

~~~mermaid
flowchart TD
    A[Input sentence or passage] --> B[Tokenizer]
    B --> C[Token IDs]
    C --> D[Token embedding lookup]
    D --> E[Transformer layers]
    E --> F[Contextual token vectors]
    F --> G[Pooling]
    G --> H[One sentence embedding vector]
~~~

The model may use mean pooling, a special token or another pooling strategy. The right process depends on the model architecture. The all-MiniLM-L6-v2 model card documents mean pooling over contextual token embeddings.

## 4. What does semantic similarity mean?

Consider these two synthetic incident descriptions:

- "Database connection pool exhausted; requests are waiting for a connection."
- "Payment API calls are timing out while opening database connections."

The wording is different, but the underlying subject is related. A sentence embedding model can encode both as vectors that are relatively close.

Compare that with:

- "The TLS certificate for the ingress endpoint has expired."

This is a different operational topic and should generally be farther away in the embedding space.

Embeddings do not understand incidents exactly as an SRE does. They encode patterns learned during training. Retrieval quality must be measured against representative queries and relevant documents.

## 5. Cosine similarity

Cosine similarity measures the angle between two vectors:

\[
\operatorname{cosine}(A,B)=
\frac{A\cdot B}{\lVert A\rVert\lVert B\rVert}
\]

where:

- \(A\cdot B\) is the dot product.
- \(\lVert A\rVert\) and \(\lVert B\rVert\) are vector magnitudes (Euclidean norms).

For non-zero vectors, the score ranges from -1 to 1:

- Near 1: vectors point in similar directions.
- Near 0: vectors are orthogonal.
- Near -1: vectors point in opposing directions.

A simple two-dimensional worked example:

\[
A=[1,0],\quad B=[0.8,0.6]
\]

\[
A\cdot B=0.8,\quad \lVert A\rVert=1,\quad \lVert B\rVert=1
\]

\[
\operatorname{cosine}(A,B)=0.8
\]

This is a mathematical illustration, not a score produced by a language model.

**Important:** A cosine similarity of 0.8 does not mean an 80% probability that two texts are equivalent. There is no universal threshold that works for every model, dataset and retrieval task. Calibrate thresholds and top-k behavior using an evaluation set.

## 6. Semantic search for SRE runbooks

A basic embedding-based retrieval system works as follows:

~~~mermaid
flowchart TD
    subgraph INDEX["Offline indexing"]
        R[Runbook documents] --> C[Chunking and metadata]
        C --> E[Embedding model]
        E --> V[(Vector index)]
    end
    subgraph QUERY["Online query"]
        Q[Engineer question] --> QE[Same embedding model]
        QE --> S[Similarity search]
        V --> S
        S --> K[Top-k relevant chunks]
        K --> G[LLM with retrieved context]
        G --> A[Evidence-linked answer]
    end
~~~

1. Collect approved runbook documents.
2. Split long documents into useful chunks and preserve source metadata.
3. Generate an embedding for every chunk.
4. Store vectors with the source ID, title, version and access-control metadata.
5. Embed an incoming query using the compatible model and preprocessing.
6. Retrieve the nearest chunks by similarity.
7. Pass selected evidence to the LLM, which drafts an answer with citations to the source material.

The query and documents must use compatible embedding models, vector dimensions and preprocessing. If the embedding model changes, the index normally needs to be re-embedded. Never compare unrelated vector spaces just because their dimensions happen to match.

## 7. SRE example

An engineer asks:

> Why are payment requests waiting and timing out when trying to open database connections?

The runbook may say:

> When the database connection pool is exhausted, application workers wait for available connections. Inspect active connection count, pool maximum, connection acquisition latency and database saturation.

A semantic retrieval system can rank this runbook highly even though the exact phrase "pool exhausted" does not appear in the question.

That is retrieval, not root-cause proof. The assistant still needs current telemetry and incident evidence to decide whether the runbook applies to this incident.

## 8. A local model for the lab

This lesson uses sentence-transformers/all-MiniLM-L6-v2:

- It produces 384-dimensional sentence vectors.
- Its model card lists the Apache-2.0 license.
- The model card notes that inputs longer than 256 word pieces are truncated by default.
- It is an English model, so do not assume equivalent quality for Bengali or other languages.

The lab runs on CPU and does not need an API key. The first run downloads the Python dependencies and model files; network access is needed for that initial setup. Sentence Transformers documents fixed-size embeddings and similarity-based retrieval, and provides this model as a quickstart example.

## 9. Limitations and production trade-offs

- Embedding similarity is not factual verification or proof of root cause.
- An embedding model may confuse operationally important distinctions such as HTTP 401 versus 403, version strings, hostnames or numeric thresholds.
- Exact identifiers, error codes and configuration values are often better handled by lexical search or metadata filters.
- A hybrid system can combine keyword/BM25 retrieval with dense vector retrieval.
- A bi-encoder is efficient for retrieving candidates; a cross-encoder can rerank a small top-k set with more pairwise computation.
- Very long documents should be chunked carefully. Chunk size affects retrieval precision and context coverage.
- Enforce authorization before content is returned to the model. A vector match must never bypass runbook permissions.
- Similarity scores, thresholds, recall@k and precision@k must be evaluated on representative data.

## Knowledge check

1. What is an embedding, and how is it different from a token ID?
2. Explain the difference between a token embedding, a contextual token representation and a sentence embedding.
3. Why can two different sentences be close in embedding space?
4. What does cosine similarity measure? What does a score of 0.8 not mean?
5. Why must a query and document vectors come from compatible embedding models?
6. Why might an SRE knowledge assistant need both vector search and keyword search?
7. Why is a highly similar runbook not proof of the current incident's root cause?

## Hands-on assignment

Complete the [Semantic Runbook Search Lab](../labs/embeddings-semantic-search.md):

1. Install the local CPU dependencies and run the synthetic runbook search.
2. Observe the vector dimension and top-k ranking.
3. Change the query to a semantic paraphrase that does not reuse the runbook's exact phrase.
4. Change the query to an unrelated TLS or OOMKilled problem and compare the ranking.
5. Explain when keyword search or exact metadata filters should complement vector search.
6. Add one new synthetic runbook and test a query that should retrieve it.

Use synthetic documents only. Never embed company-confidential runbooks, production logs, credentials or proprietary code in an unapproved environment.

## Further learning resources

| Resource | Creator | Difficulty | Suggested time / objective |
| --- | --- | --- | --- |
| [Transformers, the tech behind LLMs — Chapter 5](https://www.3blue1brown.com/lessons/gpt/) | 3Blue1Brown, Grant Sanderson | Beginner | About 25–30 minutes; visual explanation of token vectors and embeddings |
| [Sentence Transformers Quickstart](https://www.sbert.net/docs/quickstart.html) | Sentence Transformers / Hugging Face | Beginner–Intermediate | About 15–20 minutes; encode sentences and calculate similarities |
| [all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | Sentence Transformers | Intermediate | About 10–15 minutes; inspect dimensions, pooling, intended uses and limits |
| [Vector embeddings guide](https://developers.openai.com/api/docs/guides/embeddings) | OpenAI | Beginner–Intermediate | About 15–20 minutes; embedding uses, semantic search and cosine similarity |

Suggested order: watch the visual introduction, read the Sentence Transformers quickstart, then run the lab. Time estimates are study estimates, not official course durations.

## References

- [Sentence Transformers Quickstart](https://www.sbert.net/docs/quickstart.html)
- [Sentence Transformers Usage](https://www.sbert.net/docs/sentence_transformer/usage/usage.html)
- [all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
- [OpenAI Vector Embeddings Guide](https://developers.openai.com/api/docs/guides/embeddings)

## Progress

**Status: In progress.** Embeddings, vector similarity and semantic retrieval have been introduced. The learner's knowledge check and runbook search lab remain to be completed.
