import cocotb
from cocotb.triggers import Timer


DATA_FIELDS = {
    "pc": 0x100,
    "rs1_data": 0x11223344,
    "rs2_data": 0x55667788,
    "imm": 0xFFFFFFFC,
    "rs1": 3,
    "rs2": 7,
    "rd": 9,
    "alu_op": 5,
    "alu_src_imm": 1,
    "reg_write": 1,
    "mem_read": 1,
    "mem_write": 0,
    "branch": 1,
    "jump": 0,
}


async def rising_edge(dut):
    dut.clk.value = 0
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(4, unit="ns")


def drive_inputs(dut):
    for name, value in DATA_FIELDS.items():
        getattr(dut, f"id_{name}").value = value


def check_outputs(dut, expected):
    for name, value in expected.items():
        actual = int(getattr(dut, f"ex_{name}").value)
        assert actual == value, f"ex_{name}: expected {value:#x}, got {actual:#x}"


@cocotb.test()
async def test_capture_reset_and_flush(dut):
    dut.clk.value = 0
    dut.reset.value = 1
    dut.flush.value = 0
    drive_inputs(dut)
    await rising_edge(dut)
    check_outputs(dut, {name: 0 for name in DATA_FIELDS})

    dut.reset.value = 0
    await rising_edge(dut)
    check_outputs(dut, DATA_FIELDS)

    # The registered values must stay fixed while inputs change between edges.
    for name in DATA_FIELDS:
        getattr(dut, f"id_{name}").value = 0
    await Timer(1, unit="ns")
    check_outputs(dut, DATA_FIELDS)

    dut.flush.value = 1
    await rising_edge(dut)
    check_outputs(dut, {name: 0 for name in DATA_FIELDS})
