// Loi suy luan BNN 64-32-10. Moi chu ky phat 1 no-ron vao duong ong 4 tang:
//   T0 doc ROM -> T1 XNOR + dem nhom -> T2 cong popcount -> T3 so nguong / argmax
// Hai lop dung chung mot khoi XNOR + popcount 64 bit.
`timescale 1ns/1ps
module bnn_core (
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
    // ROM image copied from original mem/ files.
    initial begin
        rom_w1[0] = 64'hcbbc8a00230e18b8;
        rom_w1[1] = 64'h3d10707a70797937;
        rom_w1[2] = 64'hba460e01722c7c20;
        rom_w1[3] = 64'hd0899b3fd00101ca;
        rom_w1[4] = 64'h23c381186ff5c70f;
        rom_w1[5] = 64'h1311d89f9c100b05;
        rom_w1[6] = 64'h0e61f1ddfd85c7ef;
        rom_w1[7] = 64'h18a67fdecceee401;
        rom_w1[8] = 64'h8a1a78771f1c98e0;
        rom_w1[9] = 64'h0111e361c7fec031;
        rom_w1[10] = 64'hd38fa515b1f1f74d;
        rom_w1[11] = 64'hd822af8df3f6e70f;
        rom_w1[12] = 64'he7796038103d76d8;
        rom_w1[13] = 64'ha49c1c60e26e361b;
        rom_w1[14] = 64'hefffc1890000cf68;
        rom_w1[15] = 64'h0811bc767e99e7e4;
        rom_w1[16] = 64'hf4461e1dc57f1800;
        rom_w1[17] = 64'hcd9f1e7b2200387d;
        rom_w1[18] = 64'h3a6820181b3c5afc;
        rom_w1[19] = 64'h1e64cf9eb8f07159;
        rom_w1[20] = 64'h5d71f1351d0f8162;
        rom_w1[21] = 64'hbce6a62acf8ecef7;
        rom_w1[22] = 64'h630839466c7f0910;
        rom_w1[23] = 64'h71f8be7ededec0e0;
        rom_w1[24] = 64'h00d171e5c9f9330b;
        rom_w1[25] = 64'h101070e3e2707009;
        rom_w1[26] = 64'h3f7460c39f037f85;
        rom_w1[27] = 64'hbac4e7cfcfc787c1;
        rom_w1[28] = 64'h5d114047c7cfafcf;
        rom_w1[29] = 64'h47ee163c7b717e3b;
        rom_w1[30] = 64'hf37200303cbfce7c;
        rom_w1[31] = 64'h1e66e0460ace67fc;
        rom_th[0] = 7'h22;
        rom_th[1] = 7'h27;
        rom_th[2] = 7'h25;
        rom_th[3] = 7'h1c;
        rom_th[4] = 7'h1e;
        rom_th[5] = 7'h20;
        rom_th[6] = 7'h1d;
        rom_th[7] = 7'h22;
        rom_th[8] = 7'h23;
        rom_th[9] = 7'h1e;
        rom_th[10] = 7'h1c;
        rom_th[11] = 7'h1c;
        rom_th[12] = 7'h24;
        rom_th[13] = 7'h23;
        rom_th[14] = 7'h1f;
        rom_th[15] = 7'h21;
        rom_th[16] = 7'h21;
        rom_th[17] = 7'h24;
        rom_th[18] = 7'h28;
        rom_th[19] = 7'h22;
        rom_th[20] = 7'h1f;
        rom_th[21] = 7'h22;
        rom_th[22] = 7'h21;
        rom_th[23] = 7'h21;
        rom_th[24] = 7'h1d;
        rom_th[25] = 7'h22;
        rom_th[26] = 7'h23;
        rom_th[27] = 7'h1a;
        rom_th[28] = 7'h1f;
        rom_th[29] = 7'h26;
        rom_th[30] = 7'h23;
        rom_th[31] = 7'h24;
        rom_w2[0] = 32'h9f292a85;
        rom_w2[1] = 32'h62ddb107;
        rom_w2[2] = 32'h600b7c15;
        rom_w2[3] = 32'he71c5472;
        rom_w2[4] = 32'h1bd1a3f9;
        rom_w2[5] = 32'hdc349141;
        rom_w2[6] = 32'h88bb41cd;
        rom_w2[7] = 32'h230aac6a;
        rom_w2[8] = 32'he8b99cd0;
        rom_w2[9] = 32'hff543e52;
        rom_b2[0] = 8'hff;
        rom_b2[1] = 8'h01;
        rom_b2[2] = 8'hff;
        rom_b2[3] = 8'h01;
        rom_b2[4] = 8'h00;
        rom_b2[5] = 8'h01;
        rom_b2[6] = 8'hff;
        rom_b2[7] = 8'hff;
        rom_b2[8] = 8'h02;
        rom_b2[9] = 8'h01;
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
