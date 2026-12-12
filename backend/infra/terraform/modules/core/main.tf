resource "aws_kms_key" "data" {
  description             = "Suraksha Net ${var.environment} data encryption"
  enable_key_rotation     = true
  deletion_window_in_days = 30
  tags                    = { Application = "suraksha-net", Environment = var.environment }
}

resource "aws_s3_bucket" "evidence" {
  bucket = "${var.name_prefix}-${var.environment}-evidence-${data.aws_caller_identity.current.account_id}"
  force_destroy = var.environment == "dev"
  tags = { Application = "suraksha-net", Environment = var.environment }
}
data "aws_caller_identity" "current" {}
resource "aws_s3_bucket_public_access_block" "evidence" {
  bucket                  = aws_s3_bucket.evidence.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_versioning" "evidence" {
  bucket = aws_s3_bucket.evidence.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "evidence" {
  bucket = aws_s3_bucket.evidence.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.data.arn
    }
    bucket_key_enabled = true
  }
}
resource "aws_s3_bucket_lifecycle_configuration" "evidence" {
  bucket = aws_s3_bucket.evidence.id
  rule {
    id     = "expire-evidence"
    status = var.retention_days == 0 ? "Disabled" : "Enabled"
    filter { prefix = "evidence/" }
    expiration { days = var.retention_days == 0 ? 3650 : var.retention_days }
    noncurrent_version_expiration { noncurrent_days = 30 }
  }
}
resource "aws_s3_bucket_policy" "tls_only" {
  bucket = aws_s3_bucket.evidence.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "DenyInsecureTransport", Effect = "Deny", Principal = "*", Action = "s3:*", Resource = [aws_s3_bucket.evidence.arn, "${aws_s3_bucket.evidence.arn}/*"], Condition = { Bool = { "aws:SecureTransport" = "false" } } }] })
}

resource "aws_sqs_queue" "dlq" {
  name                      = "${var.name_prefix}-${var.environment}-notifications-dlq"
  kms_master_key_id         = aws_kms_key.data.id
  message_retention_seconds = 1209600
}
resource "aws_sqs_queue" "notifications" {
  name                       = "${var.name_prefix}-${var.environment}-notifications"
  kms_master_key_id          = aws_kms_key.data.id
  visibility_timeout_seconds = 90
  receive_wait_time_seconds  = 20
  redrive_policy = jsonencode({ deadLetterTargetArn = aws_sqs_queue.dlq.arn, maxReceiveCount = 5 })
}
resource "aws_sns_topic" "events" {
  name              = "${var.name_prefix}-${var.environment}-incident-events"
  kms_master_key_id = aws_kms_key.data.arn
}
resource "aws_dynamodb_table" "audit" {
  name         = "${var.name_prefix}-${var.environment}-audit-events"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "incident_ref"
  range_key    = "event_key"
  attribute {
    name = "incident_ref"
    type = "S"
  }
  attribute {
    name = "event_key"
    type = "S"
  }
  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.data.arn
  }
  point_in_time_recovery {
    enabled = true
  }
}
resource "aws_cognito_user_pool" "users" {
  name                     = "${var.name_prefix}-${var.environment}"
  mfa_configuration        = "OPTIONAL"
  auto_verified_attributes = ["email"]
  username_attributes      = ["email"]
  password_policy {
    minimum_length                   = 12
    require_lowercase                = true
    require_numbers                  = true
    require_symbols                  = true
    require_uppercase                = true
    temporary_password_validity_days = 7
  }
}
resource "aws_cognito_user_pool_client" "spa" {
  name                                 = "${var.name_prefix}-${var.environment}-spa"
  user_pool_id                         = aws_cognito_user_pool.users.id
  generate_secret                      = false
  explicit_auth_flows                  = ["ALLOW_USER_PASSWORD_AUTH", "ALLOW_REFRESH_TOKEN_AUTH", "ALLOW_USER_SRP_AUTH"]
  prevent_user_existence_errors        = "ENABLED"
  access_token_validity                = 15
  id_token_validity                    = 15
  refresh_token_validity               = 30
  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "days"
  }
}
resource "aws_cognito_user_group" "roles" {
  for_each     = toset(["student", "faculty", "responder", "admin", "confidential_authority"])
  name         = each.value
  user_pool_id = aws_cognito_user_pool.users.id
  description  = "SURAKSHA NET ${each.value} claim group"
  precedence   = index(["admin", "responder", "faculty", "student", "confidential_authority"], each.value)
}
resource "aws_cloudwatch_log_group" "api" {
  name              = "/suraksha-net/${var.environment}/api"
  retention_in_days = 30
  kms_key_id        = aws_kms_key.data.arn
}

