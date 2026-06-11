import json

from app.config import settings


class MQTTHandler:
    def __init__(self):
        self.broker_host = settings.MQTT_BROKER_HOST
        self.broker_port = settings.MQTT_BROKER_PORT
        self.username = settings.MQTT_USERNAME
        self.password = settings.MQTT_PASSWORD
        self.topic = settings.MQTT_TELEMETRY_TOPIC

    async def start(self):
        print("MQTT handler started (placeholder)")

    async def stop(self):
        print("MQTT handler stopped")

    async def _on_message(self, topic: str, payload: bytes):
        data = json.loads(payload.decode("utf-8"))
        await self._process_telemetry(data)

    async def _process_telemetry(self, data: dict):
        print(f"[MQTT] telemetry received: {data}")


mqtt_handler = MQTTHandler()
