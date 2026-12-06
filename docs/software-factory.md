# Mini agentic software factory

This is a separate workflow from the Databricks data-engineering agents. It uses runner-local Ollama (Qwen2.5-Coder 3B) and four bounded LLM roles: architect, developer, test analyst, technical reviewer. No external model API key is needed. Standard public-repository GitHub-hosted runners are used; check GitHub Actions usage and storage limits. Private repositories are refused.

## Run the pilot

1. Open an issue as a repository maintainer. Keep it public and synthetic; specify one small improvement to src/quality_rules.py and measurable acceptance criteria. Never include credentials or private data.
2. In Actions > Mini software factory > Run workflow, select main and enter the issue number.
3. The proposal job plans, proposes a complete source replacement and obtains two role-based reviews. It permits one review-driven repair. No model-supplied shell commands are executed.
4. A separate read-only validation runner creates a detached Git worktree and runs the unchanged unittest suite against the candidate. Failed tests stop publication.
5. A separate publisher creates a named worktree, applies the original proposal artifact and pushes only the authorized file on a new factory/issue-N-RUN-ATTEMPT branch. It does not execute candidate code. The run summary prints a manual pull request link.
6. Inspect the report artifact, diff and independent CI logs. Open a PR and require human review. No automatic merge or Databricks deployment.

## Repository layout

    .github/workflows/mini-factory.yml
    factory/model.py
    factory/orchestrator.py
    src/quality_rules.py
    tests/test_quality_rules.py
    tests/test_factory.py
    docs/software-factory.md
    notebooks/agentic_workflow.py
    notebooks/financial_prices.py
    notebooks/mcp_tools.py
    data/

## Git worktrees and scope

The pilot can edit only the independent Python fixture reconciliation helper; the production-style Databricks notebooks, tests, model adapter, infrastructure and workflow configuration are out of scope. The helper is a local reference implementation and is not currently imported by the hosted notebook.

The validation job uses a detached worktree. The publication job uses a fresh named branch worktree. Both clean up temporary working directories. Candidate artifacts are checked for an allowed path, regular file, original SHA-256, changed content, size and valid Python syntax.

Git worktrees share Git metadata and are not security sandboxes. Model-generated code can be unsafe; validate in a separate runner with read-only repository permissions and no production credentials. The proposal and reviewer roles use the same model, so their approval is not independent proof. Tests are intentionally small, do not prove correctness for every input, and do not certify Spark or live MCP execution. Do not expand permissions or bypass human review.

## Offline validation

Run from repository root:

    python -m unittest discover -s tests -v

The tests cover the checked-in synthetic fixture, invalid and conflicting observations, path allowlists, stale hashes, no-op changes, syntax, symlinks and size limits. Model calls and remote branch publishing require a live workflow run. No hosted factory run has yet been verified.
