import atexit
import os
import sys


class _T:
    def __init__(self, stream, fh):
        self._stream = stream
        self._fh = fh

    def write(self, s):
        try:
            self._stream.write(s)
        except Exception:
            pass
        try:
            self._fh.write(s)
        except Exception:
            pass

    def flush(self):
        try:
            self._stream.flush()
        except Exception:
            pass
        try:
            self._fh.flush()
        except Exception:
            pass

    def isatty(self):
        try:
            return bool(self._stream.isatty())
        except Exception:
            return False

    def fileno(self):
        return self._stream.fileno()

    def __getattr__(self, name):
        return getattr(self._stream, name)


_fh = None
try:
    argv0 = sys.argv[0] if (sys.argv and sys.argv[0]) else 'unknown.py'
    d = os.path.dirname(os.path.abspath(argv0))
    stem = os.path.splitext(os.path.basename(argv0))[0]
    outd = os.path.join(d, 'out')
    try:
        os.makedirs(outd, exist_ok=True)
    except Exception:
        outd = d
    _p = os.path.join(outd, stem + '.txt')
    _fh = open(_p, 'w', encoding='utf-8', errors='replace')
    sys.stdout = _T(sys.stdout, _fh)
    sys.stderr = _T(sys.stderr, _fh)

    def _close():
        try:
            _fh.flush()
            _fh.close()
        except Exception:
            pass

    atexit.register(_close)
    print('[tee] output ->', _p)
except Exception:
    pass
