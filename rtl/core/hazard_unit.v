`include "rv32i_pkg.vh"

// Detects an ID-stage source that needs the result of a load currently in EX.
module hazard_unit (
    input  wire [31:0] id_inst,
    input  wire        ex_mem_read,
    input  wire [4:0]  ex_rd,
    output reg         stall
);
    wire [6:0] opcode = id_inst[6:0];
    wire [4:0] id_rs1 = id_inst[19:15];
    wire [4:0] id_rs2 = id_inst[24:20];
    reg uses_rs1;
    reg uses_rs2;

    always @(*) begin
        uses_rs1 = 1'b0;
        uses_rs2 = 1'b0;
        case (opcode)
            `OPC_OP_IMM, `OPC_LOAD: uses_rs1 = 1'b1;
            `OPC_OP, `OPC_STORE, `OPC_BRANCH: begin
                uses_rs1 = 1'b1;
                uses_rs2 = 1'b1;
            end
            default: begin
            end
        endcase

        stall = ex_mem_read && ex_rd != 5'd0 &&
                ((uses_rs1 && id_rs1 == ex_rd) ||
                 (uses_rs2 && id_rs2 == ex_rd));
    end
endmodule
