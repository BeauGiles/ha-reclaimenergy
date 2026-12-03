"""Export the history Reclaim Energy keeps in its cloud database."""

import csv
from datetime import date
import os
import time
from typing import Any

import boto3

from .reclaimv2 import AWS_IDENTITY_POOL, AWS_REGION_NAME

TABLE_NAME = "rcv2_prod"
PAGE_PAUSE = 0.5


def create_client() -> Any:
    """Create a DynamoDB client with guest credentials, as the app does."""
    cognito = boto3.client("cognito-identity", region_name=AWS_REGION_NAME)
    identity = cognito.get_id(IdentityPoolId=AWS_IDENTITY_POOL)["IdentityId"]
    creds = cognito.get_credentials_for_identity(IdentityId=identity)["Credentials"]
    return boto3.client(
        "dynamodb",
        region_name=AWS_REGION_NAME,
        aws_access_key_id=creds["AccessKeyId"],
        aws_secret_access_key=creds["SecretKey"],
        aws_session_token=creds["SessionToken"],
    )


def fetch(client: Any, unique_id: str, start: date, end: date) -> tuple[list, list]:
    """Return the readings and fault log entries between two dates, inclusive."""
    query = {
        "TableName": TABLE_NAME,
        "KeyConditionExpression": "#u = :u and #d between :a and :b",
        "ExpressionAttributeNames": {"#u": "uniqueDeviceId", "#d": "datetime"},
        "ExpressionAttributeValues": {
            ":u": {"S": unique_id},
            ":a": {"S": f"{start.isoformat()}T00:00:00"},
            ":b": {"S": f"{end.isoformat()}T23:59:59"},
        },
    }
    readings: list[dict] = []
    faults: list[dict] = []
    while True:
        page = client.query(**query)
        for item in page["Items"]:
            when = item["datetime"]["S"]
            faults.extend(
                {"datetime": when, "fault": fault.get("S", "")}
                for fault in item.get("faults", {}).get("L", [])
            )
            values = {
                key: value.get("N", value.get("S"))
                for key, value in item.items()
                if key not in ("uniqueDeviceId", "datetime", "faults")
            }
            if values:
                readings.append({"datetime": when, **values})
        if not (last := page.get("LastEvaluatedKey")):
            return readings, faults
        query["ExclusiveStartKey"] = last
        time.sleep(PAGE_PAUSE)


def write_csv(path: str, columns: list[str], rows: list[dict]) -> None:
    """Write rows to a CSV file."""
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns)
        writer.writeheader()
        writer.writerows(rows)


def export(folder: str, name: str, unique_id: str, start: date, end: date) -> dict:
    """Write the history between two dates to CSV files in a folder."""
    readings, faults = fetch(create_client(), unique_id, start, end)
    os.makedirs(folder, exist_ok=True)
    stem = f"{name}_{start.isoformat()}_{end.isoformat()}"
    history_path = os.path.join(folder, f"{stem}.csv")
    faults_path = os.path.join(folder, f"{stem}_faults.csv")
    keys = {key for row in readings for key in row} - {"datetime"}
    write_csv(history_path, ["datetime", *sorted(keys)], readings)
    write_csv(faults_path, ["datetime", "fault"], faults)
    return {
        "history_file": history_path,
        "rows": len(readings),
        "faults_file": faults_path,
        "faults": len(faults),
    }
