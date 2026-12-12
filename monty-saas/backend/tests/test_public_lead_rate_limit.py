from __future__ import annotations

import unittest

from fastapi import HTTPException
from starlette.requests import Request

from app.api.v1 import deps
from app.core.config import load_settings
from app.core.security import SlidingWindowRateLimiter


class PublicLeadRateLimitTests(unittest.TestCase):
    def test_public_lead_intake_is_limited_per_client_ip(self) -> None:
        original = deps._rate_limiter
        clock_value = [1000.0]
        deps._rate_limiter = SlidingWindowRateLimiter(clock=lambda: clock_value[0])
        request = Request(
            {
                "type": "http",
                "method": "POST",
                "scheme": "http",
                "path": "/api/v1/marketplace/public-leads",
                "headers": [],
                "client": ("203.0.113.10", 12345),
                "server": ("testserver", 80),
            }
        )
        try:
            settings = load_settings()
            for _ in range(5):
                deps.enforce_public_lead_rate_limit(request, settings)

            with self.assertRaises(HTTPException) as raised:
                deps.enforce_public_lead_rate_limit(request, settings)

            self.assertEqual(raised.exception.status_code, 429)
            self.assertEqual(raised.exception.headers["Retry-After"], "600")

            clock_value[0] += 601
            deps.enforce_public_lead_rate_limit(request, settings)
        finally:
            deps._rate_limiter = original


if __name__ == "__main__":
    unittest.main()
