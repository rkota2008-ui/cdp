"""Facebook Ads connector for CDP application."""

from typing import Dict, Any, List, Optional
import httpx
import structlog

from src.connectors.base import BaseConnector

logger = structlog.get_logger(__name__)


class FacebookAdsConnector(BaseConnector):
    """Connector for Facebook Ads (Custom Audiences)."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize Facebook Ads connector.

        Args:
            config: Configuration with access_token, ad_account_id, pixel_id
        """
        super().__init__(config)
        self.access_token = config.get("access_token", "")
        self.ad_account_id = config.get("ad_account_id", "")
        self.pixel_id = config.get("pixel_id", "")
        self.base_url = "https://graph.facebook.com/v18.0"

    def get_destination_type(self) -> str:
        """Get destination type identifier."""
        return "paid_media_facebook"

    def _get_required_fields(self) -> List[str]:
        """Get required configuration fields."""
        return ["access_token", "ad_account_id"]

    async def send(self, recipient: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Add a user to a Custom Audience.

        Args:
            recipient: User identifier (email, phone, or external_id)
            data: Data containing 'audience_id' and optional attributes

        Returns:
            Result of the add operation
        """
        audience_id = data.get("audience_id")
        if not audience_id:
            return {"success": False, "error": "Missing audience_id"}

        # Prepare user data for Facebook (hashed)
        payload = self._prepare_user_data(recipient, data)

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/{audience_id}/users",
                    params={"access_token": self.access_token},
                    json=payload,
                    timeout=30.0,
                )

                if response.status_code == 200:
                    result = response.json()
                    self.log_operation("add_to_audience", True, {"audience_id": audience_id})
                    return {"success": True, "result": result}
                else:
                    error = response.json().get("error", {}).get("message", "Unknown error")
                    self.log_operation("add_to_audience", False, {"audience_id": audience_id, "error": error})
                    return {"success": False, "error": error}

            except httpx.HTTPError as e:
                self.log_operation("add_to_audience", False, {"error": str(e)})
                return {"success": False, "error": str(e)}

    async def bulk_send(self, recipients: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Add multiple users to a Custom Audience.

        Args:
            recipients: List of dicts with user data and audience_id

        Returns:
            Aggregate result of the bulk operation
        """
        if not recipients:
            return {"success_count": 0, "failed_count": 0, "errors": []}

        # Group by audience_id for batch processing
        audience_groups: Dict[str, List[Dict]] = {}
        for recipient in recipients:
            audience_id = recipient.get("audience_id")
            if audience_id:
                if audience_id not in audience_groups:
                    audience_groups[audience_id] = []
                audience_groups[audience_id].append(recipient)

        results = {"success_count": 0, "failed_count": 0, "errors": []}

        for audience_id, audience_recipients in audience_groups.items():
            batch_result = await self._batch_add_users(audience_id, audience_recipients)
            results["success_count"] += batch_result.get("success_count", 0)
            results["failed_count"] += batch_result.get("failed_count", 0)
            results["errors"].extend(batch_result.get("errors", []))

        self.log_operation("bulk_add_to_audience", True, results)
        return results

    async def _batch_add_users(self, audience_id: str, recipients: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Add multiple users to an audience in a single batch."""
        users = []
        for recipient in recipients:
            user_data = self._prepare_user_data(
                recipient.get("identifier", ""),
                recipient
            )
            if "users" in user_data:
                users.extend(user_data["users"])

        if not users:
            return {"success_count": 0, "failed_count": len(recipients), "errors": [{"error": "No valid users"}]}

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/{audience_id}/users",
                    params={"access_token": self.access_token},
                    json={"users": users},
                    timeout=30.0,
                )

                if response.status_code == 200:
                    return {"success_count": len(users), "failed_count": 0, "errors": []}
                else:
                    error = response.json().get("error", {}).get("message", "Unknown error")
                    return {
                        "success_count": 0,
                        "failed_count": len(users),
                        "errors": [{"error": error}],
                    }

            except httpx.HTTPError as e:
                return {
                    "success_count": 0,
                    "failed_count": len(users),
                    "errors": [{"error": str(e)}],
                }

    def _prepare_user_data(self, identifier: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare user data for Facebook (with hashing)."""
        import hashlib

        users = []
        user_entry = {}

        # Hash email if present
        email = data.get("email") or identifier
        if email and "@" in str(email):
            hashed_email = hashlib.sha256(str(email).lower().strip().encode()).hexdigest()
            user_entry["email"] = hashed_email

        # Hash phone if present
        phone = data.get("phone")
        if phone:
            # Normalize phone: remove non-digits, keep +
            normalized = "".join(c for c in str(phone) if c.isdigit())
            if normalized:
                hashed_phone = hashlib.sha256(normalized.encode()).hexdigest()
                user_entry["phone"] = hashed_phone

        # External ID (Facebook Pixel ID or app ID)
        external_id = data.get("external_id")
        if external_id:
            hashed_external_id = hashlib.sha256(str(external_id).encode()).hexdigest()
            user_entry["extid"] = hashed_external_id

        if user_entry:
            users.append(user_entry)

        return {"users": users}

    def test_connection(self) -> bool:
        """Test Facebook Ads connection by fetching ad account info."""
        import httpx

        try:
            response = httpx.get(
                f"{self.base_url}/{self.ad_account_id}",
                params={"access_token": self.access_token},
                timeout=10.0,
            )

            if response.status_code == 200:
                logger.info("Facebook Ads connection test successful")
                return True
            else:
                error = response.json().get("error", {}).get("message", "Unknown error")
                logger.error("Facebook Ads connection test failed", error=error)
                return False

        except Exception as e:
            logger.error("Facebook Ads connection test error", error=str(e))
            return False

    async def create_custom_audience(self, name: str, description: str = "") -> Dict[str, Any]:
        """Create a new Custom Audience.

        Args:
            name: Audience name
            description: Optional audience description

        Returns:
            Result with audience_id if successful
        """
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/{self.ad_account_id}/customaudiences",
                    params={"access_token": self.access_token},
                    json={
                        "name": name,
                        "description": description,
                        "subtype": "CUSTOM",
                    },
                    timeout=30.0,
                )

                if response.status_code == 200:
                    result = response.json()
                    return {"success": True, "audience_id": result.get("id")}
                else:
                    error = response.json().get("error", {}).get("message", "Unknown error")
                    return {"success": False, "error": error}

            except httpx.HTTPError as e:
                return {"success": False, "error": str(e)}
