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
module bnn_ip (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 s_axi_aclk CLK", X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_axi_aclk, ASSOCIATED_BUSIF S_AXI, ASSOCIATED_RESET s_axi_aresetn, FREQ_HZ 100000000" *)
    input  wire        s_axi_aclk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 s_axi_aresetn RST", X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_axi_aresetn, POLARITY ACTIVE_LOW" *)
    input  wire        s_axi_aresetn,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI AWADDR", X_INTERFACE_PARAMETER = "XIL_INTERFACENAME S_AXI, PROTOCOL AXI4LITE, DATA_WIDTH 32, ADDR_WIDTH 5" *)
    input  wire [4:0]  s_axi_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI AWPROT" *)
    input  wire [2:0]  s_axi_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI AWVALID" *)
    input  wire        s_axi_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI AWREADY" *)
    output wire        s_axi_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI WDATA" *)
    input  wire [31:0] s_axi_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI WSTRB" *)
    input  wire [3:0]  s_axi_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI WVALID" *)
    input  wire        s_axi_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI WREADY" *)
    output wire        s_axi_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI BRESP" *)
    output wire [1:0]  s_axi_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI BVALID" *)
    output reg         s_axi_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI BREADY" *)
    input  wire        s_axi_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI ARADDR" *)
    input  wire [4:0]  s_axi_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI ARPROT" *)
    input  wire [2:0]  s_axi_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI ARVALID" *)
    input  wire        s_axi_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI ARREADY" *)
    output wire        s_axi_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI RDATA" *)
    output reg  [31:0] s_axi_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI RRESP" *)
    output wire [1:0]  s_axi_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI RVALID" *)
    output reg         s_axi_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S_AXI RREADY" *)
    input  wire        s_axi_rready,
    (* X_INTERFACE_INFO = "xilinx.com:signal:interrupt:1.0 irq INTERRUPT", X_INTERFACE_PARAMETER = "XIL_INTERFACENAME irq, SENSITIVITY LEVEL_HIGH" *)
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

    bnn_core u_core (
        .clk(clk), .rst_n(rst_n), .start(start), .img({img_hi, img_lo}),
        .busy(busy), .done(done), .digit(digit), .score(score), .hidden(hidden));
endmodule
