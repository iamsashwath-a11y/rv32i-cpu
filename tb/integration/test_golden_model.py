"""Seeded reference-model checks for the supported pipelined CPU subset."""

import random

import cocotb
from cocotb.triggers import Timer


MASK32 = 0xFFFF_FFFF
OP_IMM = 0b0010011
OP = 0b0110011
LOAD = 0b0000011
STORE = 0b0100011
BRANCH = 0b1100011
JAL = 0b1101111
NOP = 0x00000013
HALT = 0x0000006F  # jal x0, 0; safe pipeline drain marker


def encode_i(imm, rs1, rd, opcode=OP_IMM, funct3=0):
    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode


def encode_r(rs2, rs1, rd, subtract=False):
    funct7 = 0b0100000 if subtract else 0
    return (funct7 << 25) | (rs2 << 20) | (rs1 << 15) | (rd << 7) | OP


def encode_s(imm, rs2, rs1=0):
    imm &= 0xFFF
    return ((imm >> 5) << 25) | (rs2 << 20) | (rs1 << 15) | (0b010 << 12) | ((imm & 0x1F) << 7) | STORE


def encode_b(imm, rs2, rs1):
    imm &= 0x1FFF
    return (
        (((imm >> 12) & 1) << 31)
        | (((imm >> 5) & 0x3F) << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (((imm >> 1) & 0xF) << 8)
        | (((imm >> 11) & 1) << 7)
        | BRANCH
    )


def encode_j(imm, rd):
    imm &= 0x1F_FFFF
    return (
        (((imm >> 20) & 1) << 31)
        | (((imm >> 1) & 0x3FF) << 21)
        | (((imm >> 11) & 1) << 20)
        | (((imm >> 12) & 0xFF) << 12)
        | (rd << 7)
        | JAL
    )


def sign_extend(value, bits):
    sign = 1 << (bits - 1)
    return (value ^ sign) - sign


def decode_i_imm(inst):
    return sign_extend(inst >> 20, 12)


def decode_s_imm(inst):
    value = ((inst >> 25) << 5) | ((inst >> 7) & 0x1F)
    return sign_extend(value, 12)


def decode_b_imm(inst):
    value = (
        (((inst >> 31) & 1) << 12)
        | (((inst >> 7) & 1) << 11)
        | (((inst >> 25) & 0x3F) << 5)
        | (((inst >> 8) & 0xF) << 1)
    )
    return sign_extend(value, 13)


def decode_j_imm(inst):
    value = (
        (((inst >> 31) & 1) << 20)
        | (((inst >> 12) & 0xFF) << 12)
        | (((inst >> 20) & 1) << 11)
        | (((inst >> 21) & 0x3FF) << 1)
    )
    return sign_extend(value, 21)


def make_program(seed, random_ops=32):
    rng = random.Random(seed)
    program = []

    # Initialize every architectural register before the randomized section.
    for rd in range(1, 32):
        program.append(encode_i(rng.randint(-1000, 1000), 0, rd))

    # Initialize the eight legal data-memory words before generating loads.
    for rd in range(1, 9):
        program.append(encode_s((rd - 1) * 4, rd))

    # Deterministic hazard sequence: EX forwarding, load-use stalls, forwarded
    # branch operands, branch flushing, forwarded store data, and jal writeback.
    program.extend(
        [
            encode_i(7, 0, 12),
            encode_i(0, 0, 13, opcode=LOAD, funct3=0b010),
            encode_r(12, 13, 14),
            encode_i(22, 0, 19),
            encode_b(8, 19, 14),
            encode_i(111, 0, 20),  # skipped because x14 == x19
            encode_r(12, 13, 21),
            encode_i(3, 0, 22),
            encode_r(22, 22, 23),
            encode_s(4, 23),
            encode_i(4, 0, 24, opcode=LOAD, funct3=0b010),
            encode_r(22, 24, 25),
            encode_j(8, 26),
            encode_i(123, 0, 27),  # skipped by jal
            encode_r(0, 26, 28),  # consume jal's forwarded return address
        ]
    )

    for _ in range(random_ops):
        kind = rng.choices(
            ["addi", "add", "sub", "lw", "sw", "beq", "jal"],
            weights=[24, 18, 10, 12, 12, 8, 5],
            k=1,
        )[0]
        rd = rng.randint(1, 31)
        rs1 = rng.randint(0, 31)
        rs2 = rng.randint(0, 31)

        if kind == "addi":
            program.append(encode_i(rng.randint(-2048, 2047), rs1, rd))
        elif kind == "add":
            program.append(encode_r(rs2, rs1, rd))
        elif kind == "sub":
            program.append(encode_r(rs2, rs1, rd, subtract=True))
        elif kind == "lw":
            offset = 4 * rng.randrange(8)
            program.append(encode_i(offset, 0, rd, opcode=LOAD, funct3=0b010))
        elif kind == "sw":
            offset = 4 * rng.randrange(8)
            program.append(encode_s(offset, rs2))
        elif kind == "beq":
            program.append(encode_b(8, rs2, rs1))
            # If the branch is not taken this instruction executes; when taken
            # it is the deliberately flushed instruction.
            program.append(encode_i(rng.randint(-100, 100), 0, rd))
        else:  # jal xrd, +8; the following instruction is skipped.
            program.append(encode_j(8, rd))
            program.append(encode_i(rng.randint(-100, 100), 0, rd))

    sentinel_pc = len(program) * 4
    program.append(HALT)
    assert len(program) < 256, "generated program exceeds instruction memory"
    return program, sentinel_pc


def run_reference(program, sentinel_pc):
    regs = [0] * 32
    memory = {}
    pc = 0
    executed = 0

    while pc != sentinel_pc:
        assert 0 <= pc < sentinel_pc, f"reference PC escaped program: {pc:#x}"
        inst = program[pc // 4]
        opcode = inst & 0x7F
        rd = (inst >> 7) & 0x1F
        rs1 = (inst >> 15) & 0x1F
        rs2 = (inst >> 20) & 0x1F
        next_pc = (pc + 4) & MASK32

        if opcode == OP_IMM:
            value = (regs[rs1] + decode_i_imm(inst)) & MASK32
            if rd:
                regs[rd] = value
        elif opcode == OP:
            if (inst >> 12) & 7:
                raise AssertionError(f"unsupported generated OP instruction {inst:#010x}")
            if (inst >> 30) & 1:
                value = regs[rs1] - regs[rs2]
            else:
                value = regs[rs1] + regs[rs2]
            if rd:
                regs[rd] = value & MASK32
        elif opcode == LOAD:
            address = (regs[rs1] + decode_i_imm(inst)) & MASK32
            assert address in memory, f"load from uninitialized model memory {address:#x} at pc={pc:#x}"
            if rd:
                regs[rd] = memory[address]
        elif opcode == STORE:
            address = (regs[rs1] + decode_s_imm(inst)) & MASK32
            assert address % 4 == 0 and 0 <= address < 32
            memory[address] = regs[rs2]
        elif opcode == BRANCH:
            assert ((inst >> 12) & 7) == 0, "generator emits only beq"
            if regs[rs1] == regs[rs2]:
                next_pc = (pc + decode_b_imm(inst)) & MASK32
        elif opcode == JAL:
            if rd:
                regs[rd] = (pc + 4) & MASK32
            next_pc = (pc + decode_j_imm(inst)) & MASK32
        else:
            raise AssertionError(f"unsupported generated opcode {opcode:#x} at pc={pc:#x}")

        regs[0] = 0
        pc = next_pc
        executed += 1
        assert executed <= len(program) * 2, "reference program did not terminate"

    return regs, memory, executed


async def clock_cycle(dut):
    dut.clk.value = 0
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(5, unit="ns")
    dut.clk.value = 0


async def run_seed(dut, seed):
    program, sentinel_pc = make_program(seed)
    expected_regs, expected_mem, executed = run_reference(program, sentinel_pc)

    # The instruction ROM is initialized with a sample program in RTL; replace
    # the used words with this generated program before resetting the core.
    for index, instruction in enumerate(program):
        dut.u_imem.instr_mem[index].value = instruction

    dut.reset.value = 1
    await clock_cycle(dut)
    dut.reset.value = 0

    limit = 2 * len(program) + 20
    for cycle in range(limit):
        fetch_pc = int(dut.u_pc.pc_out.value)
        if fetch_pc == sentinel_pc:
            # Drain the four pipeline boundaries; the sentinel only jumps to
            # itself and writes x0, so extra cycles have no architectural effect.
            for _ in range(6):
                await clock_cycle(dut)
            break
        await clock_cycle(dut)
    else:
        raise AssertionError(
            f"seed {seed}: RTL did not reach sentinel {sentinel_pc:#x} in {limit} cycles"
        )

    regfile = dut.u_regfile.regfile
    for index in range(1, 32):
        actual = int(regfile[index].value)
        expected = expected_regs[index]
        assert actual == expected, (
            f"seed {seed}, executed {executed} instructions: x{index} "
            f"expected {expected:#010x}, got {actual:#010x}"
        )

    for address, expected in expected_mem.items():
        actual = int(dut.u_dmem.data_mem[address // 4].value)
        assert actual == expected, (
            f"seed {seed}, executed {executed} instructions: memory[{address:#x}] "
            f"expected {expected:#010x}, got {actual:#010x}"
        )



@cocotb.test()
async def test_seeded_programs_against_reference_model(dut):
    dut.clk.value = 0
    dut.reset.value = 1
    await Timer(1, unit="ns")

    for seed in (6004, 17, 2026):
        dut._log.info("checking deterministic random program seed %d", seed)
        await run_seed(dut, seed)
