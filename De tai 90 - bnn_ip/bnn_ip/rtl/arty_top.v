// Muc dinh cho kit Digilent Arty A7-35T: PC <-USB-UART-> uart_axil <-AXI4-Lite-> bnn_ip.
// LD7..LD4 hien chu so vua doc o dang nhi phan.
`timescale 1ns/1ps
module arty_top #(parameter DIV = 868, parameter TO = 21) (
    input  wire       CLK100MHZ,
    input  wire       ck_rst,          // nut RESET, tich cuc muc thap
    input  wire       uart_txd_in,     // PC -> FPGA
    output wire       uart_rxd_out,    // FPGA -> PC
    output reg  [3:0] led
);
    wire clk = CLK100MHZ;
    (* ASYNC_REG = "TRUE" *) reg [2:0] rs = 3'b000;
    always @(posedge clk or negedge ck_rst)
        if (!ck_rst) rs <= 3'b000; else rs <= {rs[1:0], 1'b1};
    wire rst_n = rs[2];

    wire [4:0] awaddr, araddr; wire [31:0] wdata, rdata;
    wire awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready, irq;
    wire [1:0] bresp, rresp;

    uart_axil #(.DIV(DIV), .TO(TO)) u_br (
        .clk(clk), .rst_n(rst_n), .rx(uart_txd_in), .tx(uart_rxd_out),
        .awaddr(awaddr), .awvalid(awvalid), .awready(awready), .wdata(wdata), .wvalid(wvalid), .wready(wready),
        .bvalid(bvalid), .bready(bready), .araddr(araddr), .arvalid(arvalid), .arready(arready),
        .rdata(rdata), .rvalid(rvalid), .rready(rready));

    bnn_ip u_ip (
        .s_axi_aclk(clk), .s_axi_aresetn(rst_n),
        .s_axi_awaddr(awaddr), .s_axi_awprot(3'd0), .s_axi_awvalid(awvalid), .s_axi_awready(awready),
        .s_axi_wdata(wdata), .s_axi_wstrb(4'hF), .s_axi_wvalid(wvalid), .s_axi_wready(wready),
        .s_axi_bresp(bresp), .s_axi_bvalid(bvalid), .s_axi_bready(bready),
        .s_axi_araddr(araddr), .s_axi_arprot(3'd0), .s_axi_arvalid(arvalid), .s_axi_arready(arready),
        .s_axi_rdata(rdata), .s_axi_rresp(rresp), .s_axi_rvalid(rvalid), .s_axi_rready(rready), .irq(irq));

    always @(posedge clk or negedge rst_n)
        if (!rst_n) led <= 4'd0;
        else if (rvalid && araddr[4:2] == 3'd4) led <= rdata[3:0];   // vua doc RESULT
endmodule
