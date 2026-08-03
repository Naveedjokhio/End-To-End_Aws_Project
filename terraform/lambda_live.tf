data "archive_file" "lambda_live_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda_live"
  output_path = "${path.module}/build/lambda_live.zip"
  excludes    = ["requirements.txt"]
}

resource "aws_lambda_function" "live" {
  function_name    = "${var.project_name}-live"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  timeout          = 30
  filename         = data.archive_file.lambda_live_zip.output_path
  source_code_hash = data.archive_file.lambda_live_zip.output_base64sha256

  environment {
    variables = {
      S3_BUCKET            = aws_s3_bucket.raw_data.bucket
      CRICKET_API_KEY      = var.cricket_api_key
      CRICKET_API_BASE_URL = var.cricket_api_base_url
    }
  }
}

# Har 1 minute poll karega — DISABLED by default rakha hai taake free tier
# requests waste na hon. Match k time AWS console/CLI se manually enable karo:
#   aws events enable-rule --name cricket-pipeline-live-poll
resource "aws_cloudwatch_event_rule" "live_poll" {
  name                = "${var.project_name}-live-poll"
  schedule_expression = "rate(1 minute)"
  state               = "DISABLED"
}

resource "aws_cloudwatch_event_target" "live_poll_target" {
  rule = aws_cloudwatch_event_rule.live_poll.name
  arn  = aws_lambda_function.live.arn
}

resource "aws_lambda_permission" "allow_eventbridge_live" {
  statement_id  = "AllowExecutionFromEventBridgeLive"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.live.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.live_poll.arn
}
