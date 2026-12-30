// Vo boc AXI4-Lite cho bnn_core. Ban do thanh ghi (byte offset):
//   0x00 CTRL    W  bit0 START, bit1 xoa DONE va IRQ
//   0x04 STATUS  R  bit0 BUSY, bit1 DONE (giu den khi xoa hoac START moi)
//   0x08 IMG_LO  RW bit 31:0  cua anh (diem anh 0..31)
//   0x0C IMG_HI  RW bit 63:32 cua anh (diem anh 32..63)
//   0x10 RESULT  R  [3:0] chu so, [24:16] diem lon nhat (co dau)
//   0x14 HIDDEN  R  32 bit lop an (go loi)
//   0x18 CYCLES  R  so chu ky tu START den DONE cua lan chay gan nhat
//   0x1C ID      R  0x424E4E31 ("BNN1")
`timescale 1ns/1ps
module bnn_ip #(
    parameter W1_FILE = "w1.mem",
    parameter TH_FILE = "th.mem",
    parameter W2_FILE = "w2.mem",
    parameter B2_FILE = "b2.mem"
)(
    input  wire        s_axi_aclk,
    input  wire        s_axi_aresetn,
    input  wire [4:0]  s_axi_awaddr,
    input  wire [2:0]  s_axi_awprot,
    input  wire        s_axi_awvalid,
    output wire        s_axi_awready,
    input  wire [31:0] s_axi_wdata,
    input  wire [3:0]  s_axi_wstrb,
    input  wire        s_axi_wvalid,
    output wire        s_axi_wready,
    output wire [1:0]  s_axi_bresp,
    output reg         s_axi_bvalid,
    input  wire        s_axi_bready,
    input  wire [4:0]  s_axi_araddr,
    input  wire [2:0]  s_axi_arprot,
    input  wire        s_axi_arvalid,
    output wire        s_axi_arready,
    output reg  [31:0] s_axi_rdata,
    output wire [1:0]  s_axi_rresp,
    output reg         s_axi_rvalid,
    input  wire        s_axi_rready,
    output wire        irq
);
    wire clk = s_axi_aclk, rst_n = s_axi_aresetn;
    assign s_axi_bresp = 2'b00;
    assign s_axi_rresp = 2'b00;

    // Ghi: nhan dia chi va du lieu trong cung mot chu ky
    wire wr = s_axi_awvalid & s_axi_wvalid & ~s_axi_bvalid;
    assign s_axi_awready = wr;
    assign s_axi_wready  = wr;
    // Doc
    wire rd = s_axi_arvalid & ~s_axi_rvalid;
    assign s_axi_arready = rd;

    reg  [31:0] img_lo, img_hi, cyc, cycles;
    reg         start, done_l;
    wire        busy, done;
    wire [3:0]  digit;
    wire signed [8:0] score;
    wire [31:0] hidden;
    assign irq = done_l;

    integer b;
    wire wr_ctrl = wr && s_axi_awaddr[4:2] == 3'd0 && s_axi_wstrb[0];

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s_axi_bvalid <= 1'b0; img_lo <= 32'd0; img_hi <= 32'd0;
            start <= 1'b0; done_l <= 1'b0; cyc <= 32'd0; cycles <= 32'd0;
        end else begin
            if (wr)                 s_axi_bvalid <= 1'b1;
            else if (s_axi_bready)  s_axi_bvalid <= 1'b0;

            start <= wr_ctrl && s_axi_wdata[0] && !busy && !start;
            for (b = 0; b < 4; b = b + 1) if (wr && s_axi_wstrb[b]) begin
                if (s_axi_awaddr[4:2] == 3'd2) img_lo[8*b +: 8] <= s_axi_wdata[8*b +: 8];
                if (s_axi_awaddr[4:2] == 3'd3) img_hi[8*b +: 8] <= s_axi_wdata[8*b +: 8];
            end

            if (done)                                             done_l <= 1'b1;
            else if (start || (wr_ctrl && s_axi_wdata[1]))        done_l <= 1'b0;

            if (start)     cyc <= 32'd1;
            else if (busy) cyc <= cyc + 32'd1;
            if (done)      cycles <= cyc;
        end
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s_axi_rvalid <= 1'b0; s_axi_rdata <= 32'd0;
        end else if (rd) begin
            s_axi_rvalid <= 1'b1;
            case (s_axi_araddr[4:2])
                3'd1: s_axi_rdata <= {30'd0, done_l, busy | start};
                3'd2: s_axi_rdata <= img_lo;
                3'd3: s_axi_rdata <= img_hi;
                3'd4: s_axi_rdata <= {7'd0, score, 12'd0, digit};
                3'd5: s_axi_rdata <= hidden;
                3'd6: s_axi_rdata <= cycles;
                3'd7: s_axi_rdata <= 32'h424E_4E31;
                default: s_axi_rdata <= 32'd0;
            endcase
        end else if (s_axi_rready) s_axi_rvalid <= 1'b0;
    end

    bnn_core #(.W1_FILE(W1_FILE), .TH_FILE(TH_FILE), .W2_FILE(W2_FILE), .B2_FILE(B2_FILE)) u_core (
        .clk(clk), .rst_n(rst_n), .start(start), .img({img_hi, img_lo}),
        .busy(busy), .done(done), .digit(digit), .score(score), .hidden(hidden));
endmodule
