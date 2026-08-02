# CDP (Customer Data Platform) - API Usage Guide

This guide provides examples of how to use the CDP API to manage segments, destinations, and sync jobs.

## Base URL

```
http://localhost:8000/api/v1
```

## Health Check

```bash
curl http://localhost:8000/health
```

## Segments API

### Create a Segment

```bash
curl -X POST "http://localhost:8000/api/v1/segments" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "High Value Customers",
    "description": "Customers with LTV > $1000",
    "snowflake_table": "customers",
    "snowflake_query": "SELECT customer_id, email, phone, first_name, last_name, ltv FROM customers WHERE ltv > 1000",
    "primary_key": "customer_id"
  }'
```

### List Segments

```bash
curl "http://localhost:8000/api/v1/segments"
```

### Get Segment by ID

```bash
curl "http://localhost:8000/api/v1/segments/{segment_id}"
```

### Preview Segment Data

```bash
curl "http://localhost:8000/api/v1/segments/{segment_id}/preview?limit=10"
```

### Get Segment Count

```bash
curl "http://localhost:8000/api/v1/segments/{segment_id}/count"
```

### Update Segment

```bash
curl -X PUT "http://localhost:8000/api/v1/segments/{segment_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Updated Segment Name",
    "is_active": false
  }'
```

### Delete Segment

```bash
curl -X DELETE "http://localhost:8000/api/v1/segments/{segment_id}"
```

## Destinations API

### Create SMS Destination (Twilio)

```bash
curl -X POST "http://localhost:8000/api/v1/destinations" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Production SMS",
    "destination_type": "sms_twilio",
    "config": {
      "account_sid": "ACxxxxxxxxxxxxx",
      "auth_token": "your_auth_token",
      "from_number": "+1234567890"
    }
  }'
```

### Create Email Destination (SendGrid)

```bash
curl -X POST "http://localhost:8000/api/v1/destinations" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Production Email",
    "destination_type": "esp_sendgrid",
    "config": {
      "api_key": "SG.xxxxxxxxxxxxx",
      "from_email": "noreply@example.com",
      "from_name": "CDP"
    }
  }'
```

### Create Facebook Ads Destination

```bash
curl -X POST "http://localhost:8000/api/v1/destinations" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Facebook Custom Audiences",
    "destination_type": "paid_media_facebook",
    "config": {
      "access_token": "EAABxxxxxxx",
      "ad_account_id": "act_xxxxxxxxxxx"
    }
  }'
```

### List Destinations

```bash
curl "http://localhost:8000/api/v1/destinations"
```

### Test Destination Connection

```bash
curl -X POST "http://localhost:8000/api/v1/destinations/{destination_id}/test"
```

### Update Destination

```bash
curl -X PUT "http://localhost:8000/api/v1/destinations/{destination_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Updated Destination Name",
    "is_active": false
  }'
```

### Delete Destination

```bash
curl -X DELETE "http://localhost:8000/api/v1/destinations/{destination_id}"
```

## Sync API

### Trigger a Sync Job

```bash
curl -X POST "http://localhost:8000/api/v1/sync" \
  -H "Content-Type: application/json" \
  -d '{
    "segment_id": "seg_xxxxx",
    "destination_id": "dest_xxxxx",
    "dry_run": false
  }'
```

### Get Sync Job Status

```bash
curl "http://localhost:8000/api/v1/sync/{job_id}"
```

### List Sync Jobs

```bash
curl "http://localhost:8000/api/v1/sync"
```

### List Sync Jobs for a Segment

```bash
curl "http://localhost:8000/api/v1/sync?segment_id=seg_xxxxx"
```

### Cancel a Sync Job

```bash
curl -X POST "http://localhost:8000/api/v1/sync/{job_id}/cancel"
```

### Get Sync Statistics

```bash
curl "http://localhost:8000/api/v1/sync/stats"
```

## Example Workflow

### 1. Create a Customer Segment

```bash
# Create segment
SEGMENT_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/segments" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Churned Users",
    "description": "Users who have not logged in for 30 days",
    "snowflake_table": "users",
    "snowflake_query": "SELECT user_id, email, phone, username FROM users WHERE last_login < DATEADD(day, -30, CURRENT_DATE())",
    "primary_key": "user_id"
  }')

SEGMENT_ID=$(echo $SEGMENT_RESPONSE | jq -r '.id')
echo "Created segment: $SEGMENT_ID"
```

### 2. Create an Email Destination

```bash
DEST_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/destinations" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Re-engagement Campaign",
    "destination_type": "esp_sendgrid",
    "config": {
      "api_key": "SG.xxxxxxxxxxxxx",
      "from_email": "marketing@example.com",
      "from_name": "Example Corp"
    }
  }')

DEST_ID=$(echo $DEST_RESPONSE | jq -r '.id')
echo "Created destination: $DEST_ID"
```

### 3. Test the Destination

```bash
curl -X POST "http://localhost:8000/api/v1/destinations/$DEST_ID/test"
```

### 4. Preview Segment Data

```bash
curl "http://localhost:8000/api/v1/segments/$SEGMENT_ID/preview?limit=5"
```

### 5. Trigger a Dry Run Sync

```bash
curl -X POST "http://localhost:8000/api/v1/sync" \
  -H "Content-Type: application/json" \
  -d "{
    \"segment_id\": \"$SEGMENT_ID\",
    \"destination_id\": \"$DEST_ID\",
    \"dry_run\": true
  }"
```

### 6. Execute the Real Sync

```bash
SYNC_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/sync" \
  -H "Content-Type: application/json" \
  -d "{
    \"segment_id\": \"$SEGMENT_ID\",
    \"destination_id\": \"$DEST_ID\",
    \"dry_run\": false
  }")

JOB_ID=$(echo $SYNC_RESPONSE | jq -r '.job_id')
echo "Sync job created: $JOB_ID"
```

### 7. Monitor Sync Progress

```bash
# Poll until complete
while true; do
  STATUS=$(curl -s "http://localhost:8000/api/v1/sync/$JOB_ID" | jq -r '.status')
  echo "Job status: $STATUS"
  
  if [ "$STATUS" = "completed" ] || [ "$STATUS" = "failed" ]; then
    break
  fi
  
  sleep 5
done

# Get final results
curl "http://localhost:8000/api/v1/sync/$JOB_ID"
```

## Monitoring

### Prometheus Metrics

Access metrics at: `http://localhost:9090`

Key metrics:
- `cdp_requests_total`: Total number of API requests
- `cdp_request_latency_seconds`: Request latency histogram

### Grafana Dashboards

Access Grafana at: `http://localhost:3000` (admin/admin)

## Error Responses

All API errors follow this format:

```json
{
  "detail": "Error message here"
}
```

Common HTTP status codes:
- `200`: Success
- `201`: Created
- `400`: Bad Request (invalid input)
- `404`: Not Found
- `500`: Internal Server Error
