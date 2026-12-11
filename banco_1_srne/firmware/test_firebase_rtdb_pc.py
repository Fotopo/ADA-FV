"""Run on the PC: python3 test_firebase_rtdb_pc.py."""

import json
import unittest
from unittest.mock import patch

import firebase_rtdb as fb


class FakeSocket:
    def __init__(self, status=b"HTTP/1.1 204 No Content\r\n"):
        self.status = status
        self.sent = b""
        self.closed = False
        self.address = None

    def settimeout(self, timeout):
        self.timeout = timeout

    def connect(self, address):
        self.address = address

    def write(self, data):
        count = min(17, len(data))
        self.sent += data[:count]
        return count

    def read(self, count):
        part, self.status = self.status[:count], self.status[count:]
        return part

    def close(self):
        self.closed = True


class FakeTLSSocket:
    """MicroPython TLS sockets need not expose settimeout."""

    def __init__(self, raw):
        self.raw = raw

    def write(self, data):
        return self.raw.write(data)

    def read(self, count):
        return self.raw.read(count)

    def close(self):
        self.raw.close()


class FirebaseTest(unittest.TestCase):
    def setUp(self):
        self.client = fb.FirebaseRTDB("https://example.firebaseio.com", "BANCO_1")

    def send(self, method, status):
        sock = FakeSocket(status)
        with patch.object(fb.socket, "getaddrinfo",
                          return_value=[(fb.socket.AF_INET, 1, 0, "",
                                         ("192.0.2.1", 443))]), \
             patch.object(fb.socket, "socket", return_value=sock), \
             patch.object(fb.ssl, "wrap_socket", return_value=FakeTLSSocket(sock),
                          create=True):
            try:
                if method == "PUT":
                    result = self.client.put_live({"SOC": 30, "Vbat": 26.0,
                                                   "Ibat": 12.0, "Load_P": 481,
                                                   "PV2_I": None})
                else:
                    result = self.client.post_history({"SOC": 30})
                return sock, result
            finally:
                self.assertTrue(sock.closed)

    def test_live_request_and_aliases(self):
        sock, status = self.send("PUT", b"HTTP/1.1 204 No Content\r\n")
        self.assertEqual(status, 204)
        self.assertEqual(sock.timeout, 8)
        head, body = sock.sent.split(b"\r\n\r\n", 1)
        self.assertIn(b"PUT /vivo/BANCO_1.json?print=silent HTTP/1.1", head)
        self.assertIn(b"Host: example.firebaseio.com", head)
        self.assertIn(("Content-Length: %d" % len(body)).encode(), head)
        data = json.loads(body)
        self.assertEqual(data["bat_soc"], 30)
        self.assertEqual(data["ac_out_w"], 481)
        self.assertEqual(data["bat_out_w"], 312.0)
        self.assertEqual(data["timestamp"], {".sv": "timestamp"})
        self.assertIsNone(data["PV2_I"])
        self.assertNotIn("pv2_a", data)

    def test_history_post(self):
        sock, status = self.send("POST", b"HTTP/1.1 204 No Content\r\n")
        self.assertEqual(status, 204)
        self.assertIn(b"POST /historial/BANCO_1.json?print=silent", sock.sent)

    def test_permission_error_is_not_success(self):
        with self.assertRaisesRegex(OSError, "Firebase HTTP 401"):
            self.send("PUT", b"HTTP/1.1 401 Unauthorized\r\n")


if __name__ == "__main__":
    unittest.main()
