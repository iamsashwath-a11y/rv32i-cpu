import cocotb
from cocotb.triggers import Timer


FIELDS = {
    "alu_result": 0x12345678,
    "rs2_data": 0xA5A5A5A5,
    "pc_plus4": 0x104,
    "rd": 11,
    "reg_write": 1,
    "mem_read": 1,
    "mem_write": 0,
    "jump": 0,
}


async def edge(dut):
    dut.clk.value = 0
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(4, unit="ns")


def check(dut, values):
    for name, value in values.items():
        assert int(getattr(dut, f"mem_{name}").value) == value


@cocotb.test()
async def test_capture_and_reset_bubble(dut):
    dut.clk.value = 0
    dut.reset.value = 1
    for name, value in FIELDS.items():
        getattr(dut, f"ex_{name}").value = value
    await edge(dut)
    check(dut, {name: 0 for name in FIELDS})

    dut.reset.value = 0
    await edge(dut)
    check(dut, FIELDS)

    dut.ex_alu_result.value = 0
    await Timer(1, unit="ns")
    check(dut, FIELDS)

    dut.reset.value = 1
    await edge(dut)
    check(dut, {name: 0 for name in FIELDS})
