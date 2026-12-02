import os
import time
from pathlib import Path

import urllib3
from azure.core.credentials import AccessToken
from azure.storage.blob import BlobServiceClient
from fabric_resources import WORKSPACE_NAME, get_or_create_item, get_or_create_workspace

urllib3.disable_warnings()

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_PATH = SCRIPT_DIR.parent / "data"

ACCOUNT_URL = os.getenv("FABRIC_HOST")
STORAGE_TOKEN = os.getenv("STORAGE_TOKEN")

if not ACCOUNT_URL or not STORAGE_TOKEN:
    print("FABRIC_HOST or STORAGE_TOKEN missing!")
    exit(1)


class StaticTokenCredential:
    def __init__(self, token: str):
        self._token = token

    def get_token(self, *scopes, **kwargs) -> AccessToken:
        return AccessToken(self._token, int(time.time()) + 3600)


workspace_id = get_or_create_workspace(WORKSPACE_NAME)
lakehouse_id = get_or_create_item(workspace_id, "FinLakehouse", "Lakehouse")

try:
    blob_service_client = BlobServiceClient(
        account_url=f"{ACCOUNT_URL}/onelake",
        credential=StaticTokenCredential(STORAGE_TOKEN),
        connection_verify=False,
    )

    for path in list(DATA_PATH.glob("*.csv")) + list(DATA_PATH.glob("*.jsonl")):
        if not path.is_file():
            continue
        blob_client = blob_service_client.get_blob_client(
            container=workspace_id,
            blob=f"{lakehouse_id}/Files/{path.name}",
        )
        with open(path, "rb") as data:
            blob_client.upload_blob(data, overwrite=True)
            print(f"Successfully uploaded {path.name} to {WORKSPACE_NAME} OneLake!")
except Exception as e:
    print(f"Upload failed: {e}")
    raise
