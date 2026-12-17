import cocotb
from cocotb.triggers import Timer

OP_IMM = 0b0010011
OP = 0b0110011
STORE = 0b0100011
JAL = 0b1101111


def encode_i(imm, rs1, rd, opcode=OP_IMM):
    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (rd << 7) | opcode


def encode_r(rs2, rs1, rd):
    return (rs2 << 20) | (rs1 << 15) | (rd << 7) | OP


def encode_s(rs2, rs1):
    return (rs2 << 20) | (rs1 << 15) | STORE


@cocotb.test()
async def test_load_use_source_decode(dut):
    dut.ex_mem_read.value = 1
    dut.ex_rd.value = 5

    dut.id_inst.value = encode_r(2, 5, 3)
    await Timer(1, unit="ns")
    assert int(dut.stall.value) == 1, "ALU rs1 dependency should stall"

    dut.id_inst.value = encode_s(5, 1)
    await Timer(1, unit="ns")
    assert int(dut.stall.value) == 1, "store rs2 dependency should stall"

    # The low immediate bits overlap the rs2 field but are not a source.
    dut.id_inst.value = encode_i(5, 1, 4)
    await Timer(1, unit="ns")
    assert int(dut.stall.value) == 0, "immediate bits must not cause a false stall"

    dut.id_inst.value = (4 << 7) | JAL
    await Timer(1, unit="ns")
    assert int(dut.stall.value) == 0, "jal has no register source dependency"

    dut.ex_rd.value = 0
    dut.id_inst.value = encode_r(2, 0, 3)
    await Timer(1, unit="ns")
    assert int(dut.stall.value) == 0, "loads targeting x0 must not stall"
