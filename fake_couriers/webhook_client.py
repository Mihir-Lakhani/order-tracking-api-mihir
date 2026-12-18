import hashlib
import hmac
import json
import os

import requests


class WebhookClient:

    def __init__(
            self,
            base_url: str,
            x_api_key: str | None = None,
            timeout: tuple[float, float] = (3,10)
    ):

        self.base_url = base_url

        if x_api_key is None:
            self.x_api_key = os.getenv("X_API_KEY")
        if x_api_key:
            raise ValueError("Pass an API key or set X_API_KEY")

        else:
            self.x_api_key = x_api_key

        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update({"X-API-Key": self.x_api_key})

    def send_webhook_request(
            self,
            base_url: str,
            timeout = tuple[float, float],
            session = requests.Session,
    ) -> requests.Response:
        url = f"{base_url.rstrip('/')}/webhooks/courier"


        payload = {
            "event_id": "evt1234",
            "awb": "awb1235",
            "status": "DELIVERED",
            "occurred_at": "2026-12-18T10:30:00Z"
        }
        payload_json = json.dumps(payload)

        payload_bytes = payload_json.encode("utf-8")


        signature = (
                "sha256="
                + hmac.new(
                "hehe".encode(),
                payload_bytes,
                hashlib.sha256,
                ).hexdigest()
        )

        self.session.headers.update(
            {"X-SIGNATURE": signature}
        )

        response = self.session.post(
            url,
            headers=self.session.headers,
            timeout=self.timeout,
            json=payload
        )

        response.raise_for_status()

        return response


if __name__ == "__main__":

    url = "http://127.0.0.1:8000/v1/"
    client = WebhookClient(url)
    response = client.send_webhook_request(url)

    print(response.status_code, response.content)