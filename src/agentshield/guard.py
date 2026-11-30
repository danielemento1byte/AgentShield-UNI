"""Vigilancia de recursos para ejecutar inferencia local de forma segura (Windows).

Windows no expone la temperatura de la CPU sin privilegios o software adicional, así que se usan
indicadores indirectos: límite de rendimiento del procesador (<100 % = recorte térmico o de energía),
caída sostenida de tokens/s, RAM disponible y alimentación eléctrica. Si hay lectura de zona
térmica ACPI, también se aplica el umbral en °C.
"""
from __future__ import annotations
import ctypes
import csv
import datetime as dt
import json
import statistics
import subprocess
import time
from pathlib import Path

MIN_FREE_MB = 450         # RAM disponible mínima con el modelo ya cargado
MIN_PERF_LIMIT = 90       # % de límite de rendimiento
MAX_TEMP_C = 85
SLOWDOWN = 0.45           # pausa si la mediana reciente cae por debajo de esta fracción
PAUSE_S = 90


class _Mem(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong)] + [
        (n, ctypes.c_ulonglong) for n in ('total', 'avail', 'tp', 'ap', 'tv', 'av', 'ex')]


def free_ram_mb() -> float:
    try:
        m = _Mem()
        m.dwLength = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.avail / 2**20
    except AttributeError:  # no Windows
        return float('inf')


def sensors() -> dict:
    script = ("$p=Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation -Filter \"Name='_Total'\";"
              "$t=Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation -EA SilentlyContinue|"
              "Measure-Object Temperature -Maximum;$b=Get-CimInstance Win32_Battery -EA SilentlyContinue;"
              "@{perf_limit=$p.PercentPerformanceLimit;load=$p.PercentProcessorUtility;"
              "temp_k=$t.Maximum;battery=$b.BatteryStatus;charge=$b.EstimatedChargeRemaining}|ConvertTo-Json -Compress")
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command', script],
                             capture_output=True, text=True, timeout=30).stdout
        d = json.loads(out)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}
    k = d.pop('temp_k', None)
    d['temp_c'] = round(k - 273.15, 1) if k and 273 < k < 423 else None
    return d


class Guard:
    def __init__(self, log: Path, every_s: float = 60, sleep=time.sleep, probe=sensors, ram=free_ram_mb):
        self.log, self.every_s, self.sleep, self.probe, self.ram = log, every_s, sleep, probe, ram
        self.last_probe = 0.0
        self.last: dict = {}
        self.speeds: list[float] = []
        self.pauses = 0

    def note_speed(self, tokens_per_s: float) -> None:
        if tokens_per_s > 0:
            self.speeds.append(tokens_per_s)

    def reasons(self, state: dict) -> list[str]:
        out = []
        if state['free_mb'] < MIN_FREE_MB:
            out.append(f"RAM disponible {state['free_mb']:.0f} MB")
        if (state.get('perf_limit') or 100) < MIN_PERF_LIMIT:
            out.append(f"límite de rendimiento {state['perf_limit']} %")
        if (state.get('temp_c') or 0) > MAX_TEMP_C:
            out.append(f"temperatura {state['temp_c']} °C")
        if state.get('battery') == 1 and (state.get('charge') or 100) < 40:
            out.append('batería baja sin cargador')
        if len(self.speeds) >= 30:
            base = statistics.median(self.speeds[:20])
            recent = statistics.median(self.speeds[-5:])
            if recent < SLOWDOWN * base:
                out.append(f'caída de velocidad {recent:.1f} vs {base:.1f} tok/s')
        return out

    def _write(self, state: dict, action: str) -> None:
        new = not self.log.exists()
        with self.log.open('a', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            if new:
                w.writerow(['time', 'free_mb', 'perf_limit', 'load', 'temp_c', 'battery', 'tok_s', 'action'])
            w.writerow([dt.datetime.now().isoformat(timespec='seconds'), round(state['free_mb']),
                        state.get('perf_limit'), state.get('load'), state.get('temp_c'), state.get('battery'),
                        round(self.speeds[-1], 2) if self.speeds else '', action])

    def wait_if_needed(self, max_pauses: int = 20) -> None:
        """Bloquea (pausa) mientras haya sobrecalentamiento o saturación."""
        for attempt in range(max_pauses + 1):
            now = time.monotonic()
            probe_due = now - self.last_probe >= self.every_s or attempt
            if probe_due:
                self.last = self.probe()
                self.last_probe = now
            state = {**self.last, 'free_mb': self.ram()}
            why = self.reasons(state)
            if not why:
                if probe_due:
                    self._write(state, 'ok')
                return
            self.pauses += 1
            self._write(state, 'PAUSA: ' + '; '.join(why))
            print('PAUSA de recursos:', '; '.join(why), flush=True)
            self.speeds = self.speeds[:20]  # tras enfriar se vuelve a medir
            self.sleep(PAUSE_S)
        raise RuntimeError('Recursos saturados de forma persistente; ejecución detenida (reanudable).')
