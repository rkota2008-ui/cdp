"""Twilio SMS connector for CDP application."""

from typing import Dict, Any, List, Optional
import httpx
import structlog

from src.connectors.base import BaseConnector

logger = structlog.get_logger(__name__)


class TwilioConnector(BaseConnector):
    """Connector for Twilio SMS service."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize Twilio connector.

        Args:
            config: Configuration with account_sid, auth_token, from_number
        """
        super().__init__(config)
        self.account_sid = config.get("account_sid", "")
        self.auth_token = config.get("auth_token", "")
        self.from_number = config.get("from_number", "")
        self.base_url = "https://api.twilio.com/2010-04-01"

    def get_destination_type(self) -> str:
        """Get destination type identifier."""
        return "sms_twilio"

    def _get_required_fields(self) -> List[str]:
        """Get required configuration fields."""
        return ["account_sid", "auth_token", "from_number"]

    def _get_auth(self) -> tuple:
        """Get Twilio API authentication."""
        return (self.account_sid, self.auth_token)

    async def send(self, recipient: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send SMS to a single recipient.

        Args:
            recipient: Phone number to send SMS to
            data: Data containing 'message' key

        Returns:
            Result of the send operation
        """
        message = data.get("message", "")
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/Accounts/{self.account_sid}/Messages.json",
                    auth=self._get_auth(),
                    data={
                        "From": self.from_number,
                        "To": recipient,
                        "Body": message,
                    },
                    timeout=30.0,
                )
                
                if response.status_code == 201:
                    result = response.json()
                    self.log_operation("send_sms", True, {"recipient": recipient, "sid": result.get("sid")})
                    return {"success": True, "sid": result.get("sid"), "status": result.get("status")}
                else:
                    error = response.json().get("message", "Unknown error")
                    self.log_operation("send_sms", False, {"recipient": recipient, "error": error})
                    return {"success": False, "error": error}
                    
            except httpx.HTTPError as e:
                self.log_operation("send_sms", False, {"recipient": recipient, "error": str(e)})
                return {"success": False, "error": str(e)}

    async def bulk_send(self, recipients: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Send SMS to multiple recipients.

        Args:
            recipients: List of dicts with 'phone' and 'message' keys

        Returns:
            Aggregate result of the bulk send operation
        """
        results = {"success_count": 0, "failed_count": 0, "errors": []}
        
        for recipient_data in recipients:
            phone = recipient_data.get("phone") or recipient_data.get("to")
            message = recipient_data.get("message", "")
            
            if not phone:
                results["failed_count"] += 1
                results["errors"].append({"recipient": "unknown", "error": "Missing phone number"})
                continue
                
            result = await self.send(phone, {"message": message})
            
            if result.get("success"):
                results["success_count"] += 1
            else:
                results["failed_count"] += 1
                results["errors"].append({
                    "recipient": phone,
                    "error": result.get("error", "Unknown error"),
                })
        
        self.log_operation("bulk_send_sms", True, results)
        return results

    def test_connection(self) -> bool:
        """Test Twilio connection by fetching account info."""
        import httpx
        
        try:
            response = httpx.get(
                f"{self.base_url}/Accounts/{self.account_sid}.json",
                auth=self._get_auth(),
                timeout=10.0,
            )
            
            if response.status_code == 200:
                logger.info("Twilio connection test successful")
                return True
            else:
                logger.error("Twilio connection test failed", status_code=response.status_code)
                return False
                
        except Exception as e:
            logger.error("Twilio connection test error", error=str(e))
            return False

    def transform_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Transform customer profile for Twilio.

        Args:
            profile: Raw customer profile

        Returns:
            Profile with phone number normalized
        """
        transformed = profile.copy()
        
        # Normalize phone number if present
        phone = transformed.get("phone") or transformed.get("phone_number")
        if phone:
            # Remove non-digit characters except +
            normalized = "".join(c for c in str(phone) if c.isdigit() or c == "+")
            transformed["normalized_phone"] = normalized
            
        return transformed
