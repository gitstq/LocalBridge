"""Tests for LocalBridge proxy module."""

import unittest

from localbridge.proxy import RequestLog, RecordedRequest


class TestRequestLog(unittest.TestCase):
    """Tests for RequestLog class."""

    def test_basic_log(self):
        log = RequestLog("GET", "http://localhost:3000/api", 200, 0.05, 1024, "myapp")
        self.assertEqual(log.method, "GET")
        self.assertEqual(log.status, 200)
        self.assertEqual(log.subdomain, "myapp")

    def test_to_dict(self):
        log = RequestLog("POST", "http://localhost:3000/api", 201, 0.1, 2048, "api")
        d = log.to_dict()
        self.assertEqual(d["method"], "POST")
        self.assertEqual(d["status"], 201)
        self.assertIn("timestamp", d)
        self.assertIn("response_time", d)


class TestRecordedRequest(unittest.TestCase):
    """Tests for RecordedRequest class."""

    def test_basic_recording(self):
        rec = RecordedRequest(
            method="GET",
            path="/api/users",
            headers={"Content-Type": "application/json"},
            body=None,
            response_status=200,
            response_body='{"users": []}',
            response_headers={"Content-Type": "application/json"},
        )
        self.assertEqual(rec.method, "GET")
        self.assertEqual(rec.response_status, 200)

    def test_to_dict(self):
        rec = RecordedRequest(
            method="POST",
            path="/api/login",
            headers={"Content-Type": "application/json"},
            body='{"user": "test"}',
            response_status=200,
            response_body='{"token": "abc"}',
            response_headers={"Content-Type": "application/json"},
        )
        d = rec.to_dict()
        self.assertEqual(d["method"], "POST")
        self.assertEqual(d["response"]["status"], 200)
        self.assertIn("timestamp", d)


if __name__ == "__main__":
    unittest.main()
