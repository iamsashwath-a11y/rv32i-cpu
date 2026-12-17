`include "rv32i_pkg.vh"

module cpu_core (
    input wire clk,
    input wire reset
);
    // IF
    wire [31:0] pc_out;
    wire [31:0] pc_next;
    wire [31:0] if_inst;
    wire [31:0] pc_plus4 = pc_out + 32'd4;

    // ID
    wire [31:0] id_pc;
    wire [31:0] id_inst;
    wire [3:0]  id_alu_op;
    wire [2:0]  id_imm_type;
    wire        id_reg_write;
    wire        id_mem_read;
    wire        id_mem_write;
    wire        id_branch;
    wire        id_jump;
    wire        id_alu_src_imm;
    wire [4:0]  id_rs1;
    wire [4:0]  id_rs2;
    wire [4:0]  id_rd;
    wire [31:0] id_rs1_data;
    wire [31:0] id_rs2_data;
    wire [31:0] id_imm;

    // EX
    wire [31:0] ex_pc;
    wire [31:0] ex_rs1_data;
    wire [31:0] ex_rs2_data;
    wire [31:0] ex_imm;
    wire [4:0]  ex_rs1;
    wire [4:0]  ex_rs2;
    wire [4:0]  ex_rd;
    wire [3:0]  ex_alu_op;
    wire        ex_alu_src_imm;
    wire        ex_reg_write;
    wire        ex_mem_read;
    wire        ex_mem_write;
    wire        ex_branch;
    wire        ex_jump;
    wire [31:0] forwarded_rs1;
    wire [31:0] forwarded_rs2;
    wire [31:0] ex_alu_b_input;
    wire [31:0] ex_alu_result;
    wire        ex_alu_zero;
    wire [31:0] ex_pc_plus4 = ex_pc + 32'd4;
    wire [31:0] ex_branch_target = ex_pc + ex_imm;

    // MEM
    wire [31:0] mem_alu_result;
    wire [31:0] mem_rs2_data;
    wire [31:0] mem_pc_plus4;
    wire [4:0]  mem_rd;
    wire        mem_reg_write;
    wire        mem_mem_read;
    wire        mem_mem_write;
    wire        mem_jump;
    wire [31:0] mem_read_data;

    // WB
    wire [31:0] wb_alu_result;
    wire [31:0] wb_mem_read_data;
    wire [31:0] wb_pc_plus4;
    wire [4:0]  wb_rd;
    wire        wb_reg_write;
    wire        wb_mem_read;
    wire        wb_jump;
    wire [31:0] writeback_data;

    wire load_use_stall;
    wire branch_taken = ex_branch & ex_alu_zero;
    wire take_jump = branch_taken | ex_jump;

    assign pc_next = take_jump ? ex_branch_target : pc_plus4;
    assign writeback_data = wb_jump ? wb_pc_plus4 :
                            (wb_mem_read ? wb_mem_read_data : wb_alu_result);
    assign ex_alu_b_input = ex_alu_src_imm ? ex_imm : forwarded_rs2;

    pc u_pc (
        .clk(clk),
        .reset(reset),
        .enable(take_jump | ~load_use_stall),
        .pc_next(pc_next),
        .pc_out(pc_out)
    );

    imem u_imem (
        .pc(pc_out),
        .instruction(if_inst)
    );

    if_id_reg u_if_id_reg (
        .clk(clk),
        .reset(reset),
        .flush(take_jump),
        .stall(load_use_stall),
        .if_pc(pc_out),
        .if_inst(if_inst),
        .id_pc(id_pc),
        .id_inst(id_inst)
    );

    decoder u_decoder (
        .inst(id_inst),
        .alu_op(id_alu_op),
        .imm_type(id_imm_type),
        .reg_write(id_reg_write),
        .mem_read(id_mem_read),
        .mem_write(id_mem_write),
        .branch(id_branch),
        .jump(id_jump),
        .alu_src_imm(id_alu_src_imm),
        .rs1(id_rs1),
        .rs2(id_rs2),
        .rd(id_rd)
    );

    imm_gen u_imm_gen (
        .inst(id_inst),
        .imm_type(id_imm_type),
        .imm_out(id_imm)
    );

    regfile u_regfile (
        .clk(clk),
        .we(wb_reg_write),
        .rs1_addr(id_rs1),
        .rs2_addr(id_rs2),
        .rd_addr(wb_rd),
        .rd_data(writeback_data),
        .rs1_data(id_rs1_data),
        .rs2_data(id_rs2_data)
    );

    hazard_unit u_hazard_unit (
        .id_inst(id_inst),
        .ex_mem_read(ex_mem_read),
        .ex_rd(ex_rd),
        .stall(load_use_stall)
    );

    id_ex_reg u_id_ex_reg (
        .clk(clk),
        .reset(reset),
        .flush(take_jump | load_use_stall),
        .id_pc(id_pc),
        .id_rs1_data(id_rs1_data),
        .id_rs2_data(id_rs2_data),
        .id_imm(id_imm),
        .id_rs1(id_rs1),
        .id_rs2(id_rs2),
        .id_rd(id_rd),
        .id_alu_op(id_alu_op),
        .id_alu_src_imm(id_alu_src_imm),
        .id_reg_write(id_reg_write),
        .id_mem_read(id_mem_read),
        .id_mem_write(id_mem_write),
        .id_branch(id_branch),
        .id_jump(id_jump),
        .ex_pc(ex_pc),
        .ex_rs1_data(ex_rs1_data),
        .ex_rs2_data(ex_rs2_data),
        .ex_imm(ex_imm),
        .ex_rs1(ex_rs1),
        .ex_rs2(ex_rs2),
        .ex_rd(ex_rd),
        .ex_alu_op(ex_alu_op),
        .ex_alu_src_imm(ex_alu_src_imm),
        .ex_reg_write(ex_reg_write),
        .ex_mem_read(ex_mem_read),
        .ex_mem_write(ex_mem_write),
        .ex_branch(ex_branch),
        .ex_jump(ex_jump)
    );

    forwarding_unit u_forwarding_unit (
        .ex_rs1(ex_rs1),
        .ex_rs2(ex_rs2),
        .ex_rs1_data(ex_rs1_data),
        .ex_rs2_data(ex_rs2_data),
        .mem_rd(mem_rd),
        .mem_reg_write(mem_reg_write),
        .mem_mem_read(mem_mem_read),
        .mem_jump(mem_jump),
        .mem_alu_result(mem_alu_result),
        .mem_pc_plus4(mem_pc_plus4),
        .wb_rd(wb_rd),
        .wb_reg_write(wb_reg_write),
        .wb_data(writeback_data),
        .forwarded_rs1(forwarded_rs1),
        .forwarded_rs2(forwarded_rs2)
    );

    alu u_alu (
        .a(forwarded_rs1),
        .b(ex_alu_b_input),
        .alu_op(ex_alu_op),
        .result(ex_alu_result),
        .zero(ex_alu_zero)
    );

    ex_mem_reg u_ex_mem_reg (
        .clk(clk),
        .reset(reset),
        .ex_alu_result(ex_alu_result),
        .ex_rs2_data(forwarded_rs2),
        .ex_pc_plus4(ex_pc_plus4),
        .ex_rd(ex_rd),
        .ex_reg_write(ex_reg_write),
        .ex_mem_read(ex_mem_read),
        .ex_mem_write(ex_mem_write),
        .ex_jump(ex_jump),
        .mem_alu_result(mem_alu_result),
        .mem_rs2_data(mem_rs2_data),
        .mem_pc_plus4(mem_pc_plus4),
        .mem_rd(mem_rd),
        .mem_reg_write(mem_reg_write),
        .mem_mem_read(mem_mem_read),
        .mem_mem_write(mem_mem_write),
        .mem_jump(mem_jump)
    );

    dmem u_dmem (
        .clk(clk),
        .addr(mem_alu_result),
        .write_data(mem_rs2_data),
        .mem_read(mem_mem_read),
        .mem_write(mem_mem_write),
        .read_data(mem_read_data)
    );

    mem_wb_reg u_mem_wb_reg (
        .clk(clk),
        .reset(reset),
        .mem_alu_result(mem_alu_result),
        .mem_read_data(mem_read_data),
        .mem_pc_plus4(mem_pc_plus4),
        .mem_rd(mem_rd),
        .mem_reg_write(mem_reg_write),
        .mem_mem_read(mem_mem_read),
        .mem_jump(mem_jump),
        .wb_alu_result(wb_alu_result),
        .wb_mem_read_data(wb_mem_read_data),
        .wb_pc_plus4(wb_pc_plus4),
        .wb_rd(wb_rd),
        .wb_reg_write(wb_reg_write),
        .wb_mem_read(wb_mem_read),
        .wb_jump(wb_jump)
    );
endmodule
