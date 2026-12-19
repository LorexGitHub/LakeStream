terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "eu-north-1"
}

# The bucket and user already exist. `terraform import` adopts them; see README.md.
# The bucket name stays "lakestream" on purpose (see CLAUDE.md).

resource "aws_s3_bucket" "lakestream" {
  bucket = "lakestream"
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lakestream" {
  bucket = aws_s3_bucket.lakestream.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
    bucket_key_enabled = false
  }
}

resource "aws_s3_bucket_public_access_block" "lakestream" {
  bucket                  = aws_s3_bucket.lakestream.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "lakestream" {
  bucket = aws_s3_bucket.lakestream.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_iam_user" "reader" {
  name = "lakestream-databricks-reader"

  tags = {
    project = "LakeStream"
  }
}

# No aws_iam_access_key resource: it would put the secret into state.
# scripts/rotate_access_key.py creates the key and writes it to Databricks.
resource "aws_iam_user_policy" "reader" {
  name = "lakestream-read"
  user = aws_iam_user.reader.name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = "s3:ListBucket"
        Resource = aws_s3_bucket.lakestream.arn
      },
      {
        Effect   = "Allow"
        Action   = "s3:GetObject"
        Resource = "${aws_s3_bucket.lakestream.arn}/*"
      },
    ]
  })
}
