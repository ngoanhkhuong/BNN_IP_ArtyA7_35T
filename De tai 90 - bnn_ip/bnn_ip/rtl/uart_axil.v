// Cau noi UART -> AXI4-Lite master, de PC doc/ghi thanh ghi cua IP ma khong can vi xu ly.
//   Ghi: 'W' addr d0 d1 d2 d3  -> tra 'K'
//   Doc: 'R' addr              -> tra d0 d1 d2 d3        (byte thap truoc)
// Lenh dang do ma im lang qua 2^TO chu ky thi bi huy, nen mat byte van tu dong bo lai duoc.
`timescale 1ns/1ps
module uart_axil #(parameter DIV = 868, parameter TO = 21) (
    input  wire        clk, input wire rst_n, input wire rx, output wire tx,
    output reg  [4:0]  awaddr, output reg awvalid, input wire awready,
    output reg  [31:0] wdata,  output reg wvalid,  input wire wready,
    input  wire        bvalid, output wire bready,
    output reg  [4:0]  araddr, output reg arvalid, input wire arready,
    input  wire [31:0] rdata,  input wire rvalid,  output wire rready
);
    wire [7:0] rb; wire rv;
    uart_rx #(.DIV(DIV)) u_rx (.clk(clk), .rst_n(rst_n), .rx(rx), .data(rb), .valid(rv));

    // FIFO nhan 64 byte: PC gui lien tuc ca mot anh trong luc mach dang tra loi
    reg [7:0] mem [0:63]; reg [6:0] wp, rp;
    wire empty = (wp == rp);
    wire full  = (wp[6] != rp[6]) && (wp[5:0] == rp[5:0]);
    wire [7:0] fb = mem[rp[5:0]];
    always @(posedge clk) if (rv && !full) mem[wp[5:0]] <= rb;

    localparam IDLE = 3'd0, ADDR = 3'd1, DATA = 3'd2, WR = 3'd3, RD = 3'd4, SEND = 3'd5;
    reg [2:0] st; reg is_wr; reg [1:0] k; reg [2:0] left; reg [31:0] out; reg [TO:0] idle;
    wire take = !empty && (st == IDLE || st == ADDR || st == DATA);
    wire tx_rdy;
    wire tx_go = (st == SEND) && (left != 0) && tx_rdy;
    uart_tx #(.DIV(DIV)) u_tx (.clk(clk), .rst_n(rst_n), .data(out[7:0]), .send(tx_go), .ready(tx_rdy), .tx(tx));
    assign bready = 1'b1;
    assign rready = 1'b1;

    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            wp <= 0; rp <= 0; st <= IDLE; is_wr <= 0; k <= 0; left <= 0; out <= 0; idle <= 0;
            awaddr <= 0; awvalid <= 0; wdata <= 0; wvalid <= 0; araddr <= 0; arvalid <= 0;
        end else begin
            if (rv && !full) wp <= wp + 1'b1;
            if (take)        rp <= rp + 1'b1;
            idle <= (take || !(st == ADDR || st == DATA)) ? 0 : idle + 1'b1;
            case (st)
                IDLE: if (take && (fb == "W" || fb == "R")) begin is_wr <= (fb == "W"); st <= ADDR; end
                ADDR: if (take) begin
                          awaddr <= fb[4:0]; araddr <= fb[4:0]; k <= 0;
                          if (is_wr) st <= DATA; else begin arvalid <= 1'b1; st <= RD; end
                      end else if (idle[TO]) st <= IDLE;
                DATA: if (take) begin
                          wdata <= {fb, wdata[31:8]}; k <= k + 1'b1;
                          if (k == 2'd3) begin awvalid <= 1'b1; wvalid <= 1'b1; st <= WR; end
                      end else if (idle[TO]) st <= IDLE;
                WR: begin
                        if (awready) awvalid <= 1'b0;
                        if (wready)  wvalid  <= 1'b0;
                        if (bvalid) begin out <= "K"; left <= 3'd1; st <= SEND; end
                    end
                RD: begin
                        if (arready) arvalid <= 1'b0;
                        if (rvalid) begin out <= rdata; left <= 3'd4; st <= SEND; end
                    end
                SEND: if (left == 0) st <= IDLE;
                      else if (tx_go) begin out <= {8'd0, out[31:8]}; left <= left - 1'b1; end
                default: st <= IDLE;
            endcase
        end
endmodule
