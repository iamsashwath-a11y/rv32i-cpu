import cocotb
from cocotb.triggers import Timer

NOP = 0x00000013


async def rising_edge(dut):
    dut.clk.value = 0
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(4, unit="ns")


@cocotb.test()
async def test_capture_reset_and_flush(dut):
    dut.clk.value = 0
    dut.reset.value = 1
    dut.flush.value = 0
    dut.stall.value = 0
    dut.if_pc.value = 0x100
    dut.if_inst.value = 0x00500093

    await rising_edge(dut)
    assert int(dut.id_pc.value) == 0
    assert int(dut.id_inst.value) == NOP

    dut.reset.value = 0
    await rising_edge(dut)
    assert int(dut.id_pc.value) == 0x100
    assert int(dut.id_inst.value) == 0x00500093

    # Inputs changing between edges must not change the stored outputs.
    dut.if_pc.value = 0x104
    dut.if_inst.value = 0x00A00113
    await Timer(1, unit="ns")
    assert int(dut.id_pc.value) == 0x100
    assert int(dut.id_inst.value) == 0x00500093

    await rising_edge(dut)
    assert int(dut.id_pc.value) == 0x104
    assert int(dut.id_inst.value) == 0x00A00113

    dut.stall.value = 1
    dut.if_pc.value = 0x108
    dut.if_inst.value = 0x00100193
    await rising_edge(dut)
    assert int(dut.id_pc.value) == 0x104
    assert int(dut.id_inst.value) == 0x00A00113

    dut.stall.value = 0
    dut.flush.value = 1
    await rising_edge(dut)
    assert int(dut.id_pc.value) == 0
    assert int(dut.id_inst.value) == NOP

    # Assert reset and flush together; the register must still become a bubble.
    dut.reset.value = 1
    dut.if_pc.value = 0x200
    dut.if_inst.value = 0xFFFFFFFF
    await rising_edge(dut)
    assert int(dut.id_pc.value) == 0
    assert int(dut.id_inst.value) == NOP
