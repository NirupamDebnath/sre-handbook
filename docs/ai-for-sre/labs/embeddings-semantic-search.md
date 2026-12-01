# Semantic Runbook Search Lab

## Objective

Use a local sentence embedding model to retrieve relevant synthetic SRE runbooks from natural-language queries. Inspect the vector dimensions and similarity ranking.

## Prerequisites

- Python 3.10 or later.
- A personal Linux/macOS/Windows development environment.
- Internet access for initial package and model download.
- No model API key is required.
- Use synthetic examples only.

## Check disk space first

PyTorch can install GPU-specific dependencies on Linux when using the default package selection. This lab forces CPU inference, so CUDA libraries are not needed. Check free disk space and inode availability before package installation:

~~~bash
df -h / "$HOME" /tmp
df -i / "$HOME" /tmp
python -m pip cache info
~~~

If /tmp is a small, separate filesystem, redirect temporary installation files to your larger home filesystem:

~~~bash
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
df -h "$TMPDIR"
~~~

Optional pip cache cleanup (removes cached downloads/wheels only; it does not uninstall installed packages):

~~~bash
python -m pip cache purge
~~~

## Setup

From the repository root:

~~~bash
python -m venv .venv
source .venv/bin/activate

# Put temporary extraction files on the home filesystem.
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"

# Install CPU-only PyTorch first (Linux CPU).
python -m pip install --no-cache-dir torch \
  --index-url https://download.pytorch.org/whl/cpu

# Then install the sentence-transformers lab dependency.
python -m pip install --no-cache-dir \
  -r labs/ai-for-sre/embeddings/requirements.txt
~~~

On Windows PowerShell, activate the environment with:

~~~powershell
.venv\Scripts\Activate.ps1
~~~

For macOS or other platforms, choose CPU in the official [PyTorch installation selector](https://pytorch.org/get-started/locally/).

Verify the installation:

~~~bash
python -c "import torch; print(torch.__version__); print('CUDA build:', torch.version.cuda); print('CUDA available:', torch.cuda.is_available())"
~~~

For this lab on CPU, CUDA build should be None and CUDA availability should be False.

## Run the search

~~~bash
python labs/ai-for-sre/embeddings/semantic_search.py
~~~

Try a semantic paraphrase:

~~~bash
python labs/ai-for-sre/embeddings/semantic_search.py \
  --query "Payment requests are stuck while trying to obtain a database connection"
~~~

Try a different issue:

~~~bash
python labs/ai-for-sre/embeddings/semantic_search.py \
  --query "The ingress endpoint certificate has expired"
~~~

The initial run downloads sentence-transformers/all-MiniLM-L6-v2 from Hugging Face. The lab forces CPU inference and uses a small English sentence embedding model. It does not call an external inference API.

## Experiments

1. Run the default query.
2. Query with different wording from the database connection runbook.
3. Query for OOMKilled or TLS expiry and inspect the top result.
4. Add one synthetic runbook in the source and query for its subject.
5. Record the top three runbooks and scores for every query.

Do not assume a specific score threshold or treat a similarity score as a confidence probability. Evaluate whether the retrieved document actually contains useful evidence.

## Questions

- What is the embedding vector dimension reported by the script?
- Did a paraphrased database query retrieve the same runbook near the top?
- Which query returned a different runbook at rank one?
- What can cause semantically similar but operationally incorrect retrieval?
- Which fields would you match with exact keyword or metadata filtering rather than embeddings?

## Acceptance criteria

- The program runs locally on CPU and displays the vector dimension and top-k runbook ranking.
- All standard-library unit tests pass.
- The learner provides a short Markdown record with at least three queries, their top results and observations.
- The learner explains why the similarity score is not a probability and why exact identifiers need complementary retrieval.

## Implementation

- [Python source and unit tests](https://github.com/NirupamDebnath/sre-handbook/tree/main/labs/ai-for-sre/embeddings)
- [README](https://github.com/NirupamDebnath/sre-handbook/blob/main/labs/ai-for-sre/embeddings/README.md)

## Safety

The runbooks are synthetic. Never embed private production logs, employer-confidential documents, customer information, credentials, secrets or proprietary source code. Apply document authorization before retrieval in any real system.
