import base64
import json
import time
from pathlib import Path
from string import Template
import os

import requests
import yaml
from fabric_resources import (
    BASE_URL,
    WORKSPACE_NAME,
    get_headers,
    get_or_create_item,
    get_or_create_workspace,
)


def render_template(file_path: Path, **variables) -> str:
    raw = file_path.read_text(encoding="utf-8")
    return Template(raw).substitute(**variables)


def b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("utf-8")


headers = get_headers()
SCRIPT_DIR = Path(__file__).resolve().parent
PIPELINE_YAML_PATH = SCRIPT_DIR / "config" / "pipeline.yaml"
NOTEBOOK_PY_PATH = SCRIPT_DIR / "notebooks" / "ingest_ledger.py"

workspace_id = get_or_create_workspace(WORKSPACE_NAME)
lakehouse_id = get_or_create_item(workspace_id, "FinLakehouse", "Lakehouse")
warehouse_id = get_or_create_item(workspace_id, "FinWarehouse", "Warehouse")
notebook_id = get_or_create_item(workspace_id, "IngestLedger", "Notebook")
pipeline_id = get_or_create_item(workspace_id, "Ingest Pipeline", "DataPipeline")

TOKEN = os.getenv("TOKEN")

# 1. Update Notebook Definition
nb_code = render_template(
    NOTEBOOK_PY_PATH,
    WORKSPACE_ID=workspace_id,
    LAKEHOUSE_ID=lakehouse_id,
)
platform_meta = json.dumps(
    {
        "version": "2.0",
        "$schema": "https://microsoft.com",
        "config": {"logicalId": "11111111-2222-3333-4444-555555555555"},
        "metadata": {"type": "Notebook", "displayName": "IngestLedger"},
    }
)

nb_resp = requests.post(
    f"{BASE_URL}/workspaces/{workspace_id}/items/{notebook_id}/updateDefinition",
    headers=headers,
    json={
        "definition": {
            "parts": [
                {
                    "path": "notebook-content.py",
                    "payload": b64(nb_code),
                    "payloadType": "InlineBase64",
                },
                {
                    "path": ".platform",
                    "payload": b64(platform_meta),
                    "payloadType": "InlineBase64",
                },
            ]
        }
    },
    verify=False,
)
nb_resp.raise_for_status()
print("Update notebook definition:", nb_resp.status_code)

# 2. Update Pipeline Definition
lh_resp = requests.get(
    f"{BASE_URL}/workspaces/{workspace_id}/lakehouses/{lakehouse_id}",
    headers={"Authorization": f"Bearer {TOKEN}"},
    verify=False,
)
lh_resp.raise_for_status()
SQL_ENDPOINT_ID = lh_resp.json()["properties"]["sqlEndpointProperties"]["id"]
rendered_yaml = render_template(
    PIPELINE_YAML_PATH,
    WORKSPACE_ID=workspace_id,
    LAKEHOUSE_ID=lakehouse_id,
    WAREHOUSE_ID=warehouse_id,
    NOTEBOOK_ID=notebook_id,
    FABRIC_URL=BASE_URL,
    FABRIC_TOKEN=TOKEN,
    SQL_ENDPOINT_ID=SQL_ENDPOINT_ID,
)
pipeline_content = json.dumps(yaml.safe_load(rendered_yaml), indent=2)

def_resp = requests.post(
    f"{BASE_URL}/workspaces/{workspace_id}/items/{pipeline_id}/updateDefinition",
    headers=headers,
    json={
        "definition": {
            "parts": [
                {
                    "path": "pipeline-content.json",
                    "payload": b64(pipeline_content),
                    "payloadType": "InlineBase64",
                }
            ]
        }
    },
    verify=False,
)
def_resp.raise_for_status()
print("Update pipeline definition:", def_resp.status_code)

refresh_resp = requests.post(
    f"{BASE_URL}/workspaces/{workspace_id}/sqlEndpoints/{SQL_ENDPOINT_ID}/refreshMetadata",
    headers={"Authorization": f"Bearer {TOKEN}"},
    verify=False,
)
refresh_resp.raise_for_status()


# 3. Trigger and Poll Pipeline

print("Triggering Pipeline...")
resp = requests.post(
    f"{BASE_URL}/workspaces/{workspace_id}/items/{pipeline_id}/jobs/instances?jobType=Pipeline",
    headers=headers,
    verify=False,
)
resp.raise_for_status()
job_id = (
    resp.json().get("id")
    if resp.text
    else resp.headers.get("Location", "").rstrip("/").split("/")[-1]
)
print(f"Job ID: {job_id}")

status = "Running"
while status in ("Running", "NotStarted", "InProgress"):
    time.sleep(2)
    poll = requests.get(
        f"{BASE_URL}/workspaces/{workspace_id}/items/{pipeline_id}/jobs/instances/{job_id}",
        headers=headers,
        verify=False,
    ).json()
    status = poll.get("status")
    print(f"Current status: {status}")

if status == "Completed":
    print("Pipeline executed successfully!")
else:
    print(f"Pipeline failed: {poll}")
