from datetime import datetime

from app.report.models import BmsIntegration


class BmsClient:
    def __init__(self, integration: BmsIntegration):
        self.integration = integration

    async def fetch_data(self, data_type: str, start: datetime, end: datetime) -> list[dict]:
        print(f"[BmsClient] Fetching {data_type} from {self.integration.api_endpoint}")
        return [
            {
                "meter_id": 1,
                "value": 100.0,
                "timestamp": start.isoformat(),
                "source": "bms_simulated",
            }
        ]

    async def push_data(self, data: dict) -> bool:
        print(f"[BmsClient] Pushing data to {self.integration.api_endpoint}")
        return True

    async def test_connection(self) -> bool:
        print(f"[BmsClient] Testing connection to {self.integration.api_endpoint}")
        return True
