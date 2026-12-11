"""BANCO_2 Firebase REST sender; never targets BANCO_1."""

import json
import socket
import ssl

import config as cfg


def firebase_send(method, section, values):
    host = cfg.FIREBASE_URL[8:].rstrip("/")
    if (not cfg.FIREBASE_URL.startswith("https://") or "/" in host
            or cfg.BANK_ID != "BANCO_2" or method not in ("PUT", "POST")
            or section not in ("vivo", "historial")):
        raise ValueError("Expected a Firebase HTTPS root and BANCO_2 path")
    body = dict(values)
    body["banco_id"] = cfg.BANK_ID
    body["timestamp"] = {".sv": "timestamp"}
    payload = json.dumps(body).encode()
    path = "/%s/%s.json?print=silent" % (section, cfg.BANK_ID)
    address = next((info[-1] for info in socket.getaddrinfo(host, 443)
                    if info[0] == socket.AF_INET), None)
    if address is None:
        raise OSError("Firebase DNS did not return IPv4")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(8)
        sock.connect(address)
        # Prototype transport matches SRNE. Certificate validation is disabled:
        # do not include secrets in payloads or use this for production.
        try:
            sock = ssl.wrap_socket(sock, server_hostname=host,
                                   cert_reqs=ssl.CERT_NONE)
        except TypeError:
            sock = ssl.wrap_socket(sock, server_hostname=host)
        request = (
            "%s %s HTTP/1.1\r\nHost: %s\r\n"
            "Content-Type: application/json\r\nContent-Length: %d\r\n"
            "Connection: close\r\n\r\n"
        ) % (method, path, host, len(payload))
        packet = request.encode() + payload
        while packet:
            sent = sock.write(packet)
            if not sent:
                raise OSError("Firebase connection closed while writing")
            packet = packet[sent:]
        line = b""
        while not line.endswith(b"\n") and len(line) < 128:
            part = sock.read(1)
            if not part:
                raise OSError("Firebase returned no HTTP status")
            line += part
        if b" 204 " not in line:
            raise OSError("Firebase rejected request: %s" % line.strip())
    finally:
        sock.close()
