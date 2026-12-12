output "evidence_bucket" {
  value = aws_s3_bucket.evidence.bucket
}
output "kms_key_arn" {
  value = aws_kms_key.data.arn
}
output "notification_queue_url" {
  value = aws_sqs_queue.notifications.url
}
output "notification_dlq_url" {
  value = aws_sqs_queue.dlq.url
}
output "incident_events_topic_arn" {
  value = aws_sns_topic.events.arn
}
output "audit_table_name" {
  value = aws_dynamodb_table.audit.name
}
output "cognito_pool_id" {
  value = aws_cognito_user_pool.users.id
}
output "cognito_client_id" {
  value = aws_cognito_user_pool_client.spa.id
}
output "application_secret_arn" {
  value = aws_secretsmanager_secret.application.arn
}
output "evidence_validator_lambda_arn" {
  value = aws_lambda_function.evidence_validator.arn
}
output "escalation_tick_lambda_arn" {
  value = aws_lambda_function.escalation_tick.arn
}
output "sms_receipt_forwarder_lambda_arn" {
  value = aws_lambda_function.sms_receipt_forwarder.arn
}
output "api_role_arn" {
  value = aws_iam_role.api.arn
}
output "worker_role_arn" {
  value = aws_iam_role.worker.arn
}
