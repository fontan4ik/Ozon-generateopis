# Research Playbook - DDG MCP Protocol

This document defines the standard 3-step protocol for researching documentation via DuckDuckGo MCP.

## Standard Protocol

### Step 1: DDG Search
Use `duckduckgo_search` to find official documentation.

**Template query:**
```
<site> "API documentation" OR "endpoint" "<specific feature>"
```

**Examples:**
- `site:docs.ozon.ru Ozon Seller API update product description endpoint`
- `site:wiki.mpstats.io MPSTATS query expansion API`
- `site:openrouter.ai OpenRouter API free models`

**Best practices:**
- Use site: operator to limit to official domains
- Include specific terms like "endpoint", "payload", "authentication"
- Search for error codes and limits separately

### Step 2: Open Top URLs
Open 1-3 most relevant search results using `webfetch` or browser.

**Checklist for each URL:**
- [ ] Is this the official documentation?
- [ ] Is the content current (check date/version)?
- [ ] Does it contain the specific endpoint or feature?

### Step 3: Fetch and Extract
Use `duckduckgo_fetch_content` to retrieve full documentation and extract key fields.

**Required fields to extract:**
- Base URL
- Endpoint path (e.g., `/v1/product/update`)
- Required headers (Client-Id, Api-Key, Authorization)
- Request method (GET, POST, PUT, PATCH)
- Request payload structure with examples
- Response structure with examples
- Rate limits (requests per minute/hour)
- Error codes and meanings
- Required IDs/identifiers (product_id, offer_id, sku)

## White-list Domains

Priority order for official documentation:

1. **Ozon**: `docs.ozon.ru`
2. **MPSTATS**: `wiki.mpstats.io`, `mpstats.io`
3. **OpenRouter**: `openrouter.ai`, `docs.openrouter.ai`
4. **Playwright**: `playwright.dev`

**Rule:** Always prefer official documentation over tutorials or third-party sites.

## Documentation Template

When documenting a new API/integration, use this structure:

```markdown
# <Service> API Documentation

## Endpoint
**URL**: `<base_url><endpoint>`
**Method**: `POST`

## Headers
```
Client-Id: <your_client_id>
Api-Key: <your_api_key>
Content-Type: application/json
```

## Request Payload
```json
{
  "field1": "value1",
  "field2": 123
}
```

## Required IDs
- `product_id`: Obtained from `/v1/product/info` endpoint
- `offer_id`: Your SKU from inventory

## Rate Limits
- 100 requests per minute
- 10000 requests per hour

## Error Codes
- 400: Invalid payload
- 401: Invalid API key
- 429: Rate limit exceeded
- 500: Server error

## Example Request
```bash
curl -X POST https://api-seller.ozon.ru/v1/product/update \
  -H "Client-Id: xxx" \
  -H "Api-Key: yyy" \
  -H "Content-Type: application/json" \
  -d '{"product_id": 12345, "description": "..."}'
```

## Example Response
```json
{
  "result": {
    "status": "success",
    "product_id": 12345
  }
}
```
```

## Storage

Save all researched documentation to `docs/` with descriptive filenames:
- `docs/ozon_api_mapping.md` - Ozon Seller API endpoints
- `docs/mpstats_api_reference.md` - MPSTATS UI/API documentation
- `docs/openrouter_models.md` - Available OpenRouter models
- `docs/research_<feature>_<date>.md` - Feature-specific research

## Verification

After researching and documenting:
1. Test the endpoint with curl or requests if possible
2. Verify the response matches the documentation
3. Note any discrepancies in the doc file
4. Mark the documentation with "verified" and date

## Example: Researching Ozon Description Update

### Step 1: Search
```
duckduckgo_search query="site:docs.ozon.ru update product description endpoint API"
```

### Step 2: Open URLs
Open top 2 results from `docs.ozon.ru`

### Step 3: Extract
From fetched content, extract:
- Endpoint: `/v2/product/attributes/dimensions` (example)
- Required: `offer_id` or `product_id`
- Payload: `{"offer_id": "SKU123", "attribute_id": 123, "value": "text"}`

### Step 4: Document
Save to `docs/ozon_api_mapping.md`

### Step 5: Verify
Test with actual API key, update doc with real response
