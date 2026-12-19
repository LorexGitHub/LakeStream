"""Create a new access key for the read-only IAM user and store it in the
Databricks secret scope `aws` (keys `key_id` and `secret`).

The key never touches Terraform state. Order: create the new key, write it to
Databricks, then delete the old keys, so a failure leaves a working key behind.

Needs AWS credentials able to manage the user's keys, and the Databricks CLI
logged in. Run: python terraform/rotate_access_key.py
"""

import json
import subprocess
import sys

USER = "lakestream-databricks-reader"
SCOPE = "aws"
MAX_KEYS = 2  # AWS allows two access keys per IAM user


def run(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def put_secret(key, value):
    # --string-value would expose the secret in the process list; read stdin instead.
    subprocess.run(
        ["databricks", "secrets", "put-secret", SCOPE, key],
        input=value,
        check=True,
        capture_output=True,
        text=True,
    )


def main():
    old = json.loads(run("aws", "iam", "list-access-keys", "--user-name", USER, "--output", "json"))[
        "AccessKeyMetadata"
    ]
    if len(old) >= MAX_KEYS:
        sys.exit(f"{USER} already has {MAX_KEYS} access keys; delete one first.")

    new = json.loads(run("aws", "iam", "create-access-key", "--user-name", USER, "--output", "json"))["AccessKey"]
    put_secret("key_id", new["AccessKeyId"])
    put_secret("secret", new["SecretAccessKey"])

    for k in old:
        run("aws", "iam", "delete-access-key", "--user-name", USER, "--access-key-id", k["AccessKeyId"])
    print(f"Rotated: new key {new['AccessKeyId']}, removed {len(old)} old key(s).")


if __name__ == "__main__":
    main()
