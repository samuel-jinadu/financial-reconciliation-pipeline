import os
import time

import mssql_python

os.environ["MSSQL_PYTHON_NATIVE_PROVIDER"] = "mssql-odbc"

SQL_TOKEN = os.getenv("SQL_TOKEN")
WORKSPACE_NAME = os.getenv("WORKSPACE_NAME", "FinReconciliation")

if not SQL_TOKEN:
    print("SQL_TOKEN missing!")
    exit(1)


class StaticTokenProvider:
    def __init__(self, token: str):
        self._token = token

    def get_token(self, *scopes, **kwargs):
        return type(
            "Token", (), {"token": self._token, "expires_on": int(time.time()) + 3600}
        )()


try:
    conn = mssql_python.connect(
        f"SERVER={WORKSPACE_NAME}.127.0.0.1.nip.io,1433;DATABASE=FinWarehouse;Encrypt=no;",
        token_provider=StaticTokenProvider(SQL_TOKEN),
        autocommit=True,
    )
    cur = conn.cursor()

    cur.execute("""
        IF OBJECT_ID('dbo.ReconciledTransactions', 'U') IS NULL
        CREATE TABLE dbo.ReconciledTransactions (
            TransactionID VARCHAR(50) PRIMARY KEY,
            CustomerID VARCHAR(50),
            GatewayAmount DECIMAL(12, 2),
            LedgerAmount DECIMAL(12, 2),
            Status VARCHAR(30) NOT NULL,
            ReconciledAt DATETIME DEFAULT GETDATE()
        )
    """)
    print("Table dbo.ReconciledTransactions ready.")

    cur.execute("""
        IF OBJECT_ID('dbo.Discrepancies', 'U') IS NULL
        CREATE TABLE dbo.Discrepancies (
            DiscrepancyID INT IDENTITY(1, 1) PRIMARY KEY,
            TransactionID VARCHAR(50),
            DiscrepancyType VARCHAR(30),
            ExpectedAmount DECIMAL(12, 2),
            ActualAmount DECIMAL(12, 2),
            Difference DECIMAL(12, 2),
            DetectedAt DATETIME DEFAULT GETDATE()
        )
    """)
    print("Table dbo.Discrepancies ready.")

except Exception as e:
    print(f"Database error: {e}")
