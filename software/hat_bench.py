"""FT HD1910M read-only communication benchmark. See README.md."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import time

from hat_report import render_report
from vendor.feetech import BusError, FeetechBus

LEGS = tuple(range(1, 11))
HEAD = tuple(range(11, 16))
AXES = LEGS + HEAD
BAUD = 1_000_000
TIMEOUT = 0.005
ERRORS = ('timeout', 'bad_id', 'bad_checksum', 'bad_length')
FAULTS = ('none', 'drop', 'checksum', 'reorder', 'duplicate', 'truncated', 'length')


def frame(sid, opcode, data):
    body = bytes([sid, len(data) + 2, opcode]) + data
    return b'\xff\xff' + body + bytes([255 - sum(body) % 256])


# Exactly the same read requests as the D control cycle. No generic passthrough.
SYNC = frame(254, 0x82, bytes([40, 26, *LEGS]))
REQUESTS = {SYNC: LEGS, **{frame(i, 2, bytes([40, 26])): (i,) for i in HEAD}}


class ReadOnly:
    def __init__(self, port):
        self.port = port
        self.timeout = port.timeout

    def write(self, packet):
        if bytes(packet) not in REQUESTS:
            raise ValueError('拒绝非指定只读请求')
        if self.port.write(packet) != len(packet):
            raise IOError('只读请求未完整发送')
        return len(packet)

    def read(self, size):
        return self.port.read(size)

    def reset_input_buffer(self):
        self.port.reset_input_buffer()


class SimPort:
    """Generate wire bytes, never measurements. Exercise the actual receiver."""
    timeout = TIMEOUT

    def __init__(self, fault, axis, every):
        self.fault = fault
        self.axis = axis
        self.every = every
        self.round = 0

    def reset_input_buffer(self):
        self.buffer = BytesIO()

    @staticmethod
    def response(sid):
        data = bytearray(26)
        data[22:24] = bytes([74, 25 + sid % 4])  # synthetic 0.1 V / °C
        return frame(sid, 0, data)

    def write(self, packet):
        if packet == SYNC:
            self.round += 1
        ids = REQUESTS[packet]
        replies = [self.response(i) for i in ids]
        if self.axis in ids and self.round % self.every == 0:
            i = ids.index(self.axis)
            p = replies[i]
            if self.fault == 'drop':
                del replies[i]
            elif self.fault == 'checksum':
                replies[i] = p[:-1] + bytes([p[-1] ^ 1])
            elif self.fault == 'reorder':
                j = (i + 1) % len(ids)
                replies[i], replies[j] = replies[j], replies[i]
            elif self.fault == 'duplicate':
                replies[i] = replies[(i + 1) % len(ids)]
            elif self.fault == 'truncated':
                # Only the final reply can be cut without consuming a following frame.
                replies[i] = p[:-3]
            elif self.fault == 'length':
                replies[i] = p[:3] + b'\x00'
        self.buffer = BytesIO(b''.join(replies))
        return len(packet)

    def read(self, size):
        return self.buffer.read(size)


@contextmanager
def open_port(args):
    if args.command == 'simulate':
        if args.fault in ('reorder', 'duplicate') and args.axis not in LEGS:
            raise ValueError('只有 1–10 号同步回读可以模拟乱序和重复')
        if args.fault == 'truncated' and args.axis < 10:
            raise ValueError('截断测试请选择 10–15 号末帧')
        yield SimPort(args.fault, args.axis, args.every)
    else:
        import serial
        from runtime import HERE, ownership

        with ownership(args.port, HERE / '.local/locks'):
            with serial.Serial(args.port, BAUD, timeout=TIMEOUT,
                               write_timeout=0.05, exclusive=True) as port:
                yield port


def read_axes(bus):
    rows = bus.sync_read(LEGS, 40, 26)
    for sid in HEAD:
        try:
            rows[sid] = bus.read(sid, 40, 26)
        except BusError:
            rows[sid] = None
    axes = {}
    for sid in AXES:
        row = rows[sid]
        telemetry = None
        if row is not None:
            err, data = row
            telemetry = dict(voltage_v=data[22] / 10, temp_c=data[23],
                             status=data[25], error=err)
        axes[str(sid)] = telemetry
    return axes


def measure(args):
    simulated = args.command == 'simulate'
    samples = []
    result = dict(schema=1, source='simulation' if simulated else 'serial',
                  setup=args.setup, revision=args.revision, condition=args.condition,
                  timestamp=datetime.now(timezone.utc).isoformat(), baud=BAUD,
                  rounds=args.rounds, period_ms=args.period_ms, samples=samples)
    if simulated:
        result.update(fault=args.fault, axis=args.axis, every=args.every)
    with open_port(args) as port:
        bus = FeetechBus(None, ser=ReadOnly(port))
        for number in range(1, args.rounds + 1):
            before = bus.stats.copy()
            start = time.monotonic()
            axes = read_axes(bus)
            elapsed = (time.monotonic() - start) * 1000
            errors = {k: bus.stats[k] - before[k] for k in ERRORS}
            samples.append(dict(round=number, elapsed_ms=round(elapsed, 4),
                                axes=axes, errors=errors))
            if not simulated and number < args.rounds:
                # No catch-up bursts after a slow transaction.
                time.sleep(max(0, args.period_ms / 1000 - (time.monotonic() - start)))
    return result


def bounded(limit):
    def parse(text):
        value = int(text)
        if not 1 <= value <= limit:
            raise argparse.ArgumentTypeError(f'范围为 1–{limit}')
        return value
    return parse


def label(text):
    text = text.strip()
    if not text or len(text) > 120 or not text.isprintable():
        raise argparse.ArgumentTypeError('请输入 1–120 个可打印字符')
    return text


def main(argv=None):
    parser = argparse.ArgumentParser(description='FT 15 轴只读通信测试与 HAT 对照')
    sub = parser.add_subparsers(dest='command', required=True)
    sim = sub.add_parser('simulate', help='模拟回包，不打开串口')
    real = sub.add_parser('stress', help='实机只读压测，须独占舵机串口')
    report = sub.add_parser('compare', help='生成分立方案与 HAT 的 Markdown 对照')
    for p in (sim, real, report):
        p.add_argument('--out', type=Path, required=True, help='新文件，禁止覆盖')
    for p in (sim, real):
        p.add_argument('--setup', choices=['discrete', 'hat'], required=True)
        p.add_argument('--rounds', type=bounded(10000), default=100)
        p.add_argument('--period-ms', type=bounded(1000), default=50)
        p.add_argument('--condition', type=label, required=p is real, default='demo')
        p.add_argument('--revision', type=label, required=p is real, default='demo')
    sim.add_argument('--fault', choices=FAULTS, default='none')
    sim.add_argument('--axis', type=bounded(15), default=3)
    sim.add_argument('--every', type=bounded(10000), default=1)
    real.add_argument('--port', required=True)
    real.add_argument('--confirm-read-only', required=True, action='store_true')
    report.add_argument('discrete', type=Path)
    report.add_argument('hat', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.out.exists():
            raise FileExistsError(f'输出已存在 {args.out}')
        args.out.parent.mkdir(parents=True, exist_ok=True)
        if args.command == 'compare':
            data = [json.loads(path.read_text(encoding='utf-8'))
                    for path in (args.discrete, args.hat)]
            output = render_report(*data)
        else:
            result = measure(args)
            output = json.dumps(result, ensure_ascii=False, allow_nan=False) + '\n'
            missing = sum(v is None for row in result['samples'] for v in row['axes'].values())
            print(f"{result['source']}  完成 {args.rounds} 轮，缺失 {missing}/{15*args.rounds} 个回包")
        with args.out.open('x', encoding='utf-8') as stream:
            stream.write(output)
        print(args.out)
    except (OSError, ValueError, RuntimeError, BusError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
