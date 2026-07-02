# API Documentation Template

## Endpoints

### Create Resource
**POST** `/api/v1/resources`

#### Request
```json
{
  "name": "string",
  "description": "string",
  "metadata": {}
}
```

#### Response
```json
{
  "id": "uuid",
  "name": "string",
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### Errors
- `400`: Invalid request body
- `401`: Unauthorized
- `409`: Resource already exists

### Get Resource
**GET** `/api/v1/resources/{id}`

#### Path Parameters
- `id` (required): Resource UUID

#### Response
```json
{
  "id": "uuid",
  "name": "string",
  "created_at": "2024-01-01T00:00:00Z"
}
```
