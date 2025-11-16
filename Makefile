GEM5=~/gem5/build/X86/gem5.opt
CONF=run_daxpy_minor.py
BIN=./daxpy_mt

all: daxpy_mt

daxpy_mt: daxpy_mt.c
	@gcc -O2 -pthread $< -o $@

run:
	@./run_all.sh

parse:
	@python3 parse_stats.py

plot:
	@python3 plot_results.py
