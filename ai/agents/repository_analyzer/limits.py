"""Hard limits for the bounded repository-understanding pipeline."""

MAX_TREE_PATHS = 5000          # paths read from the repository tree
MAX_PATHS_TO_LLM = 300         # ranked paths shown to the LLM for selection
MAX_CANDIDATE_FILES = 12       # files whose contents are fetched
MAX_FILE_BYTES = 40 * 1024     # larger files are never downloaded
MAX_CHARS_PER_FILE = 6000      # excerpt budget per file
MAX_TOTAL_CHARS = 40_000       # total file content sent to the LLM (~10k tokens)
FETCH_CONCURRENCY = 4
