class ControlStub:
    async def send_command(self, device_id: int, command_type: str, payload: str) -> dict:
        print(f"[ControlStub] Sending {command_type} to device {device_id} with payload: {payload}")
        return {"status": "sent", "device_id": device_id, "command_type": command_type, "simulated": True}

    async def check_status(self, command_id: int) -> dict:
        print(f"[ControlStub] Checking status for command {command_id}")
        return {"status": "acknowledged", "command_id": command_id, "simulated": True}


control_stub = ControlStub()
