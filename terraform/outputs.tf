output "s3_bucket_name" {
  value = aws_s3_bucket.raw_data.bucket
}

output "batch_lambda_name" {
  value = aws_lambda_function.batch.function_name
}

output "live_lambda_name" {
  value = aws_lambda_function.live.function_name
}

output "enable_live_polling_command" {
  description = "Match k time yeh command chala kar live polling enable karo"
  value       = "aws events enable-rule --name ${aws_cloudwatch_event_rule.live_poll.name}"
}

output "disable_live_polling_command" {
  description = "Match khatam hone par yeh command chala kar live polling band karo"
  value       = "aws events disable-rule --name ${aws_cloudwatch_event_rule.live_poll.name}"
}
