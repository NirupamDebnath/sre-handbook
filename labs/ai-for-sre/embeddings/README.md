# Semantic runbook search lab

This lab converts synthetic SRE runbooks and a natural-language query into sentence embeddings, then ranks the runbooks using cosine similarity.

## Model and runtime

- Model: sentence-transformers/all-MiniLM-L6-v2
- Embedding size: 384 dimensions
- Inference device: CPU
- API key: not required
- Network: required initially to install dependencies and download the model files
- Language: this model is tagged as English; do not assume equivalent multilingual quality

The model has a 256 word-piece maximum sequence length by default. The lab's synthetic runbooks are short enough for this example. Long production documents need a deliberate chunking strategy.

## Disk-space and CPU-only installation

This lab uses CPU inference and does not require CUDA or NVIDIA GPU libraries. Install the CPU-only PyTorch wheel first. Otherwise, a default PyTorch install may select CUDA-enabled dependencies on Linux, which are unnecessary for this CPU lab and can consume substantial disk space.

Check available disk space before installing:

~~~bash
df -h / "$HOME" /tmp
df -i / "$HOME" /tmp
python -m pip cache info
~~~

If /tmp is a small, separate filesystem, use a temporary directory under your larger home filesystem. This does not change the permanent installation location; it only redirects temporary extraction files for these commands.

~~~bash
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
df -h "$TMPDIR"
~~~

Optionally remove cached pip downloads and wheels (this does not uninstall installed packages):

~~~bash
python -m pip cache purge
~~~

## Setup

Use Python 3.10 or later. From the repository root:

~~~bash
python -m venv .venv
source .venv/bin/activate

# Redirect temporary files to the larger home filesystem.
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"

# Install CPU-only PyTorch; this lab does not need CUDA.
python -m pip install --no-cache-dir torch \
  --index-url https://download.pytorch.org/whl/cpu

# Install the remaining pinned lab dependency.
python -m pip install --no-cache-dir \
  -r labs/ai-for-sre/embeddings/requirements.txt
~~~

On Windows PowerShell, activate the environment with:

~~~powershell
.venv\Scripts\Activate.ps1
~~~

The CPU-only PyTorch command above is for Linux CPU installations. For other platforms, use the CPU option in the official [PyTorch installation selector](https://pytorch.org/get-started/locally/).

Verify that PyTorch is installed and CUDA is not enabled:

~~~bash
python -c "import torch; print('PyTorch:', torch.__version__); print('CUDA build:', torch.version.cuda); print('CUDA available:', torch.cuda.is_available())"
~~~

Expected for this lab: PyTorch imports successfully, CUDA build is None, and CUDA availability is False.

## Run

~~~bash
python labs/ai-for-sre/embeddings/semantic_search.py
~~~

Try different wording:

~~~bash
python labs/ai-for-sre/embeddings/semantic_search.py \
  --query "Payment requests are stuck while trying to obtain a database connection"
~~~

Try another incident category:

~~~bash
python labs/ai-for-sre/embeddings/semantic_search.py \
  --query "The ingress endpoint certificate has expired"
~~~

Change the number of results:

~~~bash
python labs/ai-for-sre/embeddings/semantic_search.py \
  --query "Consumers are falling behind on messages" \
  --top-k 5
~~~

The script prints the query, model, embedding dimension and top-k runbooks with cosine similarity scores. The exact ranking and scores depend on the model files and runtime.

## Tests

The unit tests do not load the embedding model or require network access:

~~~bash
python -m unittest discover \
  -s labs/ai-for-sre/embeddings \
  -p 'test_*.py' \
  -v
~~~

The tests cover cosine similarity, dimension mismatch, zero vectors and ranking order using tiny, deterministic vectors.

## Code structure

- cosine_similarity: pure-Python cosine similarity implementation.
- rank_documents: ranks already-computed vectors against synthetic runbook records.
- run_search: loads Sentence Transformers, embeds the query and runbooks, and displays results.

## Production considerations

- Embed queries and documents with a compatible model, preprocessing and vector dimension.
- Version the model and re-embed the index when changing incompatible embedding models.
- Use metadata filters and access-control checks before returning documents.
- Exact IDs, error codes, version strings and numeric settings may need keyword or structured filters.
- Similarity is not a probability and must be evaluated against labelled relevance examples.
- A cross-encoder can rerank a small candidate set if latency and compute budgets allow.
- Do not treat retrieved text as proof of an incident's root cause.

## Safety

All runbooks are synthetic. Do not use employer-confidential content, production logs, customer data, credentials, secrets or proprietary source code.
