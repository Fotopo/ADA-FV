"""Host-side protocol and Firebase path checks; no device or network required."""

import importlib.util
import contextlib
import io
import json
import pathlib
import sys
import types
import unittest

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent


class Pin:
    OUT = 1

    def __init__(self, number, *args, **kwargs):
        self.number = number
        self.state = kwargs.get("value", 0)

    def value(self, state=None):
        if state is not None:
            self.state = state
        return self.state


class UART:
    def __init__(self, *args, **kwargs):
        self.init(**kwargs)
        self.rx_data = bytearray()
        self.last_request = None

    def init(self, **kwargs):
        self.tx_pin = kwargs["tx"].number

    def write(self, request):
        self.last_request = request
        if self.tx_pin == 23:
            address = request[2] << 8 | request[3]
            value = {0x0100: 66, 0x0101: 125, 0x0102: 154,
                     0x0107: 477, 0x0108: 41, 0x0109: 20}[address]
            self.rx_data.extend(b"\0" + with_crc(
                bytes((1, 3, 2, value >> 8, value & 255))))
        else:
            words = (2301, 1234, 0, 202, 0, 17, 0, 600, 95, 0)
            payload = b"".join(bytes((word >> 8, word & 255)) for word in words)
            self.rx_data.extend(with_crc(b"\x01\x04\x14" + payload))
        return len(request)

    def read(self, count=None):
        if count is None:
            self.rx_data.clear()
            return None
        result = bytes(self.rx_data[:count])
        del self.rx_data[:count]
        return result

    def any(self):
        return len(self.rx_data)

    def flush(self):
        pass

    def deinit(self):
        pass


fake_time = types.ModuleType("time")
fake_time.ticks_ms = lambda: 0
fake_time.ticks_diff = lambda a, b: a - b
fake_time.sleep_ms = lambda _: None
fake_time.sleep_us = lambda _: None
fake_time.ticks_add = lambda a, b: a + b
sys.modules["time"] = fake_time
sys.modules["machine"] = types.SimpleNamespace(Pin=Pin, UART=UART)
sys.modules["network"] = types.SimpleNamespace(STA_IF=0)
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("bank2_main", HERE / "main.py")
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)
import firebase_rtdb as firebase
from balance import battery_balance
from modbus_crc import with_crc
from mppt import mppt_register
from pzem import decode_pzem
import test_mppt
import test_pzem
import test_wifi


class ScriptedUART:
    """Replay raw bytes after a request, a few at a time, like a real UART."""

    def __init__(self, response, chunk=3):
        self.response = response
        self.chunk = chunk
        self.pending = bytearray()

    def write(self, request):
        self.pending.extend(self.response)
        return len(request)

    def flush(self):
        pass

    def any(self):
        return min(self.chunk, len(self.pending))

    def read(self, count=None):
        if count is None:
            self.pending.clear()
            return None
        result = bytes(self.pending[:count])
        del self.pending[:count]
        return result


class MpptNoiseTests(unittest.TestCase):
    """Line noise captured on the real RS485 bus on 2026-12-10."""

    def setUp(self):
        now = [0]

        def sleep_ms(duration):
            now[0] += duration

        originals = (fake_time.ticks_ms, fake_time.sleep_ms)
        fake_time.ticks_ms = lambda: now[0]
        fake_time.sleep_ms = sleep_ms

        def restore():
            fake_time.ticks_ms, fake_time.sleep_ms = originals

        self.addCleanup(restore)

    def read(self, response, address=0x0100):
        direction = Pin(10)
        try:
            return mppt_register(ScriptedUART(response), direction, address)
        finally:
            self.assertEqual(direction.value(), 0)

    def test_captured_noise_before_valid_frame(self):
        for capture, address, expected in (
            ("00000000000000000000F0 01030200423875", 0x0100, 66),
            ("00000000000000000000FC 01030200423875", 0x0100, 66),
            ("00000000000000000000F0 010302007D7865", 0x0101, 125),
            ("000000000000000000000000FF 010302047BFAA7", 0x0102, 1147),
            ("00000000000000000000FC 01030201D23989", 0x0107, 466),
        ):
            with self.subTest(capture=capture):
                self.assertEqual(self.read(bytes.fromhex(capture), address), expected)

    def test_clean_frame_and_single_leading_zero(self):
        frame = bytes.fromhex("01030200423875")
        self.assertEqual(self.read(frame), 66)
        self.assertEqual(self.read(b"\0" + frame), 66)

    def test_noise_before_corrupt_frame_is_rejected(self):
        with self.assertRaisesRegex(OSError, "invalid response at 0x0100"):
            self.read(bytes.fromhex("0000000000F0 01030200433875"))

    def test_only_zeros_or_silence_is_timeout(self):
        for response in (b"", b"\0", bytes(12)):
            with self.subTest(response=response):
                with self.assertRaisesRegex(OSError, "timeout at 0x0100"):
                    self.read(response)

    def test_exception_frame_is_reported_with_and_without_noise(self):
        frame = with_crc(b"\x01\x83\x02")
        for noise in (b"", bytes(10) + b"\xF0"):
            with self.subTest(noise=noise):
                with self.assertRaisesRegex(OSError, "exception 0x02 at 0x0100"):
                    self.read(noise + frame)


