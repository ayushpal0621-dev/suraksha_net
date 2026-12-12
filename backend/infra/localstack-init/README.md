# LocalStack initialization

`ready.d/10-local-resources.sh` creates local-only KMS, Secrets Manager, S3, notification queue/DLQ, SNS event topic, and DynamoDB audit-mirror resources when LocalStack becomes ready. These are local-only resources and are not deployed AWS infrastructure. Cognito is intentionally mocked because it is not part of the free LocalStack path used by this project. Redis is provided by Docker Compose for local cache/lock experiments; PostgreSQL remains the system of record.
