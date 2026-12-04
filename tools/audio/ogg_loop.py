"""Encode a loop to Ogg Opus with wrap-around padding, then mark the padding as pre-skip / end-trim so the decoded
result is exactly the loop, encoded as if it were continuous (no codec seam at the loop point)."""
import struct, subprocess
import numpy as np
PRE, POST = 3840, 1920   # 80 ms decoder warm-up taken from the loop's end, 40 ms look-ahead from its start
def _crc_table():
    t = []
    for i in range(256):
        r = i << 24
        for _ in range(8): r = ((r << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if r & 0x80000000 else (r << 1) & 0xFFFFFFFF
        t.append(r)
    return t
T = _crc_table()
def crc(b):
    c = 0
    for x in b: c = ((c << 8) & 0xFFFFFFFF) ^ T[((c >> 24) & 0xFF) ^ x]
    return c
def pages(d):
    i, out = 0, []
    while i < len(d):
        assert d[i:i + 4] == b'OggS', 'bad page'
        n = d[i + 26]; segs = d[i + 27:i + 27 + n]; size = 27 + n + sum(segs); out.append([i, size]); i += size
    return out
def refresh(buf, off, size):
    buf[off + 22:off + 26] = b'\0\0\0\0'; buf[off + 22:off + 26] = struct.pack('<I', crc(bytes(buf[off:off + size])))
def encode(ff, y, path, br='128k'):
    n = len(y); x = np.vstack([y[-PRE:], y, y[:POST]]).astype(np.float32)
    raw = subprocess.run([ff, '-v', 'error', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', '-', '-c:a', 'libopus', '-b:a', br, '-vbr', 'on',
                          '-application', 'audio', '-map_metadata', '-1', '-f', 'ogg', '-'], input=x.tobytes(), capture_output=True, check=True).stdout
    b = bytearray(raw); P = pages(b)
    h0, s0 = P[0]; body = h0 + 27 + b[h0 + 26]
    assert b[body:body + 8] == b'OpusHead'
    enc_skip = struct.unpack('<H', b[body + 10:body + 12])[0]; skip = enc_skip + PRE
    b[body + 10:body + 12] = struct.pack('<H', skip); refresh(b, h0, s0)
    hl, sl = P[-1]; hp = P[-2][0]
    g_last = struct.unpack('<q', b[hl + 6:hl + 14])[0]; g_prev = struct.unpack('<q', b[hp + 6:hp + 14])[0]
    want = skip + n
    assert g_last - want <= g_last - g_prev, 'end trim longer than the last page'
    assert want > g_prev, 'loop end falls before the last page'
    b[hl + 6:hl + 14] = struct.pack('<q', want); refresh(b, hl, sl)
    open(path, 'wb').write(b)
    return enc_skip
