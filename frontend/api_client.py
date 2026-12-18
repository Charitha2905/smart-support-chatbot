"""Small typed-ish client wrapper for the existing FastAPI contract."""
from dataclasses import dataclass
import requests


@dataclass
class APIError(Exception):
    message: str
    status_code: int | None = None

    def __str__(self):
        return self.message


class SupportAPI:
    def __init__(self, base_url: str, token: str | None = None, timeout: int = 45):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def request(self, method: str, path: str, *, json=None, params=None):
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            response = requests.request(method, f"{self.base_url}{path}", headers=headers,
                                        json=json, params=params, timeout=self.timeout)
        except requests.RequestException as exc:
            raise APIError("The support service is unavailable. Check the API address and try again.") from exc
        if not response.ok:
            try:
                payload = response.json()
                message = payload.get("detail") or payload.get("error") or "The request could not be completed."
                if isinstance(message, list):
                    message = "; ".join(str(item.get("msg", item)) for item in message)
            except (ValueError, AttributeError):
                message = "The request could not be completed."
            raise APIError(str(message), response.status_code)
        if not response.content:
            return None
        return response.json()

    def get(self, path, *, params=None):
        return self.request("GET", path, params=params)

    def post(self, path, payload):
        return self.request("POST", path, json=payload)

    def patch(self, path, payload):
        return self.request("PATCH", path, json=payload)