resource "aws_secretsmanager_secret" "application" {
  name                    = "${var.name_prefix}/${var.environment}/application"
  kms_key_id              = aws_kms_key.data.arn
  recovery_window_in_days = 7
}

data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda" {
  name               = "${var.name_prefix}-${var.environment}-lambda"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "lambda_workflow" {
  name = "${var.name_prefix}-${var.environment}-lambda-workflow"
  role = aws_iam_role.lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:GetObjectTagging", "s3:PutObjectTagging"]
        Resource = "${aws_s3_bucket.evidence.arn}/evidence/*"
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey"]
        Resource = aws_kms_key.data.arn
      },
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = aws_secretsmanager_secret.application.arn
      }
    ]
  })
}

data "aws_iam_policy_document" "task_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "api" {
  name               = "${var.name_prefix}-${var.environment}-api"
  assume_role_policy = data.aws_iam_policy_document.task_assume.json
}

resource "aws_iam_role_policy" "api_workflow" {
  name = "${var.name_prefix}-${var.environment}-api-workflow"
  role = aws_iam_role.api.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:GetObject", "s3:DeleteObject", "s3:PutObjectTagging"]
        Resource = "${aws_s3_bucket.evidence.arn}/evidence/*"
      },
      {
        Effect   = "Allow"
        Action   = ["sqs:SendMessage"]
        Resource = aws_sqs_queue.notifications.arn
      },
      {
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = aws_sns_topic.events.arn
      },
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = aws_secretsmanager_secret.application.arn
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey"]
        Resource = aws_kms_key.data.arn
      },
      {
        Effect   = "Allow"
        Action   = ["cloudwatch:PutMetricData"]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role" "worker" {
  name               = "${var.name_prefix}-${var.environment}-worker"
  assume_role_policy = data.aws_iam_policy_document.task_assume.json
}

resource "aws_iam_role_policy" "worker_workflow" {
  name = "${var.name_prefix}-${var.environment}-worker-workflow"
  role = aws_iam_role.worker.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:ChangeMessageVisibility", "sqs:GetQueueAttributes"]
        Resource = aws_sqs_queue.notifications.arn
      },
      {
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = aws_sns_topic.events.arn
      },
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = aws_secretsmanager_secret.application.arn
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey"]
        Resource = aws_kms_key.data.arn
      },
      {
        Effect   = "Allow"
        Action   = ["cloudwatch:PutMetricData"]
        Resource = "*"
      }
    ]
  })
}

data "archive_file" "evidence_validator" {
  type        = "zip"
  source_dir  = "${path.module}/../../../lambda/evidence_validator"
  output_path = "${path.root}/.terraform/evidence_validator.zip"
}

data "archive_file" "escalation_tick" {
  type        = "zip"
  source_dir  = "${path.module}/../../../lambda/escalation_tick"
  output_path = "${path.root}/.terraform/escalation_tick.zip"
}

data "archive_file" "sms_receipt_forwarder" {
  type        = "zip"
  source_dir  = "${path.module}/../../../lambda/sms_receipt_forwarder"
  output_path = "${path.root}/.terraform/sms_receipt_forwarder.zip"
}

