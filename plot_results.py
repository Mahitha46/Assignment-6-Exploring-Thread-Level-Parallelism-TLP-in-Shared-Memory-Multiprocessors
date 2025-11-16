# plot_results.py — plots from results.csv
import csv
from collections import defaultdict
import matplotlib.pyplot as plt

rows = []
with open('results.csv') as f:
    r = csv.DictReader(f)
    for row in r:
        row['opLat'] = int(row['opLat'])
        row['issueLat'] = int(row['issueLat'])
        row['threads'] = int(row['threads'])
        row['sim_seconds'] = float(row['sim_seconds'])
        row['IPC_avg'] = float(row['IPC_avg'])
        rows.append(row)

by_cfg = defaultdict(list)
for row in rows:
    by_cfg[(row['opLat'], row['issueLat'])].append(row)

for key, lst in by_cfg.items():
    lst.sort(key=lambda x: x['threads'])
    base = next((x['sim_seconds'] for x in lst if x['threads']==1), None)
    if base is None: 
        continue
    for x in lst:
        x['speedup'] = base / x['sim_seconds'] if x['sim_seconds']>0 else 0.0

for key, lst in by_cfg.items():
    lst.sort(key=lambda x: x['threads'])
    ts = [x['threads'] for x in lst]
    su = [x.get('speedup', 0.0) for x in lst]
    plt.figure()
    plt.plot(ts, su, marker='o')
    plt.xlabel('Threads'); plt.ylabel('Speedup (vs T=1)')
    plt.title(f'Speedup vs Threads (opLat={key[0]}, issueLat={key[1]})')
    plt.grid(True); plt.savefig(f'speedup_op{key[0]}_is{key[1]}.png', dpi=160)

for key, lst in by_cfg.items():
    lst.sort(key=lambda x: x['threads'])
    ts = [x['threads'] for x in lst]
    ipc = [x['IPC_avg'] for x in lst]
    plt.figure()
    plt.plot(ts, ipc, marker='o')
    plt.xlabel('Threads'); plt.ylabel('Average IPC')
    plt.title(f'IPC vs Threads (opLat={key[0]}, issueLat={key[1]})')
    plt.grid(True); plt.savefig(f'ipc_op{key[0]}_is{key[1]}.png', dpi=160)

print("Saved speedup_*.png and ipc_*.png")
