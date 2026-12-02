# Fabric notebook source

# METADATA ********************

# META {
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "${LAKEHOUSE_ID}",
# META       "default_lakehouse_name": "FinLakehouse",
# META       "default_lakehouse_workspace_id": "${WORKSPACE_ID}"
# META     }
# META   }
# META }

# CELL ********************

landing = "abfs://${WORKSPACE_ID}@onelake.dfs.fabric.microsoft.com/${LAKEHOUSE_ID}/Files/ledger_entries.jsonl"
bronze = "abfs://${WORKSPACE_ID}@onelake.dfs.fabric.microsoft.com/${LAKEHOUSE_ID}/Tables/BronzeLedger"

df = spark.read.json(landing)
df.write.format("delta").mode("overwrite").save(bronze)
print("BronzeLedger rows:", df.count())
