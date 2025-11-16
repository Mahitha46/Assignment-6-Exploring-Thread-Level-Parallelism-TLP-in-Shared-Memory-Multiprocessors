# run_daxpy_minor.py — gem5 SE config with MinorCPU and tunable Float/SIMD FU
# Example:
#   ~/gem5/build/X86/gem5.opt --outdir=m5out_test run_daxpy_minor.py \
#     --binary ./daxpy_mt --size 1000000 --threads 2 --a 2.0 --opLat 3 --issueLat 4

import m5
from m5.objects import *
import argparse, sys

parser = argparse.ArgumentParser()
parser.add_argument('--threads', type=int, default=4)
parser.add_argument('--size', type=int, default=1000000)
parser.add_argument('--a', type=float, default=2.0)
parser.add_argument('--binary', type=str, default='daxpy_mt')
parser.add_argument('--opLat', type=int, default=3)
parser.add_argument('--issueLat', type=int, default=4)
parser.add_argument('--sysclk', type=str, default='2GHz')
parser.add_argument('--mem', type=str, default='4GB')
parser.add_argument('--cpu_freq', type=str, default='2GHz')
parser.add_argument('--l1i', type=str, default='32kB')
parser.add_argument('--l1d', type=str, default='32kB')
parser.add_argument('--l2',  type=str, default='1MB')
parser.add_argument('--l1i_assoc', type=int, default=2)
parser.add_argument('--l1d_assoc', type=int, default=2)
parser.add_argument('--l2_assoc',  type=int, default=8)
args = parser.parse_args()

if args.opLat + args.issueLat != 7:
    print('ERROR: require opLat + issueLat == 7')
    sys.exit(2)

# Workload (SE)
process = Process()
process.numThreads = args.threads     # ← add this line
process.cmd = [args.binary, str(args.size), str(args.threads), str(args.a)]

system = System()
system.clk_domain = SrcClockDomain(clock=args.sysclk, voltage_domain=VoltageDomain())
system.mem_mode = 'timing'
system.mem_ranges = [AddrRange(args.mem)]

class L1ICache(Cache):
    assoc = args.l1i_assoc
    size = args.l1i
    tag_latency = 2; data_latency = 2; response_latency = 2
    mshrs = 16; tgts_per_mshr = 12

class L1DCache(Cache):
    assoc = args.l1d_assoc
    size = args.l1d
    tag_latency = 2; data_latency = 2; response_latency = 2
    mshrs = 16; tgts_per_mshr = 12

class L2Cache(Cache):
    assoc = args.l2_assoc
    size = args.l2
    tag_latency = 12; data_latency = 12; response_latency = 12
    mshrs = 32; tgts_per_mshr = 12

# CPUs
num_cpus = args.threads
system.cpu = [MinorCPU() for _ in range(num_cpus)]
for c in system.cpu:
    c.clk_domain = SrcClockDomain(clock=args.cpu_freq, voltage_domain=VoltageDomain())

# Robust FU mapping for Float/SIMD across gem5 versions
def make_fu_pool(opLat, issueLat):
    from m5.objects import MinorFUPool, FUDesc
    return MinorFUPool(funcUnits=[
        FUDesc(opClasses=['IntAlu'],  opLat=1,  issueLat=1,  count=2),
        FUDesc(opClasses=['IntMult'], opLat=3,  issueLat=1,  count=1),
        FUDesc(opClasses=['IntDiv'],  opLat=12, issueLat=12, count=1),
        FUDesc(opClasses=['Branch'],  opLat=1,  issueLat=1,  count=1),
        FUDesc(opClasses=['MemRead'],  opLat=2, issueLat=2, count=2),
        FUDesc(opClasses=['MemWrite'], opLat=2, issueLat=2, count=2),
        FUDesc(opClasses=[
            'FloatAdd','FloatCmp','FloatCvt','FloatMult','FloatDiv','FloatSqrt',
            'SimdAdd','SimdAlu','SimdCmp','SimdShift','SimdMult','SimdDiv','SimdMisc'
        ], opLat=opLat, issueLat=issueLat, count=1),
    ])

for c in system.cpu:
    c.executeFuncUnits = make_fu_pool(args.opLat, args.issueLat)

# Buses & caches
system.membus = SystemXBar()
system.l2bus = CoherentXBar()
system.l2cache = L2Cache()
system.l2cache.cpu_side = system.l2bus.mem_side_ports
system.l2cache.mem_side = system.membus.cpu_side_ports

for cpu in system.cpu:
    cpu.icache = L1ICache(); cpu.dcache = L1DCache()
    cpu.icache.connectCPU(cpu.ifetch); cpu.dcache.connectCPU(cpu.dcache_port)
    cpu.toL2 = CoherentXBar()
    cpu.icache.connectBus(cpu.toL2); cpu.dcache.connectBus(cpu.toL2)
    cpu.toL2.mem_side_ports = system.l2bus.cpu_side_ports

system.mem_ctrl = MemCtrl()
system.mem_ctrl.dram = DDR4_2400_8x8()
system.mem_ctrl.dram.range = system.mem_ranges[0]
system.mem_ctrl.port = system.membus.mem_side_ports

for cpu in system.cpu:
    cpu.createThreads()
    cpu.workload = process

system.system_port = system.membus.cpu_side_ports
root = Root(full_system=False, system=system)
m5.instantiate()

print(f'Starting simulation with threads={args.threads} N={args.size} a={args.a} '
      f'FloatSimd opLat={args.opLat} issueLat={args.issueLat}')
exit_event = m5.simulate()
print(f'Exiting @ tick {m5.curTick()} because {exit_event.getCause()}')
