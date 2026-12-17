import cocotb
from cocotb.triggers import Timer


FIELDS = {
    "alu_result": ("alu_result", "alu_result", 0x12345678),
    "mem_read_data": ("read_data", "mem_read_data", 0xDEADBEEF),
    "pc_plus4": ("pc_plus4", "pc_plus4", 0x104),
    "rd": ("rd", "rd", 11),
    "reg_write": ("reg_write", "reg_write", 1),
    "mem_read": ("mem_read", "mem_read", 1),
    "jump": ("jump", "jump", 0),
}


async def edge(dut):
    dut.clk.value = 0
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(4, unit="ns")


def check(dut, zero=False):
    for _, (_, output_name, value) in FIELDS.items():
        expected = 0 if zero else value
        assert int(getattr(dut, f"wb_{output_name}").value) == expected


@cocotb.test()
async def test_capture_and_reset_bubble(dut):
    dut.clk.value = 0
    dut.reset.value = 1
    for _, (input_name, _, value) in FIELDS.items():
        getattr(dut, f"mem_{input_name}").value = value
    await edge(dut)
    check(dut, zero=True)

    dut.reset.value = 0
    await edge(dut)
    check(dut)

    dut.mem_alu_result.value = 0
    await Timer(1, unit="ns")
    check(dut)

    dut.reset.value = 1
    await edge(dut)
    check(dut, zero=True)
