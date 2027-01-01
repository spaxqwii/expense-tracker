# test_api.py
import os
import uuid

os.environ.setdefault("DYNAMODB_ENDPOINT", "http://localhost:8000")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "local")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "local")
os.environ.setdefault("AWS_DEFAULT_REGION", "eu-west-1")

import boto3
from fastapi.testclient import TestClient
from main import app

TABLE_NAME = "expenses"
PARTITION_KEY = "id"  # assumed from dynamo_db.py; confirm against the real table later

client = TestClient(app)


def ensure_table():
    ddb = boto3.client("dynamodb", endpoint_url=os.environ["DYNAMODB_ENDPOINT"])
    existing = ddb.list_tables()["TableNames"]
    if TABLE_NAME not in existing:
        ddb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": PARTITION_KEY, "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": PARTITION_KEY, "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )


ensure_table()


def test_root_returns_message():
    response = client.get("/")
    assert response.status_code == 200
    assert "running" in response.json()["message"]


def test_create_list_delete_roundtrip():
    created = client.post("/expenses", json={
        "amount": 12.5,
        "category": "food",
        "description": "lunch",
        "date": "2027-01-01",
    })
    assert created.status_code == 200
    expense_id = created.json()["id"]

    listed = client.get("/expenses").json()
    assert any(item["id"] == expense_id for item in listed)

    deleted = client.delete(f"/expenses/{expense_id}")
    assert deleted.status_code == 200

    listed_after = client.get("/expenses").json()
    assert not any(item["id"] == expense_id for item in listed_after)