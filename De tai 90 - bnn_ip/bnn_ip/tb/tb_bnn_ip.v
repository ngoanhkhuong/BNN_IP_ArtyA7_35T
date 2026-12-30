// Kiem tra vo boc AXI4-Lite: doc ID, ghi/doc anh, chay 100 anh, START khi dang ban, xoa DONE.
`timescale 1ns/1ps
module tb_bnn_ip;
    localparam N = 100;
    reg clk = 0, rst_n = 0;
    always #5 clk = ~clk;
    reg  [4:0]  awaddr = 0, araddr = 0;
    reg         awvalid = 0, wvalid = 0, arvalid = 0, bready = 1, rready = 1;
    reg  [31:0] wdata = 0;
    reg  [3:0]  wstrb = 4'hF;
    wire        awready, wready, bvalid, arready, rvalid, irq;
    wire [1:0]  bresp, rresp;
    wire [31:0] rdata;

    bnn_ip dut (.s_axi_aclk(clk), .s_axi_aresetn(rst_n),
        .s_axi_awaddr(awaddr), .s_axi_awprot(3'd0), .s_axi_awvalid(awvalid), .s_axi_awready(awready),
        .s_axi_wdata(wdata), .s_axi_wstrb(wstrb), .s_axi_wvalid(wvalid), .s_axi_wready(wready),
        .s_axi_bresp(bresp), .s_axi_bvalid(bvalid), .s_axi_bready(bready),
        .s_axi_araddr(araddr), .s_axi_arprot(3'd0), .s_axi_arvalid(arvalid), .s_axi_arready(arready),
        .s_axi_rdata(rdata), .s_axi_rresp(rresp), .s_axi_rvalid(rvalid), .s_axi_rready(rready), .irq(irq));

    integer err = 0, n, k;
    reg [31:0] r;
    reg [63:0] imgs [0:16611];
    reg [15:0] exps [0:16611];

    task check(input cond, input [8*32-1:0] msg);
        if (!cond) begin err = err + 1; $display("LOI: %0s", msg); end
    endtask
    task axi_wr(input [4:0] a, input [31:0] d, input [3:0] be); begin
        @(negedge clk); awaddr = a; wdata = d; wstrb = be; awvalid = 1; wvalid = 1;
        #1; while (!(awready && wready)) begin @(negedge clk); #1; end
        @(negedge clk); awvalid = 0; wvalid = 0;
        while (!bvalid) @(negedge clk);
        @(negedge clk);
    end endtask
    task axi_rd(input [4:0] a, output [31:0] d); begin
        @(negedge clk); araddr = a; arvalid = 1;
        #1; while (!arready) begin @(negedge clk); #1; end
        @(negedge clk); arvalid = 0;
        while (!rvalid) @(negedge clk);
        d = rdata; @(negedge clk);
    end endtask

    initial begin
        $readmemh("img.mem", imgs);
        $readmemh("exp.mem", exps);
        repeat (4) @(negedge clk); rst_n = 1;
        axi_rd(5'h1C, r); check(r == 32'h424E4E31, "ID");
        axi_wr(5'h08, 32'h11223344, 4'hF); axi_wr(5'h08, 32'hAABBCCDD, 4'b0010);
        axi_rd(5'h08, r); check(r == 32'h1122CC44, "WSTRB");
        for (n = 0; n < N; n = n + 1) begin
            axi_wr(5'h08, imgs[n][31:0], 4'hF);
            axi_wr(5'h0C, imgs[n][63:32], 4'hF);
            axi_wr(5'h00, 32'd1, 4'hF);
            if (n == 0) begin
                axi_rd(5'h04, r); check(r[1:0] == 2'b01, "BUSY=1, DONE=0");
                axi_wr(5'h08, 32'hFFFFFFFF, 4'hF);     // doi anh khi dang chay
                axi_wr(5'h00, 32'd1, 4'hF);            // START khi dang ban: phai bo qua
            end
            r = 0; k = 0;
            while (!r[1] && k < 200) begin axi_rd(5'h04, r); k = k + 1; end
            check(r[1:0] == 2'b10 && irq, "DONE va IRQ");
            axi_rd(5'h10, r);
            check(r[3:0] == exps[n][11:8] && r[24:16] == {exps[n][7], exps[n][7:0]}, "RESULT");
            if (n == 0) begin
                axi_rd(5'h18, r); $display("CYCLES = %0d", r);
                axi_wr(5'h00, 32'd2, 4'hF); axi_rd(5'h04, r);
                check(r[1:0] == 2'b00 && !irq, "Xoa DONE");
            end
        end
        $display("AXI4-Lite: %0d anh, %0d loi", N, err);
        if (err == 0) $display("PASS"); else $display("FAIL");
        $finish;
    end
endmodule
