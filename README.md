# Automated Financial Reconciliation Pipeline (Microsoft Fabric Local)

An end-to-end financial data reconciliation pipeline built on the local **Microsoft Fabric Emulator** (`fabric-emulator`). The project ingests payment gateway records (CSV) and internal ledger entries (JSONL) into a Lakehouse Bronze layer, runs cross-database T-SQL reconciliation in a Data Warehouse Silver layer, and flags amount mismatches and missing transactions.

---

## Architecture & Data Flow

```text
  data/gateway_payments.csv ──┐
                              ├──▶ [ OneLake: FinLakehouse/Files ]
  data/ledger_entries.jsonl ──┘               │
                                              ▼
                       ┌─────────────────────────────────────────────┐
                       │       Fabric Data Pipeline (Ingest)         │
                       ├──────────────────────┬──────────────────────┤
                       │  Copy Activity       │  TridentNotebook     │
                       │  (gateway_payments)  │  (IngestLedger)      │
                       └──────────┬───────────┴──────────┬───────────┘
                                  ▼                      ▼
                       [ BronzeGateway ]       [ BronzeLedger ]
                         (Delta Table)           (Delta Table)
                                  │                      │
                                  └──────────┬───────────┘
                                             ▼
                                  ┌─────────────────────┐
                                  │   Script Activity   │
                                  │ (T-SQL Reconcile)   │
                                  └──────────┬──────────┘
                                             ▼
                         [ FinWarehouse (Silver Layer Tables) ]
                          ├── dbo.ReconciledTransactions
                          └── dbo.Discrepancies
```

### Key Components
* **Bronze Layer (`FinLakehouse`)**:
  * `BronzeGateway`: Ingested from `gateway_payments.csv` via a native Fabric `Copy` activity (`LakehouseTableSink`).
  * `BronzeLedger`: Ingested from `ledger_entries.jsonl` via a PySpark `TridentNotebook` (`IngestLedger`) running on Sail / Spark Connect.
* **Silver Layer (`FinWarehouse`)**:
  * `dbo.ReconciledTransactions`: Performs a `FULL OUTER JOIN` across `BronzeGateway` and `BronzeLedger`, classifying rows as `Matched`, `Amount Mismatch`, `Missing in Gateway`, or `Missing in Ledger`.
  * `dbo.Discrepancies`: Captures non-matching transactions and calculates net dollar exposure (`GatewayAmount - LedgerAmount`).

---

## Project Structure

```text
.
├── .devcontainer/
│   ├── devcontainer.json          # Dev Container config with forwarded emulator ports
│   └── install.sh                 # Post-create setup for uv & fabric-emulator
├── data/
│   ├── gateway_payments.csv       # Sample payment gateway transactions
│   └── ledger_entries.jsonl       # Sample internal accounting ledger entries
├── scripts/
│   ├── config/
│   │   └── pipeline.yaml          # Fabric Data Pipeline definition template
│   ├── notebooks/
│   │   └── ingest_ledger.py       # PySpark notebook for JSONL -> Delta ingestion
│   ├── .env                       # Local OAuth/Fabric emulator credentials & hosts
│   ├── create_silver_tables.py    # DDL script to initialize FinWarehouse tables
│   ├── fabric_resources.py        # Idempotent workspace & item provisioning helpers
│   ├── mint-tokens.sh             # Fetches Fabric, OneLake Storage, and SQL tokens
│   ├── orchestrate.sh             # End-to-end execution script
│   ├── run_pipeline.py            # Updates definitions, triggers pipeline & polls status
│   ├── upload_data.py             # Uploads raw files to OneLake via GUID paths
│   └── verify_pipeline.py         # Queries Bronze & Silver tables to report exposure
├── pyproject.toml                 # Python 3.12+ dependencies managed via uv
└── setup.sh                       # Standalone bootstrap script
```

---

## Prerequisites & Setup

### 1. Environment Requirements
* **Python:** `>= 3.12` managed with [`uv`](https://astral.sh)
* **Docker:** Required to run `fabric-emulator` services (`fabric-emulator`, `entra-emulator`, `sail`, `spark-agent`, and `sqlserver`).
* **Hardware Note:** If running on an 8 GB / 2-core environment (such as GitHub Codespaces), start the emulator with `PROFILE=""` to avoid OOM kills from optional `airflow` and `governance` containers.

### 2. Installation
If using **VS Code Dev Containers / GitHub Codespaces**, `.devcontainer/install.sh` runs automatically. Otherwise, run:

```bash
bash setup.sh
```

Ensure the emulator stack is healthy before running the pipeline:

```bash
cd ~/fabric-emulator
make up PROFILE=""
make status
```

---

## Running the Pipeline

Execute the full orchestration workflow from the root directory:

```bash
bash scripts/orchestrate.sh
```

`orchestrate.sh` performs the following steps in sequence:
1. **Token Minting (`mint-tokens.sh`)**: Acquires bearer tokens for Fabric REST APIs (`TOKEN`), OneLake (`STORAGE_TOKEN`), and T-SQL endpoints (`SQL_TOKEN`).
2. **Resource Provisioning (`fabric_resources.py`)**: Creates the `FinReconciliation` workspace, `FinLakehouse`, and `FinWarehouse`.
3. **Silver Schema Setup (`create_silver_tables.py`)**: Creates `dbo.ReconciledTransactions` and `dbo.Discrepancies` in `FinWarehouse`.
4. **Data Upload (`upload_data.py`)**: Uploads `.csv` and `.jsonl` files into `{workspace_id}/{lakehouse_id}/Files/`.
5. **Pipeline Execution (`run_pipeline.py`)**: Renders and deploys the notebook and pipeline definitions, triggers a pipeline run, and polls until completion.
6. **Verification (`verify_pipeline.py`)**: Reflects Delta tables to the Lakehouse SQL endpoint and prints row counts, reconciliation statuses, and total dollar exposure.

---

## Sample Reconciliation Output

Using the bundled sample datasets (`TXN-1001` through `TXN-1004` and `TXN-9999`), running `verify_pipeline.py` produces:

* **Matched (`2`)**: `TXN-1001` ($150.00), `TXN-1002` ($250.00)
* **Amount Mismatch (`1`)**: `TXN-1003` (Gateway: `75.50` vs. Ledger: `75.00` | Diff: `$0.50`)
* **Missing in Ledger (`1`)**: `TXN-1004` (Gateway: `400.00` vs. Ledger: `NULL` | Diff: `$400.00`)
* **Missing in Gateway (`1`)**: `TXN-9999` (Gateway: `NULL` vs. Ledger: `500.00` | Diff: `-$500.00`)
* **Total Dollar Exposure**: `$900.50`

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