class FirmwareTests(unittest.TestCase):
    def test_independent_mppt_and_pzem_scripts(self):
        for test_module, expected in ((test_mppt, "MPPT OK:"), (test_pzem, "PZEM OK:")):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                test_module.run()
            self.assertIn(expected, output.getvalue())

    def test_independent_wifi_script(self):
        class WLAN:
            def active(self, state=None):
                return True

            def connect(self, ssid, *password):
                self.ssid = ssid
                self.connected = True

            def isconnected(self):
                return getattr(self, "connected", False)

            def ifconfig(self):
                return ("192.0.2.1", None, None, None)

        import network
        network.WLAN = lambda _: WLAN()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            test_wifi.run()
        self.assertIn("Wi-Fi OK: 192.0.2.1", output.getvalue())

    def test_sequential_uart_and_values(self):
        uart = UART(tx=Pin(23))
        direction = Pin(10)
        mppt = main.read_mppt(uart, direction)
        self.assertEqual(direction.value(), 0)
        self.assertEqual(mppt["SOC"], 66)
        self.assertEqual(mppt["Charge_I"], 1.54)
        self.assertEqual(mppt["Charge_P_est"], 19.25)
        self.assertEqual(mppt["PV1_I"], 0.41)
        self.assertEqual(mppt["PV1_P"], 20)
        ac = main.read_pzem(uart)
        self.assertEqual(uart.tx_pin, 9)
        self.assertEqual(ac["Load_V"], 230.1)
        self.assertEqual(ac["Load_I"], 1.234)
        self.assertEqual(ac["Load_P"], 20.2)
        self.assertEqual(ac["Load_E_Wh"], 17)

    def test_battery_balance_matches_calibration_point(self):
        # 65.5 W AC at 12.3 V with 0.5 A idle implies ~6.48 A inverter draw.
        result = battery_balance(12.3, 0.0, 65.5)
        self.assertAlmostEqual(result["Inverter_draw_est_A"], 6.48, places=2)
        self.assertAlmostEqual(result["Bat_net_est_A"], -6.48, places=2)
        self.assertAlmostEqual(result["Bat_net_est_W"], -79.75, places=2)
        self.assertEqual(result["Bat_mode_est"], "discharging")

    def test_battery_balance_second_calibration_point(self):
        # Same constants must reproduce the 100 W point: clamp read 9.9 A.
        result = battery_balance(12.2, 0.0, 101.4)
        self.assertAlmostEqual(result["Inverter_draw_est_A"], 9.9, delta=0.1)
        self.assertEqual(result["Bat_mode_est"], "discharging")

    def test_battery_balance_charging_and_idle(self):
        charging = battery_balance(12.3, 1.54, 0.0)
        self.assertEqual(charging["Bat_mode_est"], "charging")
        self.assertGreater(charging["Bat_net_est_A"], 0)
        idle = battery_balance(12.3, 0.5, 0.0)
        self.assertEqual(idle["Bat_mode_est"], "idle")

    def test_battery_balance_rejects_invalid_input(self):
        with self.assertRaises(ValueError):
            battery_balance(0, 0.0, 65.5)
        with self.assertRaises(ValueError):
            battery_balance(12.3, 0.0, -1)

    def test_invalid_pzem_crc(self):
        frame = with_crc(b"\x01\x04\x14" + bytes(20))
        corrupted = frame[:-1] + bytes((frame[-1] ^ 1,))
        with self.assertRaises(OSError):
            decode_pzem(corrupted, 1)

    def test_firebase_only_bank_two_paths_and_timestamp(self):
        sent = []

        class Socket:
            def settimeout(self, _):
                pass

            def connect(self, address):
                self.address = address

            def write(self, packet):
                sent.append(packet)
                return len(packet)

            def read(self, count):
                return self.status.pop(0) if self.status else b""

            def close(self):
                pass

            status = list(map(lambda byte: bytes((byte,)), b"HTTP/1.1 204 No Content\r\n"))

        original_socket, original_ssl = firebase.socket, firebase.ssl
        firebase.socket = types.SimpleNamespace(
            AF_INET=2, SOCK_STREAM=1,
            getaddrinfo=lambda host, port: [(2, 1, 0, "", ("127.0.0.1", port))],
            socket=lambda *args: Socket())
        firebase.ssl = types.SimpleNamespace(CERT_NONE=0, wrap_socket=lambda sock, **kwargs: sock)
        try:
            firebase.firebase_send("PUT", "vivo", {"SOC": 66})
            request = b"".join(sent)
            self.assertIn(b"PUT /vivo/BANCO_2.json?print=silent", request)
            self.assertNotIn(b"BANCO_1", request)
            body = json.loads(request.split(b"\r\n\r\n", 1)[1])
            self.assertEqual(body["timestamp"], {".sv": "timestamp"})
            self.assertEqual(body["banco_id"], "BANCO_2")
        finally:
            firebase.socket, firebase.ssl = original_socket, original_ssl


if __name__ == "__main__":
    unittest.main()
