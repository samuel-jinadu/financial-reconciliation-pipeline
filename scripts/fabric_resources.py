import os

import requests
import urllib3

urllib3.disable_warnings()

BASE_URL = f"{os.getenv('FABRIC_HOST')}/v1"
WORKSPACE_NAME = os.getenv("WORKSPACE_NAME", "FinReconciliation")


def get_headers() -> dict:
    token = os.getenv("TOKEN")
    if not token or token == "null":
        raise RuntimeError("Missing TOKEN env var! Run: source ./mint-tokens.sh")
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }


def get_or_create_workspace(display_name: str = WORKSPACE_NAME) -> str:
    headers = get_headers()
    workspaces = (
        requests.get(f"{BASE_URL}/workspaces", headers=headers, verify=False)
        .json()
        .get("value", [])
    )
    for ws in workspaces:
        if ws["displayName"] == display_name:
            return ws["id"]

    resp = requests.post(
        f"{BASE_URL}/workspaces",
        headers=headers,
        json={"displayName": display_name},
        verify=False,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def get_or_create_item(workspace_id: str, display_name: str, item_type: str) -> str:
    headers = get_headers()
    items = (
        requests.get(
            f"{BASE_URL}/workspaces/{workspace_id}/items", headers=headers, verify=False
        )
        .json()
        .get("value", [])
    )
    for item in items:
        if item["displayName"] == display_name and item["type"] == item_type:
            return item["id"]

    resp = requests.post(
        f"{BASE_URL}/workspaces/{workspace_id}/items",
        headers=headers,
        json={"displayName": display_name, "type": item_type},
        verify=False,
    )
    resp.raise_for_status()
    return resp.json()["id"]


if __name__ == "__main__":
    workspace_id = get_or_create_workspace(WORKSPACE_NAME)
    get_or_create_item(workspace_id, "FinLakehouse", "Lakehouse")
    get_or_create_item(workspace_id, "FinWarehouse", "Warehouse")
    print(f"Verified workspace '{WORKSPACE_NAME}' ({workspace_id})")
