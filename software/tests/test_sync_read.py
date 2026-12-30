"""Byte-level tests with no hardware or controller loop."""
from io import BytesIO
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vendor.feetech import BusError, FeetechBus


def reply(sid, data=None, error=0):
    if data is None:
        data = bytes([sid]) * 26
    body = bytes([sid, len(data) + 2, error]) + data
    return b'\xff\xff' + body + bytes([~sum(body) & 255])


class Wire:
    timeout = 0.005

    def __init__(self, *responses):
        self.responses = iter(responses)
        self.requests = []

    def reset_input_buffer(self):
        self.rx = BytesIO()

    def write(self, packet):
        self.requests.append(packet)
        self.rx = BytesIO(next(self.responses))
        return len(packet)

    def read(self, n):
        return self.rx.read(n)


class SyncReadTests(unittest.TestCase):
    def test_each_single_loss_is_local(self):
        ids = list(range(1, 11))
        for lost in ids:
            with self.subTest(lost=lost):
                wire = Wire(b''.join(reply(i) for i in ids if i != lost))
                bus = FeetechBus(None, ser=wire)
                result = bus.sync_read(ids, 40, 26)
                self.assertEqual(list(result), ids)
                self.assertEqual(result, {i: None if i == lost else (0, bytes([i])*26) for i in ids})
                self.assertEqual(bus.stats['timeout'], 1)
                self.assertEqual(bus.stats['bad_id'], 0)
                self.assertEqual(len(wire.requests), 1)

    def test_reordering_preserves_status_and_data(self):
        wire = Wire(reply(3, error=4) + reply(1) + reply(2))
        result = FeetechBus(None, ser=wire).sync_read(iter([1, 2, 3]), 40, 26)
        self.assertEqual(list(result), [1, 2, 3])
        self.assertEqual(result[3], (4, bytes([3])*26))
        self.assertEqual(result[1], (0, bytes([1])*26))
        self.assertEqual(result[2], (0, bytes([2])*26))

    def test_duplicate_invalidates_axis_and_unknown_is_not_substituted(self):
        wire = Wire(reply(2) + reply(2) + reply(9) + reply(4))
        bus = FeetechBus(None, ser=wire)
        result = bus.sync_read([1, 2, 3, 4], 40, 26)
        self.assertEqual(result, {1: None, 2: None, 3: None, 4: (0, bytes([4])*26)})
        self.assertEqual(bus.stats['bad_id'], 2)

    def test_bad_frames_do_not_hide_the_next_valid_frame(self):
        for packet in (b'\xff\xff\x01\x00', b'\xff\xff\x01\x01\x00',
                       reply(1, b'x'), reply(1)[:-1] + b'\x00'):
            with self.subTest(packet=packet):
                bus = FeetechBus(None, ser=Wire(packet + reply(2)))
                result = bus.sync_read([1, 2], 40, 26)
                self.assertEqual(result, {1: None, 2: (0, bytes([2])*26)})
                self.assertEqual(bus.stats['bad_length'] + bus.stats['bad_checksum'], 1)

    def test_missing_feedback_is_not_reused(self):
        bus = FeetechBus(None, ser=Wire(reply(1) + reply(2), reply(2)))
        self.assertTrue(all(bus.sync_read([1, 2], 40, 26).values()))
        self.assertIsNone(bus.sync_read([1, 2], 40, 26)[1])

    def test_single_read_remains_strict(self):
        bus = FeetechBus(None, ser=Wire(reply(2), b'\xff\xff\x01\x00'))
        for _ in range(2):
            with self.assertRaises(BusError):
                bus.read(1, 40, 26)
