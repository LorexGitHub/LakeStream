import {
  to = aws_s3_bucket.lakestream
  id = "lakestream"
}

import {
  to = aws_s3_bucket_server_side_encryption_configuration.lakestream
  id = "lakestream"
}

import {
  to = aws_s3_bucket_public_access_block.lakestream
  id = "lakestream"
}

import {
  to = aws_s3_bucket_ownership_controls.lakestream
  id = "lakestream"
}

import {
  to = aws_iam_user.reader
  id = "lakestream-databricks-reader"
}

import {
  to = aws_iam_user_policy.reader
  id = "lakestream-databricks-reader:lakestream-read"
}
