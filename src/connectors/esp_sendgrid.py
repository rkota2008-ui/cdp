"""SendGrid ESP connector for CDP application."""

from typing import Dict, Any, List, Optional
import httpx
import structlog

from src.connectors.base import BaseConnector

logger = structlog.get_logger(__name__)


class SendGridConnector(BaseConnector):
    """Connector for SendGrid Email Service Provider."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize SendGrid connector.

        Args:
            config: Configuration with api_key, from_email
        """
        super().__init__(config)
        self.api_key = config.get("api_key", "")
        self.from_email = config.get("from_email", "noreply@example.com")
        self.from_name = config.get("from_name", "CDP")
        self.base_url = "https://api.sendgrid.com/v3"

    def get_destination_type(self) -> str:
        """Get destination type identifier."""
        return "esp_sendgrid"

    def _get_required_fields(self) -> List[str]:
        """Get required configuration fields."""
        return ["api_key"]

    def _get_headers(self) -> Dict[str, str]:
        """Get SendGrid API headers."""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def send(self, recipient: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send email to a single recipient.

        Args:
            recipient: Email address to send to
            data: Data containing 'subject' and 'content' keys

        Returns:
            Result of the send operation
        """
        subject = data.get("subject", "")
        content = data.get("content", "")
        html_content = data.get("html_content", content)

        payload = {
            "personalizations": [
                {
                    "to": [{"email": recipient}],
                    "subject": subject,
                }
            ],
            "from": {
                "email": self.from_email,
                "name": self.from_name,
            },
            "content": [
                {"type": "text/plain", "value": content},
                {"type": "text/html", "value": html_content},
            ],
        }

        # Add dynamic template data if provided
        if data.get("template_data"):
            payload["personalizations"][0]["dynamic_template_data"] = data["template_data"]

        # Add template ID if provided
        if data.get("template_id"):
            payload["template_id"] = data["template_id"]

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/mail/send",
                    headers=self._get_headers(),
                    json=payload,
                    timeout=30.0,
                )

                if response.status_code == 202:
                    self.log_operation("send_email", True, {"recipient": recipient})
                    return {"success": True, "status": "accepted"}
                else:
                    error = response.json().get("errors", [{"message": "Unknown error"}])[0].get("message", "Unknown error")
                    self.log_operation("send_email", False, {"recipient": recipient, "error": error})
                    return {"success": False, "error": error}

            except httpx.HTTPError as e:
                self.log_operation("send_email", False, {"recipient": recipient, "error": str(e)})
                return {"success": False, "error": str(e)}

    async def bulk_send(self, recipients: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Send emails to multiple recipients.

        Args:
            recipients: List of dicts with 'email', 'subject', 'content' keys

        Returns:
            Aggregate result of the bulk send operation
        """
        results = {"success_count": 0, "failed_count": 0, "errors": []}

        for recipient_data in recipients:
            email = recipient_data.get("email") or recipient_data.get("to")
            
            if not email:
                results["failed_count"] += 1
                results["errors"].append({"recipient": "unknown", "error": "Missing email address"})
                continue

            data = {
                "subject": recipient_data.get("subject", ""),
                "content": recipient_data.get("content", ""),
                "html_content": recipient_data.get("html_content", ""),
                "template_data": recipient_data.get("template_data"),
                "template_id": recipient_data.get("template_id"),
            }

            result = await self.send(email, data)

            if result.get("success"):
                results["success_count"] += 1
            else:
                results["failed_count"] += 1
                results["errors"].append({
                    "recipient": email,
                    "error": result.get("error", "Unknown error"),
                })

        self.log_operation("bulk_send_email", True, results)
        return results

    def test_connection(self) -> bool:
        """Test SendGrid connection by fetching API key info."""
        import httpx

        try:
            response = httpx.get(
                f"{self.base_url}/scopes",
                headers=self._get_headers(),
                timeout=10.0,
            )

            if response.status_code == 200:
                logger.info("SendGrid connection test successful")
                return True
            else:
                logger.error("SendGrid connection test failed", status_code=response.status_code)
                return False

        except Exception as e:
            logger.error("SendGrid connection test error", error=str(e))
            return False

    def transform_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Transform customer profile for SendGrid.

        Args:
            profile: Raw customer profile

        Returns:
            Profile formatted for SendGrid personalizations
        """
        transformed = profile.copy()

        # Ensure email is present and valid
        email = transformed.get("email") or transformed.get("email_address")
        if email:
            transformed["normalized_email"] = str(email).lower().strip()

        # Prepare custom args for SendGrid
        if "attributes" in transformed:
            transformed["template_data"] = transformed["attributes"]

        return transformed
