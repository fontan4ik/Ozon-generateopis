# Ozon Seller API - Product Description Update

## Overview

This document describes how to update product descriptions via Ozon Seller API.

## Key Finding

**Product description is stored as attribute with ID 4191 ("Аннотация")**

Source: https://dev.ozon.ru/community/1091-Dobavlenie-opisaniia-tovara

## API Endpoints

### 1. Get Product ID and Offer ID from SKU

**Endpoint:** `POST /v4/product/info/attributes`

**Request:**
```json
{
  "filter": {
    "sku": ["246104569"]
  },
  "limit": 1
}
```

**Response:**
```json
{
  "result": [
    {
      "id": 123456,  // <-- This is product_id
      "offer_id": "OFFER123",  // <-- This is seller's offer ID (SKU)
      "sku": 246104569,
      "name": "Product Name",
      ...
    }
  ]
}
```

### 2. Update Product Description

**Endpoint:** `POST /v1/product/attributes/update`

**IMPORTANT:** This endpoint requires `offer_id` (not `product_id`) and uses a specific format with `items` array.

**Request:**
```json
{
  "items": [
    {
      "offer_id": "OFFER123",
      "attributes": [
        {
          "id": 4191,
          "complex_id": 0,
          "values": [
            {
              "dictionary_value_id": 0,
              "value": "New product description text..."
            }
          ]
        }
      ]
    }
  ]
}
```

**Response:**
```json
{
  "task_id": 3703019165
}
```

The API returns a `task_id` indicating the update is being processed asynchronously.

### 3. Get Product Description (Optional)

**Endpoint:** `POST /v1/product/info/description`

**Request:**
```json
{
  "sku": "246104569"
}
```

**Response:**
```json
{
  "result": {
    "description": "Current description...",
    "id": 123456,
    "name": "Product Name",
    "offer_id": "OFFER123"
  }
}
```

## Implementation Details

### Python Client (`ozon_api_client.py`)

```python
# Get product_id and offer_id from SKU
product_id, offer_id = client.resolve_product_id_from_sku("246104569")
# Returns: (123456, "OFFER123")

# Update description (uses offer_id, not product_id)
result = client.update_description(offer_id, "New description text")
# Returns: {"status": "OK", "result": {"task_id": 3703019165}}
```

### Key Points

1. **Use `offer_id` not `product_id`**: The `/v1/product/attributes/update` endpoint expects the seller's `offer_id`, not the internal Ozon `product_id`.

2. **Request format**: Must use `items` array with nested `attributes` and `values` structure.

3. **Async processing**: The API returns a `task_id` indicating the update is queued for processing.

4. **Attribute ID**: Description is stored as attribute with ID 4191 ("Аннотация").

### Constants

- **DESCRIPTION_ATTRIBUTE_ID**: `4191` (Аннотация)
- **BASE_URL**: `https://api-seller.ozon.ru`

## Common Issues

### Error 400: "nothing to update" (code 3)

**Problem:** Using wrong request format or ID type.

**Solution:**
- Use `offer_id` instead of `product_id`
- Use correct request format with `items` array
- Include `complex_id` and `values` in attributes

### Error 404: page not found

**Problem:** Using wrong endpoint or URL

**Solution:**
- Use correct base URL: `https://api-seller.ozon.ru` (without version)
- Use correct endpoint: `v1/product/attributes/update`

### Error: product_id/offer_id not found

**Problem:** SKU not found in seller's catalog

**Solution:**
- Verify SKU is correct
- Check that product belongs to your seller account
- Use `v4/product/info/attributes` to verify product exists

## Known Limitations

According to Ozon community discussions:
- The `/v1/product/attributes/update` endpoint has known issues with certain product categories
- For problematic categories, Ozon support recommends using `/v3/product/import` instead
- Attribute IDs may vary by category (not always 4191)

## References

- [Ozon Seller API Documentation](https://docs.ozon.ru/global/en/api/via-api/)
- [Product Attributes Update Discussion](https://dev.ozon.ru/community/1091-Dobavlenie-opisaniia-tovara)
- [v1/product/attributes/update Issues](https://dev.ozon.ru/community/807-Metod-v1-product-attributes-update-perestal-rabotat)
- [Attributes Update Discussion](https://dev.ozon.ru/community/1771-Metody-v3-product-import-i-v1-product-attributes-update)
- [Product Description Requirements](https://docs.ozon.ru/global/products/requirements/product-info/product-description/)
