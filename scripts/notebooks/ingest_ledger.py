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

path = "abfss://${WORKSPACE_ID}@://microsoft.com{LAKEHOUSE_ID}/Files/ledger_entries.json"

df = spark.read.option("multiLine", True).json(path)
df.write.format("delta").mode("overwrite").saveAsTable("BronzeLedger")
