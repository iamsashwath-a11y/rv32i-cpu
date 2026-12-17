import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_priority_and_load_forwarding(dut):
    dut.ex_rs1.value = 5
    dut.ex_rs2.value = 6
    dut.ex_rs1_data.value = 0x10
    dut.ex_rs2_data.value = 0x20
    dut.mem_rd.value = 5
    dut.mem_reg_write.value = 1
    dut.mem_mem_read.value = 0
    dut.mem_jump.value = 0
    dut.mem_alu_result.value = 0x111
    dut.mem_pc_plus4.value = 0x104
    dut.wb_rd.value = 5
    dut.wb_reg_write.value = 1
    dut.wb_data.value = 0x222
    await Timer(1, unit="ns")
    assert int(dut.forwarded_rs1.value) == 0x111, "EX/MEM must win over older MEM/WB"
    assert int(dut.forwarded_rs2.value) == 0x20

    # A load value is not available from EX/MEM; use the WB value instead.
    dut.mem_mem_read.value = 1
    await Timer(1, unit="ns")
    assert int(dut.forwarded_rs1.value) == 0x222

    # jal forwards its PC+4 value from EX/MEM.
    dut.mem_mem_read.value = 0
    dut.mem_jump.value = 1
    dut.mem_pc_plus4.value = 0x888
    await Timer(1, unit="ns")
    assert int(dut.forwarded_rs1.value) == 0x888

    # x0 is immutable and must never be forwarded.
    dut.ex_rs1.value = 0
    dut.mem_rd.value = 0
    dut.mem_pc_plus4.value = 0x999
    await Timer(1, unit="ns")
    assert int(dut.forwarded_rs1.value) == 0x10
