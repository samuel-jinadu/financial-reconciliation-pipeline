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
    cursor = conn.cursor()

    # Source A: Payment gateway (CSV)
    cursor.execute("""
        IF OBJECT_ID('dbo.BronzeGateway', 'U') IS NULL
        CREATE TABLE dbo.BronzeGateway (
            TransactionID VARCHAR(50),
            CustomerID VARCHAR(50),
            Amount DECIMAL(12, 2),
            Currency VARCHAR(3),
            PaymentDate DATE
        )
    """)
    print("Table dbo.BronzeGateway created successfully.")

    # Source B: Internal ledger (JSON) -- camelCase to match keys
    cursor.execute("""
        IF OBJECT_ID('dbo.BronzeLedger', 'U') IS NULL
        CREATE TABLE dbo.BronzeLedger (
            transactionId VARCHAR(50),
            accountId VARCHAR(50),
            debitAmount DECIMAL(12, 2),
            postingDate DATE
        )
    """)
    print("Table dbo.BronzeLedger created successfully.")

except Exception as e:
    print(f"Database error: {e}")