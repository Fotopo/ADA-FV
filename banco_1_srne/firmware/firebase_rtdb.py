"""Minimal HTTPS client for Firebase Realtime Database on MicroPython."""

import json
import socket
import ssl


def firebase_data(values, bank_id):
    """Preserve all measurements and add the field names used by BANCO_1."""
    result = dict(values)
    result["banco_id"] = bank_id
    aliases = (
        ("SOC", "bat_soc"), ("Vbat", "bat_v"), ("Ibat", "bat_a"),
        ("Tbat", "bat_temp_c"), ("PV1_V", "pv1_v"),
        ("PV1_I", "pv1_a"), ("PV1_P", "pv1_w"),
        ("PV_P", "pv_w"), ("Chg_P", "charge_w"),
        ("Estado", "machine_state"), ("Carga", "charge_state"),
        ("Grid_V", "grid_v"), ("Grid_I", "grid_a"),
        ("Grid_Hz", "grid_hz"), ("Inv_V", "inv_v"),
        ("Inv_I", "inv_a"), ("Inv_Hz", "inv_hz"),
        ("Load_I", "load_a"), ("Load_PF", "load_pf"),
        ("Load_P", "load_w"), ("Load_VA", "load_va"),
        ("T_DCDC", "t_dcdc_c"), ("T_DCAC", "t_dcac_c"),
        ("T_Trafo", "t_trafo_c"), ("T_Amb", "t_amb_c"),
        ("PV_hoy", "pv_kwh_today"), ("Load_hoy", "load_kwh_today"),
    )
    for source, target in aliases:
        if values.get(source) is not None:
            result[target] = values[source]
    if values.get("Vbat") is not None and values.get("Ibat") is not None:
        result["bat_out_w"] = round(abs(values["Vbat"] * values["Ibat"]), 2)
    result["ac_out_w"] = values.get("Load_P")
    result["timestamp"] = {".sv": "timestamp"}
    return result


class FirebaseRTDB:
    def __init__(self, base_url, bank_id, timeout=8):
        if not base_url.startswith("https://"):
            raise ValueError("Firebase requires an HTTPS URL")
        self.host = base_url[8:].rstrip("/")
        if "/" in self.host or not self.host:
            raise ValueError("Firebase URL must be the database root")
        if not bank_id or "/" in bank_id or "." in bank_id:
            raise ValueError("Invalid Firebase bank ID")
        self.bank_id = bank_id
        self.timeout = timeout

    def _send(self, method, section, values):
        path = "/%s/%s.json?print=silent" % (section, self.bank_id)
        body = json.dumps(firebase_data(values, self.bank_id)).encode()
        address = None
        for info in socket.getaddrinfo(self.host, 443):
            if info[0] == socket.AF_INET:
                address = info[-1]
                break
        if address is None:
            raise OSError("Firebase DNS did not return an IPv4 address")

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(self.timeout)
            sock.connect(address)
            try:
                sock = ssl.wrap_socket(sock, server_hostname=self.host,
                                       cert_reqs=ssl.CERT_NONE)
            except TypeError:
                sock = ssl.wrap_socket(sock, server_hostname=self.host)
            # MicroPython SSLSocket may not expose settimeout; TCP was
            # configured before wrapping, so do not fail the request here.
            try:
                sock.settimeout(self.timeout)
            except (AttributeError, OSError):
                pass
            head = (
                "%s %s HTTP/1.1\r\n"
                "Host: %s\r\n"
                "Content-Type: application/json\r\n"
                "Content-Length: %d\r\n"
                "Connection: close\r\n\r\n"
            ) % (method, path, self.host, len(body))
            packet = head.encode() + body
            while packet:
                written = sock.write(packet)
                if not written:
                    raise OSError("Firebase socket closed during write")
                packet = packet[written:]

            line = b""
            while not line.endswith(b"\n") and len(line) < 128:
                part = sock.read(1)
                if not part:
                    raise OSError("Firebase closed without HTTP status")
                line += part
            parts = line.split(b" ", 2)
            if len(parts) < 2 or not parts[1].isdigit():
                raise OSError("Invalid Firebase HTTP response")
            code = int(parts[1])
            if code != 204:
                raise OSError("Firebase HTTP %d" % code)
            return code
        finally:
            sock.close()

    def put_live(self, values):
        return self._send("PUT", "vivo", values)

    def post_history(self, values):
        return self._send("POST", "historial", values)
