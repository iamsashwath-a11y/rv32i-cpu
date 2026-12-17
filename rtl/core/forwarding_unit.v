// Forwards the youngest available result to EX-stage source operands.
module forwarding_unit (
    input  wire [4:0]  ex_rs1,
    input  wire [4:0]  ex_rs2,
    input  wire [31:0] ex_rs1_data,
    input  wire [31:0] ex_rs2_data,
    input  wire [4:0]  mem_rd,
    input  wire        mem_reg_write,
    input  wire        mem_mem_read,
    input  wire        mem_jump,
    input  wire [31:0] mem_alu_result,
    input  wire [31:0] mem_pc_plus4,
    input  wire [4:0]  wb_rd,
    input  wire        wb_reg_write,
    input  wire [31:0] wb_data,
    output reg  [31:0] forwarded_rs1,
    output reg  [31:0] forwarded_rs2
);
    always @(*) begin
        forwarded_rs1 = ex_rs1_data;
        forwarded_rs2 = ex_rs2_data;

        if (mem_reg_write && !mem_mem_read && mem_rd != 5'd0 && mem_rd == ex_rs1)
            forwarded_rs1 = mem_jump ? mem_pc_plus4 : mem_alu_result;
        else if (wb_reg_write && wb_rd != 5'd0 && wb_rd == ex_rs1)
            forwarded_rs1 = wb_data;

        if (mem_reg_write && !mem_mem_read && mem_rd != 5'd0 && mem_rd == ex_rs2)
            forwarded_rs2 = mem_jump ? mem_pc_plus4 : mem_alu_result;
        else if (wb_reg_write && wb_rd != 5'd0 && wb_rd == ex_rs2)
            forwarded_rs2 = wb_data;
    end
endmodule
