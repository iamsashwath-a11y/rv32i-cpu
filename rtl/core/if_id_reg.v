// IF/ID pipeline register.
// Holds the fetched instruction and its PC for the decode stage.
module if_id_reg (
    input  wire        clk,
    input  wire        reset,
    input  wire        flush,
    input  wire        stall,
    input  wire [31:0] if_pc,
    input  wire [31:0] if_inst,
    output reg  [31:0] id_pc,
    output reg  [31:0] id_inst
);
    // RISC-V NOP: addi x0, x0, 0.
    localparam [31:0] NOP_INST = 32'h0000_0013;

    // Synchronous reset and flush; reset takes priority when both are high.
    always @(posedge clk) begin
        if (reset) begin
            id_pc   <= 32'd0;
            id_inst <= NOP_INST;
        end else if (flush) begin
            id_pc   <= 32'd0;
            id_inst <= NOP_INST;
        end else if (stall) begin
            id_pc   <= id_pc;
            id_inst <= id_inst;
        end else begin
            id_pc   <= if_pc;
            id_inst <= if_inst;
        end
    end
endmodule
