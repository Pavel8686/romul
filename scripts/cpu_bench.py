"""V4.0: замер CPU/RAM для выбора n_threads под llama.cpp. Без torch/psutil."""
import os, platform, time

def main():
    print("=" * 60)
    print("CPU BENCH для Romul v4.0")
    print("=" * 60)
    print(f"Platform: {platform.platform()}")
    print(f"Processor: {platform.processor()}")
    print(f"Logical cores: {os.cpu_count()}")

    try:
        import ctypes
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        m = MEMORYSTATUSEX()
        m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        print(f"RAM total: {m.ullTotalPhys/1e9:.1f} GB, available: {m.ullAvailPhys/1e9:.1f} GB")
    except Exception as e:
        print(f"RAM: не удалось измерить ({e})")

    t0 = time.time()
    s = 0
    for i in range(10_000_000):
        s += i
    dt = time.time() - t0
    print(f"py-loop 10^7: {dt:.2f}s ({10_000_000/dt/1e6:.1f} Mops/s)")

    print("\nРекомендация n_threads для Llama:",
          max(1, (os.cpu_count() or 4) // 2), "(половина логических)")

if __name__ == "__main__":
    main()