data "archive_file" "lambda_batch_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda_batch"
  output_path = "${path.module}/build/lambda_batch.zip"
  excludes    = ["requirements.txt"]
}

resource "aws_lambda_function" "batch" {
  function_name    = "${var.project_name}-batch"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  timeout          = 30
  filename         = data.archive_file.lambda_batch_zip.output_path
  source_code_hash = data.archive_file.lambda_batch_zip.output_base64sha256

  environment {
    variables = {
      S3_BUCKET            = aws_s3_bucket.raw_data.bucket
      CRICKET_API_KEY      = var.cricket_api_key
      CRICKET_API_BASE_URL = var.cricket_api_base_url
    }
  }
}

# Daily trigger — subah ek baar schedules/series/players refresh karega
resource "aws_cloudwatch_event_rule" "batch_daily" {
  name                = "${var.project_name}-batch-daily"
  schedule_expression = "rate(1 day)"
  state               = "ENABLED"
}

resource "aws_cloudwatch_event_target" "batch_daily_target" {
  rule = aws_cloudwatch_event_rule.batch_daily.name
  arn  = aws_lambda_function.batch.arn
}

resource "aws_lambda_permission" "allow_eventbridge_batch" {
  statement_id  = "AllowExecutionFromEventBridgeBatch"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.batch.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.batch_daily.arn
}