resource "aws_lambda_function" "evidence_validator" {
  function_name    = "${var.name_prefix}-${var.environment}-evidence-validator"
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.evidence_validator.output_path
  source_code_hash = data.archive_file.evidence_validator.output_base64sha256
  timeout          = 30
  environment {
    variables = {}
  }
}

resource "aws_lambda_function" "escalation_tick" {
  function_name    = "${var.name_prefix}-${var.environment}-escalation-tick"
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.escalation_tick.output_path
  source_code_hash = data.archive_file.escalation_tick.output_base64sha256
  timeout          = 15
  environment {
    variables = {
      INTERNAL_TICK_URL    = "${var.internal_api_base_url}/internal/escalations/tick/"
      INTERNAL_HMAC_SECRET_ID = aws_secretsmanager_secret.application.arn
    }
  }
}

resource "aws_lambda_function" "sms_receipt_forwarder" {
  function_name    = "${var.name_prefix}-${var.environment}-sms-receipt-forwarder"
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.sms_receipt_forwarder.output_path
  source_code_hash = data.archive_file.sms_receipt_forwarder.output_base64sha256
  timeout          = 15
  environment {
    variables = {
      INTERNAL_RECEIPTS_URL = "${var.internal_api_base_url}/internal/sms-receipts/"
      INTERNAL_HMAC_SECRET_ID = aws_secretsmanager_secret.application.arn
    }
  }
}

resource "aws_lambda_permission" "evidence_s3" {
  statement_id  = "AllowEvidenceBucketInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.evidence_validator.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.evidence.arn
}

resource "aws_s3_bucket_notification" "evidence" {
  bucket = aws_s3_bucket.evidence.id
  lambda_function {
    lambda_function_arn = aws_lambda_function.evidence_validator.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "evidence/"
  }
  depends_on = [aws_lambda_permission.evidence_s3]
}

resource "aws_cloudwatch_event_rule" "escalation" {
  name                = "${var.name_prefix}-${var.environment}-escalation-tick"
  schedule_expression = "rate(1 minute)"
}

resource "aws_cloudwatch_event_target" "escalation" {
  rule      = aws_cloudwatch_event_rule.escalation.name
  target_id = "escalation-lambda"
  arn       = aws_lambda_function.escalation_tick.arn
}

resource "aws_lambda_permission" "eventbridge" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.escalation_tick.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.escalation.arn
}

resource "aws_cloudwatch_log_group" "lambda_receipts" {
  name              = "/aws/lambda/${aws_lambda_function.sms_receipt_forwarder.function_name}"
  retention_in_days = 30
  kms_key_id        = aws_kms_key.data.arn
}

resource "aws_cloudwatch_log_group" "lambda_evidence" {
  name              = "/aws/lambda/${aws_lambda_function.evidence_validator.function_name}"
  retention_in_days = 30
  kms_key_id        = aws_kms_key.data.arn
}

resource "aws_cloudwatch_log_group" "lambda_escalation" {
  name              = "/aws/lambda/${aws_lambda_function.escalation_tick.function_name}"
  retention_in_days = 30
  kms_key_id        = aws_kms_key.data.arn
}

resource "aws_cloudwatch_metric_alarm" "notification_dlq" {
  alarm_name          = "${var.name_prefix}-${var.environment}-notification-dlq"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  dimensions         = { QueueName = aws_sqs_queue.dlq.name }
  alarm_description  = "Notification DLQ contains messages."
}

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  for_each            = {
    evidence   = aws_lambda_function.evidence_validator.function_name
    escalation = aws_lambda_function.escalation_tick.function_name
    receipts   = aws_lambda_function.sms_receipt_forwarder.function_name
  }
  alarm_name          = "${var.name_prefix}-${var.environment}-${each.key}-errors"
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  dimensions          = { FunctionName = each.value }
  alarm_description   = "${each.key} Lambda invocation failed."
}

