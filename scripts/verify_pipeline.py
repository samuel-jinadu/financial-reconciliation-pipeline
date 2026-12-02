import os, time, mssql_python
os.environ["MSSQL_PYTHON_NATIVE_PROVIDER"] = "mssql-odbc"

SQL_TOKEN = os.getenv("SQL_TOKEN")
WORKSPACE_NAME = os.getenv("WORKSPACE_NAME", "FinReconciliation")

class StaticTokenProvider:
    def __init__(self, t): self._token = t
    def get_token(self, *a, **k):
        return type("Token", (), {"token": self._token, "expires_on": int(time.time()) + 3600})()

conn = mssql_python.connect(
    f"SERVER={WORKSPACE_NAME}.127.0.0.1.nip.io,1433;DATABASE=FinWarehouse;Encrypt=no;",
    token_provider=StaticTokenProvider(SQL_TOKEN),
    autocommit=True,
)
cur = conn.cursor()

print("=== BronzeGateway (from CSV) ===")
cur.execute("SELECT COUNT(*) FROM dbo.BronzeGateway")
print(f"Row count: {cur.fetchone()[0]}")
cur.execute("SELECT TOP 2 * FROM dbo.BronzeGateway")
for r in cur.fetchall(): print(r)

print("\n=== BronzeLedger (from JSON) ===")
cur.execute("SELECT COUNT(*) FROM dbo.BronzeLedger")
print(f"Row count: {cur.fetchone()[0]}")
cur.execute("SELECT TOP 2 * FROM dbo.BronzeLedger")
for r in cur.fetchall(): print(r)