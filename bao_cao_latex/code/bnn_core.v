// Loi suy luan BNN 64-32-10. Moi chu ky phat 1 no-ron vao duong ong 4 tang:
//   T0 doc ROM -> T1 XNOR + dem nhom -> T2 cong popcount -> T3 so nguong / argmax
// Hai lop dung chung mot khoi XNOR + popcount 64 bit.
`timescale 1ns/1ps
module bnn_core #(
    parameter W1_FILE = "w1.mem",
    parameter TH_FILE = "th.mem",
    parameter W2_FILE = "w2.mem",
    parameter B2_FILE = "b2.mem"
)(
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,          // xung 1 chu ky, chi nhan khi busy = 0
    input  wire [63:0] img,            // bit i = diem anh thu i da nhi phan hoa
    output reg         busy,
    output reg         done,           // xung 1 chu ky khi co ket qua
    output reg  [3:0]  digit,
    output reg  signed [8:0] score,    // diem lon nhat
    output reg  [31:0] hidden          // vec-to lop an, de quan sat
);
    localparam S_IDLE = 3'd0, S_L1 = 3'd1, S_D1 = 3'd2,
               S_L2   = 3'd3, S_D2 = 3'd4, S_DONE = 3'd5;

    reg [2:0]  state;
    reg [5:0]  idx;                    // chi so no-ron dang phat
    reg [63:0] x;                      // anh da chot

    // ---------------- ROM trong so (32x71 va 10x40) ----------------
    reg [63:0] rom_w1 [0:31];
    reg [6:0]  rom_th [0:31];
    reg [31:0] rom_w2 [0:9];
    reg [7:0]  rom_b2 [0:9];
    initial begin
        $readmemh(W1_FILE, rom_w1);
        $readmemh(TH_FILE, rom_th);
        $readmemh(W2_FILE, rom_w2);
        $readmemh(B2_FILE, rom_b2);
    end

    wire issue1 = (state == S_L1);
    wire issue2 = (state == S_L2);

    // ---------------- T0: doc ROM ----------------
    reg         v0, l0;                // v: hop le, l: 0 = lop an, 1 = lop ra
    reg  [4:0]  i0;
    reg  [63:0] w0;
    reg  [7:0]  c0;                    // nguong hoac do lech
    always @(posedge clk) begin
        l0 <= issue2;
        i0 <= idx[4:0];
        w0 <= issue2 ? {32'd0, rom_w2[idx[3:0]]} : rom_w1[idx[4:0]];
        c0 <= issue2 ? rom_b2[idx[3:0]]          : {1'b0, rom_th[idx[4:0]]};
    end

    // ---------------- T1, T2: XNOR + popcount ----------------
    wire [63:0] opnd  = l0 ? {32'd0, hidden} : x;
    wire [63:0] mask  = l0 ? 64'h0000_0000_FFFF_FFFF : {64{1'b1}};
    wire [63:0] match = ~(opnd ^ w0) & mask;
    wire [6:0]  pc;
    popcount64 u_pop (.clk(clk), .d(match), .cnt(pc));

    reg        v1, v2, l1, l2;
    reg [4:0]  i1, i2;
    reg [7:0]  c1, c2;
    always @(posedge clk) begin
        l1 <= l0; i1 <= i0; c1 <= c0;
        l2 <= l1; i2 <= i1; c2 <= c1;
    end

    // ---------------- T3: nguong (lop an) / argmax (lop ra) ----------------
    wire              act = (pc >= c2[6:0]);
    wire signed [8:0] s   = $signed({2'b00, pc}) + $signed(c2);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            v0 <= 1'b0; v1 <= 1'b0; v2 <= 1'b0;
            hidden <= 32'd0; digit <= 4'd0; score <= 9'sd0;
        end else begin
            v0 <= issue1 | issue2;
            v1 <= v0;
            v2 <= v1;
            if (v2 && !l2) hidden[i2] <= act;
            if (v2 &&  l2 && (i2 == 5'd0 || s > score)) begin
                score <= s;            // bang diem -> giu chi so nho hon, giong np.argmax
                digit <= i2[3:0];
            end
        end
    end

    // ---------------- FSM ----------------
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= S_IDLE; idx <= 6'd0; x <= 64'd0; busy <= 1'b0; done <= 1'b0;
        end else begin
            done <= 1'b0;
            case (state)
                S_IDLE: if (start) begin
                    x <= img; busy <= 1'b1; idx <= 6'd0; state <= S_L1;
                end
                S_L1: if (idx == 6'd31) begin idx <= 6'd0; state <= S_D1; end
                      else idx <= idx + 6'd1;
                S_D1: if (idx == 6'd2)  begin idx <= 6'd0; state <= S_L2; end   // xa duong ong
                      else idx <= idx + 6'd1;
                S_L2: if (idx == 6'd9)  begin idx <= 6'd0; state <= S_D2; end
                      else idx <= idx + 6'd1;
                S_D2: if (idx == 6'd2)  begin idx <= 6'd0; state <= S_DONE; end
                      else idx <= idx + 6'd1;
                S_DONE: begin done <= 1'b1; busy <= 1'b0; state <= S_IDLE; end
                default: state <= S_IDLE;
            endcase
        end
    end
endmodule
