# RV32I CPU

An incremental Verilog CPU project for learning RTL design and verification.
The long-term goal is a 5-stage RV32I pipeline and Sky130 hardening with
OpenLane. The current core has IF/ID, ID/EX, EX/MEM, and MEM/WB registers, plus
EX forwarding, a load-use stall, and EX-stage branch/jump flushing. It has not
been through full-core synthesis or physical design.

The current core program exercises `addi`, `add`, `sub`, `lw`, `sw`, `beq`, and
`jal`. `lui` is recognized by the decoder, but the core does not yet write its
immediate to the destination register.

## Repository layout

```
rtl/core/     CPU datapath, memories, pipeline registers, and hazard units
tb/unit/      Cocotb tests for individual modules
tb/integration/ Cocotb test for the core's preloaded instruction program
sim/          Cocotb/Icarus and Verilator Makefile
openlane/alu/ ALU flow smoke-test configuration
```

## Status

- [x] ALU, register file, immediate generator, decoder, PC, instruction memory,
      and data memory; individual cocotb tests pass
- [x] IF/ID, ID/EX, EX/MEM, and MEM/WB pipeline registers
- [x] EX/MEM-to-EX and MEM/WB-to-EX forwarding, with youngest-result priority
- [x] One-cycle load-use stall with PC and IF/ID hold and ID/EX bubble insertion
- [x] EX-stage branch/jump redirect flushes younger IF/ID and ID/EX instructions
- [x] Directed integration program checks ALU forwarding, load-use stalls,
      forwarded store data and branch operands, taken/not-taken control flow,
      `jal` return address, loads, and stores
- [x] Seeded Python reference-model comparison across three generated programs
      for the current seven-instruction core subset
- [ ] Add or explicitly exclude `lui` from the supported core instruction set
- [ ] Expand directed tests to cover more instruction combinations and edge cases
- [ ] Run synthesis-clean lint and full-core synthesis
- [ ] Run OpenLane on the full core; DRC/LVS and timing closure remain future work

Verification covers unit tests, a directed integration program, and three
seeded generated programs. The generated programs use only the current core
subset, initialize registers and memory before use, and restrict control
transfers to forward targets so each run terminates. This is useful randomized
checking, not exhaustive testing or full RV32I compliance. `imem.v` uses an
`initial` block and is intended for simulation; memory implementation and
initialization need revision for a synthesizable full-core flow.

## Running tests

Run commands from `sim/`. Clean `sim_build/` between top-level modules.

```sh
make SIM=icarus MODULE=test_if_id_reg TOPLEVEL=if_id_reg \
  VERILOG_SOURCES=../rtl/core/if_id_reg.v

make SIM=icarus MODULE=test_id_ex_reg TOPLEVEL=id_ex_reg \
  VERILOG_SOURCES=../rtl/core/id_ex_reg.v
```

For the core integration test, compile the core and its dependencies:

```sh
make SIM=icarus MODULE=test_cpu_core TOPLEVEL=cpu_core \
  VERILOG_SOURCES="../rtl/core/alu.v ../rtl/core/regfile.v ../rtl/core/imm_gen.v \
../rtl/core/decoder.v ../rtl/core/pc.v ../rtl/core/imem.v ../rtl/core/dmem.v \
../rtl/core/if_id_reg.v ../rtl/core/id_ex_reg.v ../rtl/core/ex_mem_reg.v \
../rtl/core/mem_wb_reg.v ../rtl/core/forwarding_unit.v \
../rtl/core/hazard_unit.v ../rtl/core/cpu_core.v"
```

Use the same RTL source list with `MODULE=test_golden_model` to run the seeded
reference-model comparison.

## RTL conventions

- One clock domain with synchronous reset.
- Combinational blocks assign every output on every path; no inferred latches.
- No multi-driven nets or combinational loops.
- Simulation-only initialization stays out of synthesizable RTL.
