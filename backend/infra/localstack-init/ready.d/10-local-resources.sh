#!/usr/bin/env bash
set -euo pipefail

awslocal kms create-key --description "SURAKSHA NET local development key" >/tmp/suraksha-localstack-kms.json
awslocal secretsmanager create-secret --name suraksha-net/local/application --secret-string '{"INTERNAL_HMAC_SECRET":"localstack-only-secret"}'
awslocal s3api create-bucket --bucket suraksha-net-evidence --region ap-south-1 --create-bucket-configuration LocationConstraint=ap-south-1
awslocal sqs create-queue --queue-name suraksha-notifications-dlq
awslocal sqs create-queue --queue-name suraksha-notifications --attributes '{"RedrivePolicy":"{\"deadLetterTargetArn\":\"arn:aws:sqs:ap-south-1:000000000000:suraksha-notifications-dlq\",\"maxReceiveCount\":\"5\"}"}'
awslocal sns create-topic --name suraksha-incident-events
awslocal dynamodb create-table \
  --table-name suraksha-audit-events \
  --attribute-definitions AttributeName=incident_ref,AttributeType=S AttributeName=event_key,AttributeType=S \
  --key-schema AttributeName=incident_ref,KeyType=HASH AttributeName=event_key,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST
