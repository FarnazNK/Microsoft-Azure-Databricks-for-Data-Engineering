# Agentic financial data engineering workflow

Open `notebooks/agentic_workflow.py` in a Databricks Git folder and run all cells once. This notebook is an alternative to the manual financial_prices notebook, not an additional prerequisite.

## Prerequisites

- A Databricks workspace with serverless compute, permissions to create the dedicated schema `workspace.finance_quality` and managed Delta tables, and an existing writable Unity Catalog volume at `/Volumes/workspace/default/finance`.
- Both synthetic CSV files in the cloned Git repository (the notebook copies them automatically if it can resolve the Git folder). If the working directory differs, set the `repo_root` widget to the absolute Git folder path. Existing files in the landing directory are used if automatic discovery fails and no explicit root was provided.
- Access to a hosted model service supporting structured `ai_query` responses. The default is `system.ai.gpt-oss-20b`; adjust the model widget to an available service if required. Free Edition usage is quota-limited; no paid external API keys are required by this code.

## Workflow

1. The data engineer LLM chooses RUN_PIPELINE or BLOCK using input hashes. Its allowlisted execution tool ingests, validates, quarantines and calculates financial features in PySpark.
2. The QA LLM chooses RUN_TESTS or BLOCK. Its independent Python reference implementation checks counts, unique keys, metadata, prices, volumes, quarantine reasons, returns and rolling volatility against the fixture.
3. The reviewer LLM receives recorded execution and test evidence and chooses APPROVE or REJECT. A deterministic gate prevents approval if any test failed or an exception occurred. Model failures also block approval.

The role calls are bounded LLM decisions in one sequential orchestrator, not independently deployed agent endpoints or a self-modifying coding system. All tools are predefined; model-generated code and arbitrary SQL are not executed.

## Outputs

The notebook overwrites four managed demo tables in the dedicated schema on each run: bronze_prices, silver_prices, quarantine_prices and gold_price_features. Avoid concurrent executions. Tables are diagnostic outputs even on rejection; approval is recorded separately, not an atomic publication operation. Each run saves a unique JSON evidence report under the finance volume's reports directory.

Expected counts for the unchanged fixture: 198 inputs, 1 duplicate, 6 quarantined, 191 silver and 191 gold. These are fixture expectations, not hosted execution results. The QA reference implementation is deliberately limited to small fixtures.

## Automation

Once a successful interactive run is confirmed, create a single notebook task in Lakeflow Jobs pointing to agentic_workflow and use serverless compute. Configure a manual or scheduled trigger and a maximum of one concurrent run. No repeated manual table creation or individual role execution is required. Genie can query the managed tables in workspace.finance_quality, subject to permissions.

## Execution status

Source code committed; hosted Spark and model execution, model permissions, and QA outcomes have not yet been verified. No deployment into an Azure subscription or production financial system is claimed.
