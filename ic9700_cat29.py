"""

Tests only CI-V command 29 of the DF4MC patched IC-9700. Automatic, about 10 seconds.

MAIN is tested while SUB is selected, and SUB while MAIN is selected.

For every setting: read, change, read again, look at the other receiver, restore. Never transmits.

Best in VFO mode, with SUB on and satellite mode off. Do not touch the radio during the test.

Set USB SEND and USB Keying to OFF first (SET > Connectors), because opening the port can switch the DTR and RTS lines for a moment.

"""

import argparse, sys, time, serial

P = argparse.ArgumentParser()

P.add_argument('port')
P.add_argument('-b', '--baud', type=int, default=115200)
P.add_argument('-a', '--addr', default='A2')
P.add_argument('-v', '--verbose', action='store_true', help='show all bytes')

A = P.parse_args()

RADIO, ME = int(A.addr, 16), 0xE0
S = serial.Serial(None, A.baud, timeout=1)
S.dtr = S.rts = False
S.port = A.port
S.open() # DTR and RTS off: no TX

OK, NG, NAME, H = b'\xfb', b'\xfa', ('MAIN', 'SUB'), bytes.fromhex
count = dict(ok=0, refused=0, WRONG=0); notes = []


def ask(c):
    c = H(c) if isinstance(c, str) else c
    S.reset_input_buffer()
    S.write(bytes([0xFE, 0xFE, RADIO, ME]) + c + b'\xfd')
    while True:
        f = S.read_until(b'\xfd')
        if A.verbose: print('      %-32s -> %s' % (c.hex(' '), f.hex(' ')))
        if not f.endswith(b'\xfd'): return b''
        f = f.lstrip(b'\xfe')
        if f[:2] == bytes([ME, RADIO]): return f[2:-1]

def get(r, c):
    k = bytes([0x29, r]) + H(c); a = ask(k)
    return a[len(k):] if a[:len(k)] == k else b''

def put(r, c, v=b''):
    return ask(bytes([0x29, r]) + H(c) + v)

def mark(x, note=''):
    count[x] += 1; note and notes.append(note)
    return x


num = lambda b: int(b.hex()); hz = lambda b: int(b[::-1].hex())
freq = lambda n: H('%010d' % n)[::-1]
level = lambda b: H('%04d' % (num(b) + (32 if num(b) < 200 else -32)))
flip = lambda b: bytes([b[0] ^ 1])
up = lambda b: freq(hz(b) + 1000); down = lambda b: freq(hz(b) - 1000)
two = lambda x, y: lambda b: H(y) if b == H(x) else H(x)


FIRST = [('03', '05', 'frequency', (up, down)), ('04', '06', 'mode and filter', two('0101', '0501')), ('2500', 0, 'frequency, VFO 00', (up, down)), ('2501', 0, 'frequency, VFO 01', (up, down)),
         ('2600', 0, 'mode, VFO 00', two('010001', '050001')), ('2601', 0, 'mode, VFO 01', two('010001', '050001')), ('10', 0, 'tuning step', two('01', '02')), ('11', 0, 'attenuator', two('10', '00')),
         ('1401', 0, 'AF level', level), ('1402', 0, 'RF gain', level), ('1403', 0, 'squelch', level), ('1602', 0, 'preamp', flip), ('1665', 0, 'IP+', flip), ('165D', 0, 'tone type', two('01', '00')),
         ('1B00', 0, 'tone frequency', two('000885', '001000')), ('1B01', 0, 'TSQL frequency', two('000885', '001000')), ('2100', 0, 'RIT frequency', two('000100', '000200')), ('2101', 0, 'RIT', flip)]

USB = [('1406', 0, 'NR level', level), ('1412', 0, 'NB level', level), ('140D', 0, 'notch position', level), ('1407', 0, 'PBT inner', level), ('1408', 0, 'PBT outer', level), ('1622', 0, 'noise blanker', flip), ('1640', 0, 'noise reduction', flip),
       ('1641', 0, 'auto notch', flip), ('1648', 0, 'manual notch', flip), ('1657', 0, 'notch width', two('01', '02')), ('1612', 0, 'AGC', two('01', '02')), ('1A03', 0, 'filter width', two('20', '30')), ('1A04', 0, 'AGC time', two('03', '05')),
       ('1656', 0, 'filter shape', flip), ('1A06', 0, 'DATA mode', two('0101', '0000'))]

ONLY = [('0C', 'duplex offset'), ('0F', 'split and duplex'), ('1501', 'squelch open?'), ('1502', 'S-meter'), ('1505', 'tone squelch open?'), ('1507', 'overflow'), ('1642', 'tone'), ('1643', 'TSQL'), ('164B', 'DTCS'), ('165B', 'digital squelch'), ('1A0A', 'overflow sign'), ('1B02', 'DTCS code'), ('1B07', 'CSQL code')]

SHARED = ('1656', '1A04')


