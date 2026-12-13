"""Stage schedules of the staged rounding (no torch: round_gpu.py and order_model.py both read them)."""


# Team ThemBones' stage schedules (chem_cd7_round.py, Apache-2.0, read as text): cumulative frozen shares
_FULL_LEFT = (0.9995, 0.999, 0.9975, 0.995, 0.99, 0.98, 0.965, 0.95, 0.925, 0.9, 0.86, 0.82, 0.77, 0.72, 0.66, 0.6, 0.54,
              0.48, 0.42, 0.36, 0.3, 0.25, 0.2, 0.16, 0.12, 0.09, 0.065, 0.045, 0.03, 0.02, 0.012, 0.006, 0.0)
_LONG_LEFT = (0.9995, 0.999, 0.998, 0.997, 0.9955, 0.994, 0.992, 0.99, 0.9875, 0.985, 0.98, 0.975, 0.97, 0.965, 0.96, 0.95,
              0.94, 0.93, 0.92, 0.91, 0.9, 0.885, 0.87, 0.855, 0.84, 0.82, 0.8, 0.78, 0.76, 0.74, 0.72, 0.69, 0.66, 0.63, 0.6,
              0.57, 0.54, 0.51, 0.48, 0.45, 0.42, 0.39, 0.36, 0.33, 0.3, 0.27, 0.24, 0.21, 0.18, 0.15, 0.125, 0.1, 0.08, 0.06,
              0.045, 0.03, 0.02, 0.012, 0.006, 0.0)


def schedule(name):
    """Cumulative frozen shares of a named schedule: full (33 stages), long (60), fineK (long, every stage cut in K)."""
    if name == 'full':
        return [round(1.0 - f, 4) for f in _FULL_LEFT]
    long_ = [round(1.0 - f, 5) for f in _LONG_LEFT]
    if name == 'long':
        return long_
    if name.startswith('fine'):
        k, out, prev = int(name[4:]), [], 0.0
        for f in long_:
            out += [round(prev + (f - prev) * j / k, 7) for j in range(1, k + 1)]
            prev = f
        return out
    raise SystemExit(f'unknown schedule {name}')
