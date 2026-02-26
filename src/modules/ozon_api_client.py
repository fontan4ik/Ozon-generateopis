"""Ozon Seller API client for product management."""

import os
import httpx
from typing import List, Dict, Any, Optional
from pathlib import Path

from src.exceptions import PipelineStepError


class OzonApiClient:
    """Client for Ozon Seller API operations.

    API Reference:
    - Get product attributes: POST /v4/product/info/attributes
    - Update product attributes: POST /v1/product/attributes/update
    - Get product description: POST /v1/product/info/description

    Description is stored as attribute with ID 4191 ("Аннотация").
    """

    BASE_URL = "https://api-seller.ozon.ru"

    # Attribute ID for product description (Аннотация)
    DESCRIPTION_ATTRIBUTE_ID = 4191

    def __init__(self):
        """Initialize API client with credentials."""
        self.client_id = os.getenv("OZON_CLIENT_ID")
        self.api_key = os.getenv("OZON_API_KEY")

        if not self.client_id or not self.api_key:
            raise ValueError("OZON_CLIENT_ID and OZON_API_KEY must be set in .env")

        self.headers = {
            "Client-Id": self.client_id,
            "Api-Key": self.api_key,
            "Content-Type": "application/json"
        }
        self.session = httpx.Client(headers=self.headers, timeout=30.0)

    def _post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Make POST request to API."""
        try:
            url = f"{self.BASE_URL}/{endpoint}"
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise PipelineStepError(
                "ozon_api_error",
                f"Ozon API error {e.response.status_code}: {e.response.text}",
                {"endpoint": endpoint, "status_code": e.response.status_code, "url": url}
            )
        except Exception as e:
            raise PipelineStepError(
                "ozon_api_error",
                f"Failed to call Ozon API: {str(e)}",
                {"endpoint": endpoint, "error": str(e)}
            ) from e

    def resolve_product_id_from_sku(self, ozon_sku: str) -> tuple[int, str]:
        """Resolve product_id and offer_id from SKU using product info attributes endpoint.

        Args:
            ozon_sku: Ozon SKU (numeric string)

        Returns:
            tuple: (product_id, offer_id) - Internal Ozon product ID (int) and seller's offer ID (str)

        Raises:
            PipelineStepError: If resolution fails
        """
        try:
            data = {
                "filter": {
                    "sku": [ozon_sku]
                },
                "limit": 1
            }

            response = self._post("v4/product/info/attributes", data)

            if "result" not in response or not response["result"]:
                raise PipelineStepError(
                    "OZON_ID_RESOLVE_FAIL",
                    f"Product not found for SKU: {ozon_sku}",
                    {"sku": ozon_sku, "response": response}
                )

            product_info = response["result"][0]
            product_id = product_info.get("id")
            offer_id = product_info.get("offer_id")

            if not product_id:
                raise PipelineStepError(
                    "OZON_ID_RESOLVE_FAIL",
                    f"Product ID not found for SKU: {ozon_sku}",
                    {"product_info": product_info}
                )

            if not offer_id:
                raise PipelineStepError(
                    "OZON_ID_RESOLVE_FAIL",
                    f"Offer ID not found for SKU: {ozon_sku}",
                    {"product_info": product_info}
                )

            return int(product_id), str(offer_id)

        except PipelineStepError:
            raise
        except Exception as e:
            raise PipelineStepError(
                "OZON_ID_RESOLVE_FAIL",
                f"Unexpected error resolving product_id for SKU {ozon_sku}: {str(e)}",
                {"error": str(e)}
            ) from e

    def update_description(self, offer_id: str, description_text: str) -> Dict[str, Any]:
        """Update product description using attributes update endpoint.

        Description is stored as attribute with ID 4191 ("Аннотация").

        Note: This endpoint requires offer_id (not product_id) and uses a specific
        format with items array and nested values structure.

        Args:
            offer_id: Seller's offer ID (SKU identifier)
            description_text: New description text

        Returns:
            Dict with status and result

        Raises:
            PipelineStepError: If update fails
        """
        import json

        try:
            data = {
                "items": [
                    {
                        "offer_id": offer_id,
                        "attributes": [
                            {
                                "id": self.DESCRIPTION_ATTRIBUTE_ID,
                                "complex_id": 0,
                                "values": [
                                    {
                                        "dictionary_value_id": 0,
                                        "value": description_text
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }

            # Log the request for debugging
            print(f"[DEBUG] Updating offer {offer_id} with description length: {len(description_text)}")
            print(f"[DEBUG] Request payload: {json.dumps(data, ensure_ascii=False)[:500]}...")

            response = self._post("v1/product/attributes/update", data)

            # Log the response for debugging
            print(f"[DEBUG] Response: {json.dumps(response, ensure_ascii=False)[:500]}...")

            # The API can return different response formats:
            # 1. {"task_id": XXX} - async task created
            # 2. {"result": [...]} - direct result
            # 3. {"error": {...} - error
            if "task_id" in response:
                return {
                    "status": "OK",
                    "offer_id": offer_id,
                    "result": {"task_id": response["task_id"], "message": "Task created successfully"}
                }
            elif "result" in response:
                return {
                    "status": "OK",
                    "offer_id": offer_id,
                    "result": response["result"]
                }
            else:
                return {
                    "status": "ERROR",
                    "error": f"Unexpected response format: {response.get('error', 'Unknown error')}"
                }

        except PipelineStepError:
            raise
        except Exception as e:
            return {
                "status": "ERROR",
                "error": f"Failed to update description: {str(e)}"
            }

    def get_product_info(self, ozon_sku: str) -> Dict[str, Any]:
        """Get full product information including attributes.

        Args:
            ozon_sku: Ozon SKU

        Returns:
            Product information with attributes
        """
        data = {
            "filter": {
                "sku": [ozon_sku]
            },
            "limit": 1
        }

        response = self._post("v4/product/info/attributes", data)

        # Log for debugging
        if response and "result" in response and response["result"]:
            product = response["result"][0]
            print(f"[DEBUG] Product info for SKU {ozon_sku}:")
            print(f"  - product_id: {product.get('id')}")
            print(f"  - offer_id: {product.get('offer_id')}")
            # Find description attribute
            if "attributes" in product:
                for attr in product["attributes"]:
                    if attr.get("id") == self.DESCRIPTION_ATTRIBUTE_ID:
                        print(f"  - Current description (attr {self.DESCRIPTION_ATTRIBUTE_ID}): {attr.get('value', 'N/A')[:100]}...")
                        break

        return response

    def get_current_description(self, product_id: int) -> Optional[str]:
        """Get current description from product attributes.

        Args:
            product_id: Internal Ozon product ID

        Returns:
            Current description text or None if not found
        """
        try:
            data = {
                "filter": {
                    "product_id": [product_id]
                },
                "limit": 1
            }

            response = self._post("v4/product/info/attributes", data)

            if "result" in response and response["result"]:
                product = response["result"][0]
                if "attributes" in product:
                    for attr in product["attributes"]:
                        if attr.get("id") == self.DESCRIPTION_ATTRIBUTE_ID:
                            return attr.get("value")

            return None
        except Exception as e:
            print(f"[DEBUG] Failed to get current description: {str(e)}")
            return None

    def get_product_description(self, ozon_sku: str) -> Optional[str]:
        """Get product description.

        Args:
            ozon_sku: Ozon SKU

        Returns:
            Description text or None if not found
        """
        try:
            data = {
                "offer_id": None,
                "product_id": None,
                "sku": ozon_sku
            }

            response = self._post("v1/product/info/description", data)

            if "result" in response and response["result"]:
                return response["result"].get("description")

            return None
        except Exception:
            return None
