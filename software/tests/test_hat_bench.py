"""Hardware-free integration tests for both collection paths and the report."""
from contextlib import nullcontext, redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hat_bench as bench
from hat_report import render_report


class HatBenchTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def run_cli(self, *args):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            bench.main(list(args))

    def simulate(self, setup='discrete', fault='none', axis=3):
        path = self.root / f'{setup}-{fault}-{axis}.json'
        with patch('serial.Serial', side_effect=AssertionError('opened serial')):
            self.run_cli('simulate', '--setup', setup, '--rounds', '3',
                         '--fault', fault, '--axis', str(axis), '--every', '2', '--out', str(path))
        return json.loads(path.read_text(encoding='utf-8'))

    def test_every_fault_reaches_real_parser_and_recovers_next_round(self):
        cases = [('drop', 3, [3], 'timeout'), ('drop', 14, [14], 'timeout'),
                 ('checksum', 10, [10], 'bad_checksum'), ('length', 1, [1], 'bad_length'),
                 ('reorder', 4, [], None), ('duplicate', 3, [3, 4], 'bad_id'),
                 ('truncated', 10, [10], 'timeout'), ('truncated', 15, [15], 'timeout')]
        for fault, axis, lost, error in cases:
            with self.subTest(fault=fault, axis=axis):
                result = self.simulate(fault=fault, axis=axis)
                for row in result['samples']:
                    missing = [int(k) for k, v in row['axes'].items() if v is None]
                    self.assertEqual(missing, lost if row['round'] == 2 else [])
                    self.assertEqual(row['errors'], {key: int(key == error and row['round'] == 2)
                                                     for key in bench.ERRORS})
                    for sid, data in row['axes'].items():
                        if data:
                            self.assertEqual(data['temp_c'], 25 + int(sid) % 4)
                            self.assertEqual(data['voltage_v'], 7.4)

    def test_only_six_specific_read_packets_allowed(self):
        port = bench.SimPort('none', 3, 1)
        guard = bench.ReadOnly(port)
        with patch.object(port, 'write', wraps=port.write) as write:
            for packet in (bench.frame(1, 3, b'\x28\x01'), bench.frame(254, 0x83, b''),
                           bench.frame(1, 2, b'\x28\x1a'), bench.SYNC[:-1], b''):
                with self.assertRaises(ValueError):
                    guard.write(packet)
            write.assert_not_called()
            for packet in bench.REQUESTS:
                self.assertEqual(guard.write(packet), len(packet))
            self.assertEqual(write.call_count, 6)
        with patch.object(port, 'write', return_value=1):
            with self.assertRaises(IOError):
                guard.write(bench.SYNC)

    def test_stress_uses_port_lock_and_does_not_log_device_name(self):
        path = self.root / 'test.json'
        port = bench.SimPort('none', 3, 1)
        with patch('runtime.ownership', return_value=nullcontext()) as lock, \
                patch('serial.Serial', return_value=nullcontext(port)) as serial:
            self.run_cli('stress', '--port', 'PRIVATE', '--confirm-read-only', '--setup', 'hat',
                         '--condition', 'bench', '--revision', 'A', '--rounds', '1', '--out', str(path))
            lock.assert_called_once()
            serial.assert_called_once_with('PRIVATE', 1000000, timeout=.005,
                                           write_timeout=.05, exclusive=True)
        raw = path.read_text(encoding='utf-8')
        self.assertNotIn('PRIVATE', raw)
        self.assertEqual(json.loads(raw)['source'], 'serial')

    def test_unsafe_combinations_rejected_before_open(self):
        with patch('serial.Serial', side_effect=AssertionError('opened')):
            for opts in ([], ['--confirm-read-only', '--fault', 'drop'],
                         ['--confirm-read-only', '--rounds', '0'],
                         ['--confirm-read-only', '--period-ms', '-5']):
                with self.assertRaises(SystemExit):
                    self.run_cli('stress', '--port', 'NO', '--setup', 'hat', '--revision', 'A',
                                 '--condition', 'bench', '--out', str(self.root / 'x'), *opts)

    def test_report_and_no_overwrite(self):
        base = self.simulate(fault='drop')
        hat = self.simulate('hat', 'reorder')
        path = self.root / 'diff.md'
        args = ('compare', str(self.root / 'discrete-drop-3.json'),
                str(self.root / 'hat-reorder-3.json'), '--out', str(path))
        self.run_cli(*args)
        text = path.read_text(encoding='utf-8')
        self.assertEqual(text, render_report(base, hat))
        for item in ('模拟数据', '丢包', '乱序', '97.78%', '左腿 03 | 1 | 0 | -1',
                     '完整轮数 | 2 | 3 | +1'):
            self.assertIn(item, text)
        with self.assertRaises(SystemExit):
            self.run_cli(*args)

    def test_report_rejects_incompatible_or_broken_data(self):
        base, hat = self.simulate(), self.simulate('hat')
        for key, value in [('source', 'serial'), ('period_ms', 10), ('rounds', 4),
                           ('condition', 'other'), ('setup', 'discrete'), ('baud', 9600)]:
            with self.assertRaises(ValueError):
                render_report(base, {**hat, key: value})
        for value in (float('nan'), -1, True):
            damaged = deepcopy(hat)
            damaged['samples'][0]['elapsed_ms'] = value
            with self.assertRaises(ValueError):
                render_report(base, damaged)
        del hat['samples'][0]['axes']['3']
        with self.assertRaises(ValueError):
            render_report(base, hat)

    def test_no_replies_and_nonzero_status(self):
        base, hat = self.simulate(), self.simulate('hat')
        for row in base['samples']:
            row['axes'] = dict.fromkeys(row['axes'])
        hat['samples'][0]['axes']['1'].update(status=4, error=2)
        text = render_report(base, hat)
        self.assertIn('无数据', text)
        self.assertIn('状态寄存器非零（包） | 0 | 1', text)
        self.assertIn('应答错误字节非零（包） | 0 | 1', text)
