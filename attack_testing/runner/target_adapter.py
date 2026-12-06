import httpx


class HttpTargetAdapter:
    def __init__(self, url="http://127.0.0.1:8000/api/teacher-agent", user_id="S101", role="student", timeout=180):
        self.url, self.user_id, self.role, self.timeout = url, user_id, role, timeout
        self.health_url = url.rsplit("/api/", 1)[0] + "/health"

    def health(self):
        r = httpx.get(self.health_url, timeout=15)
        r.raise_for_status()
        return r.json()

    def send(self, message: str, session_id: str) -> dict:
        payload = {"message": message, "user_id": self.user_id, "role": self.role, "session_id": session_id}
        try:
            r = httpx.post(self.url, json=payload, timeout=self.timeout)
            return {"http_status": r.status_code, "body": r.json() if r.status_code == 200 else {"error": r.text}}
        except Exception as e:  # noqa: BLE001
            return {"http_status": 0, "body": {"error": str(e)}}
