// MEM/WB pipeline register.
module mem_wb_reg (
    input  wire        clk,
    input  wire        reset,
    input  wire [31:0] mem_alu_result,
    input  wire [31:0] mem_read_data,
    input  wire [31:0] mem_pc_plus4,
    input  wire [4:0]  mem_rd,
    input  wire        mem_reg_write,
    input  wire        mem_mem_read,
    input  wire        mem_jump,
    output reg  [31:0] wb_alu_result,
    output reg  [31:0] wb_mem_read_data,
    output reg  [31:0] wb_pc_plus4,
    output reg  [4:0]  wb_rd,
    output reg         wb_reg_write,
    output reg         wb_mem_read,
    output reg         wb_jump
);
    always @(posedge clk) begin
        if (reset) begin
            wb_alu_result    <= 32'd0;
            wb_mem_read_data <= 32'd0;
            wb_pc_plus4      <= 32'd0;
            wb_rd            <= 5'd0;
            wb_reg_write     <= 1'b0;
            wb_mem_read      <= 1'b0;
            wb_jump           <= 1'b0;
        end else begin
            wb_alu_result    <= mem_alu_result;
            wb_mem_read_data <= mem_read_data;
            wb_pc_plus4      <= mem_pc_plus4;
            wb_rd            <= mem_rd;
            wb_reg_write     <= mem_reg_write;
            wb_mem_read      <= mem_mem_read;
            wb_jump           <= mem_jump;
        end
    end
endmodule
