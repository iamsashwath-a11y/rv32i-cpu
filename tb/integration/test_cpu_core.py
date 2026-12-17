import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_preloaded_program(dut):
    dut.clk.value = 0
    dut.reset.value = 1

    # One reset edge, then allow the program and the branch/jump bubbles to run.
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(5, unit="ns")
    dut.clk.value = 0
    dut.reset.value = 0

    for _ in range(45):
        dut.clk.value = 1
        await Timer(5, unit="ns")
        dut.clk.value = 0
        await Timer(5, unit="ns")

    regfile = dut.u_regfile.regfile
    expected_registers = {
        1: 5,
        2: 10,
        3: 15,
        4: 10,
        5: 15,
        7: 42,
        8: 77,
        9: 0x30,  # jal return address is the jal instruction's PC + 4
        11: 66,
        12: 7,
        13: 15,
        14: 22,
        19: 22,
        21: 22,
        22: 3,
        23: 6,
        24: 6,
        25: 9,
    }
    for address, expected in expected_registers.items():
        actual = int(regfile[address].value)
        assert actual == expected, (
            f"x{address}: expected 0x{expected:08x}, got 0x{actual:08x}"
        )

    assert not regfile[6].value.is_resolvable, "taken beq should skip the x6 write"
    assert not regfile[10].value.is_resolvable, "jal should skip the x10 write"
    assert not regfile[20].value.is_resolvable, "taken pipelined branch should skip x20"
    assert int(dut.u_dmem.data_mem[0].value) == 15
    assert int(dut.u_dmem.data_mem[1].value) == 6, "forwarded store payload was incorrect"
