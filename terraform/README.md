# Terraform: S3 bucket and read-only IAM user

Describes the existing bucket `lakestream` (eu-north-1) and the IAM user
`lakestream-databricks-reader`. State is local and git-ignored. Nothing here
creates them: the `import` blocks in `imports.tf` adopt what exists.

```
cd terraform
terraform init
terraform plan   # first run imports; later runs must show "No changes"
terraform apply
```

Access key: Terraform does not manage it, so it never lands in state.
`python terraform/rotate_access_key.py` creates a new key, writes it to the
Databricks secret scope `aws` (`key_id`, `secret`) and deletes the old key.