def setting(r, c, w, name, new):
    o, w, where = 1 - r, w or c, '%s %s (29 0%d %s): ' % (NAME[r], name, r, c)
    old, other, sel = get(r, c), get(o, c), ask('07D2')
    if not old:
        return mark('refused')
    for f in new if isinstance(new, tuple) else (new,):
        n = f(old)
        a = put(r, w, n)
        if a != NG: break
    else:
        return mark('refused')
    now, oth, s2 = get(r, c), get(o, c), ask('07D2')
    b = put(r, w, old); back = get(r, c)
    steps = len(n) == 2 and c[:2] == '14' and now != old and len(now) == 2 and abs(num(now) - num(n)) <= 16
    if a != OK or b != OK:
        return mark('WRONG', where + 'answers %s, %s' % (a.hex() or 'none', b.hex() or 'none'))
    if now != n and not steps:
        return mark('WRONG', where + 'wanted %s, got %s' % (n.hex(), now.hex()))
    if oth != other and c not in SHARED:
        return mark('WRONG', where + '%s has changed too, %s -> %s' % (NAME[o], other.hex(), oth.hex()))
    if s2 != sel:
        return mark('WRONG', where + 'the selected receiver has changed')
    return mark('ok') if back == old else mark('WRONG', where + 'not restored, %s -> %s' % (old.hex(), back.hex()))

def reading(r, c, name):
    a = ask(bytes([0x29, r]) + H(c))
    k = bytes([0x29, r]) + H(c)
    return mark('refused') if a == NG else mark('ok') if a[:len(k)] == k and len(a) > len(k) else mark('WRONG', '%s %s: %s' % (NAME[r], name, a.hex(' ') or 'no answer'))

def table(rows, f):
    for c, name, *x in rows:
        t = []
        for r in RX:
            ask('07D%d' % (1 - r if len(RX) > 1 else r)); t.append(f(r, c, name, *x))
        print('  29 rr %-6s %-20s' % (H(c).hex(' ').upper(), name) + ''.join('%-9s' % v for v in t))

def snapshot():
    return [{c: get(r, c) for c, *_ in FIRST[:1] + FIRST[1:2] + [x for x in USB if x[0] == '1A06'] + FIRST[2:] + USB} for r in RX]

def restore(keep):
    for _ in (0, 1):
        for r, k in zip(RX, keep):
            for c, v in k.items():
                if v and get(r, c) != v: put(r, {'03': '05', '04': '06'}.get(c, c), v)
    return ['%s %s was %s, is %s' % (NAME[r], c, v.hex(), get(r, c).hex()) for r, k in zip(RX, keep) for c, v in k.items() if get(r, c) not in (v, b'')]


if not ask('1900'):
    sys.exit('No answer. Check port, baud rate (CI-V USB Baud Rate) and address.')

if not get(0, '03'):
    sys.exit('This firmware has no command 29. It needs version 1.4 or newer.')

sel, sub, sat = (ask(c)[-1] for c in ('07D2', '1659', '165A')); RX = (0, 1) if sub or sat else (0,)

print('IC-9700, command 29.  Selected: %s, SUB %s%s\n' % (NAME[sel], 'on' if sub else 'OFF, so only MAIN is tested', ', SATELLITE MODE: many commands are refused' if sat else ''))
print('  %-33s' % 'command' + ''.join('%-9s' % NAME[r] for r in RX)); keep = snapshot()

try:
    table([(c, n, w, f) for c, w, n, f in FIRST], lambda r, c, n, w, f: setting(r, c, w, n, f))
    for r in RX:
        put(r, '06', H('0101'))
    table([(c, n, w, f) for c, w, n, f in USB], lambda r, c, n, w, f: setting(r, c, w, n, f))
    table(ONLY, reading)
    no = ['29', '290203', '29011C00', '29001C00', '29011900', '290107D2', '29011659', '2901290003'] + ([] if len(RX) > 1 else ['290103']); w = [c for c in no if ask(c) != NG]
    print('  %-33s%s' % ('forbidden commands are refused', mark('WRONG', 'not refused: ' + ', '.join(w)) if w else mark('ok')))
    f, t = [get(r, '03') for r in RX], time.time()
    e = sum(get(r, '03') != f[i] for _ in range(200 // len(RX)) for i, r in enumerate(RX)); t = time.time() - t
    print('  %-33s%s   %.0f per second' % ('200 commands in turn', mark('WRONG', '%d of 200 wrong' % e) if e else mark('ok'), 200 / t))
except KeyboardInterrupt:
    print('\nStopped.')
finally:
    d = restore(keep); ask('07D%d' % sel); print('  %-33s%s' % ('all settings restored', mark('WRONG', 'not restored: ' + '; '.join(d)) if d else mark('ok')))

print('\nok %(ok)d, refused %(refused)d, WRONG %(WRONG)d' % count + ('   (refused: not possible in this mode or in memory mode)' if count['refused'] else '')); [print('  ' + n) for n in notes]; sys.exit(count['WRONG'] > 0)
