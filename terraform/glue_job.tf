# Glue ETL script ko S3 pe upload karo (Glue job wahan se script padhta hai)
resource "aws_s3_object" "glue_script" {
  bucket = aws_s3_bucket.raw_data.bucket
  key    = "scripts/raw_to_processed.py"
  source = "${path.module}/../glue_jobs/raw_to_processed.py"
  etag   = filemd5("${path.module}/../glue_jobs/raw_to_processed.py")
}

resource "aws_glue_job" "raw_to_processed" {
  name     = "${var.project_name}-raw-to-processed"
  role_arn = aws_iam_role.glue_role.arn

  command {
    name            = "glueetl"
    script_location = "s3://${aws_s3_bucket.raw_data.bucket}/scripts/raw_to_processed.py"
    python_version  = "3"
  }

  default_arguments = {
    "--S3_BUCKET"                        = aws_s3_bucket.raw_data.bucket
    "--job-language"                     = "python"
    "--TempDir"                          = "s3://${aws_s3_bucket.raw_data.bucket}/glue-temp/"
    "--enable-metrics"                   = "true"
    "--enable-continuous-cloudwatch-log" = "true"
  }

  glue_version      = "4.0"
  worker_type       = "G.1X"
  number_of_workers = 2
  timeout           = 15
}