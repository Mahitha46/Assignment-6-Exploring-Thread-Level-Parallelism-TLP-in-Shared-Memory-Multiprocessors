# parse_stats.py — robust IPC from committedInsts/numCycles for MinorCPU
import os, re, csv
from glob import glob

dirs = sorted(glob("m5out_op*_is*_T*"))
if not dirs:
    raise SystemExit("No run directories found. Did the runs complete?")

def read_stats(path):
    d = {'comm_inst': {}, 'cycles': {}, 'ipc': {}}
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith("sim_seconds"):
                d['sim_seconds'] = float(line.split()[1])
            m = re.match(r'^system\.cpu(\d+)\.committedInsts\s+(\d+)', line)
            if m: d['comm_inst'][int(m.group(1))] = int(m.group(2))
            m = re.match(r'^system\.cpu(\d+)\.numCycles\s+(\d+)', line)
            if m: d['cycles'][int(m.group(1))] = int(m.group(2))
            m = re.match(r'^system\.cpu(\d+)\.ipc\s+([0-9\.eE+-]+)', line)
            if m: d['ipc'][int(m.group(1))] = float(m.group(2))
    for i, inst in d['comm_inst'].items():
        cyc = d['cycles'].get(i, 0)
        if i not in d['ipc']:
            d['ipc'][i] = (inst / cyc) if cyc else 0.0
    return d

def parse_meta(dirname):
    m = re.match(r'^m5out_op(\d+)_is(\d+)_T(\d+)$', os.path.basename(dirname))
    if not m: return None
    return dict(opLat=int(m.group(1)), issueLat=int(m.group(2)), threads=int(m.group(3)))

rows = []
for d in dirs:
    meta = parse_meta(d)
    if not meta: continue
    stats_path = os.path.join(d, "stats.txt")
    if not os.path.exists(stats_path):
        print(f"Warning: missing stats.txt in {d}")
        continue
    s = read_stats(stats_path)
    t = meta['threads']
    total_inst = sum(s['comm_inst'].get(i, 0) for i in range(t))
    total_cycles = sum(s['cycles'].get(i, 0) for i in range(t))
    per_cpu_ipc = [s['ipc'].get(i, 0.0) for i in range(t)]
    avg_ipc = sum(per_cpu_ipc)/t if t > 0 else 0.0
    avg_cpi = (1.0/avg_ipc) if avg_ipc > 0 else 0.0
    rows.append({
        'outdir': os.path.basename(d),
        'opLat': meta['opLat'],
        'issueLat': meta['issueLat'],
        'threads': t,
        'sim_seconds': s.get('sim_seconds', 0.0),
        'committedInsts_total': total_inst,
        'numCycles_total': total_cycles,
        'IPC_avg': avg_ipc,
        'CPI_avg': avg_cpi
    })

if not rows:
    raise SystemExit("No stats found in any run directories. Check console.log for errors.")

rows.sort(key=lambda r: (r['opLat'], r['threads']))
with open('results.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print(f"Wrote results.csv with {len(rows)} rows.")
