"""S3 event validator; marks evidence private objects with a validation tag."""

import boto3

MAX_BYTES = 5 * 1024 * 1024


def validate_bytes(data: bytes) -> bool:
    if not data or len(data) > MAX_BYTES:
        return False
    return data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG\r\n\x1a\n")


def handler(event, context):
    s3 = boto3.client("s3")
    results = []
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = record["s3"]["object"]["key"]
        response = s3.get_object(Bucket=bucket, Key=key)
        data = response["Body"].read(MAX_BYTES + 1)
        valid = validate_bytes(data)
        s3.put_object_tagging(
            Bucket=bucket,
            Key=key,
            Tagging={"TagSet": [{"Key": "validated", "Value": str(valid).lower()}]},
        )
        results.append({"bucket": bucket, "key": key, "validated": valid})
    return {"results": results}
