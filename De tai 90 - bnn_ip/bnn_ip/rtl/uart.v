// UART 8N1. DIV = tan so clk / baud (100 MHz / 115200 = 868).
`timescale 1ns/1ps
module uart_rx #(parameter DIV = 868) (
    input  wire clk, input wire rst_n, input wire rx,
    output reg [7:0] data, output reg valid
);
    (* ASYNC_REG = "TRUE" *) reg [2:0] s = 3'b111;
    reg [15:0] cnt; reg [3:0] n; reg run;
    always @(posedge clk) s <= {s[1:0], rx};
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin run <= 1'b0; cnt <= 0; n <= 0; valid <= 1'b0; data <= 0; end
        else begin
            valid <= 1'b0;
            if (!run) begin
                if (!s[2]) begin run <= 1'b1; cnt <= DIV/2 - 1; n <= 0; end
            end else if (cnt != 0) cnt <= cnt - 1'b1;
            else begin
                cnt <= DIV - 1; n <= n + 1'b1;
                if (n == 0) begin if (s[2]) run <= 1'b0; end        // bit start gia
                else if (n <= 8) data <= {s[2], data[7:1]};
                else begin run <= 1'b0; valid <= s[2]; end          // bit stop
            end
        end
endmodule

module uart_tx #(parameter DIV = 868) (
    input  wire clk, input wire rst_n, input wire [7:0] data, input wire send,
    output wire ready, output wire tx
);
    reg [9:0] sh; reg [15:0] cnt; reg [3:0] n;
    assign ready = (n == 0);
    assign tx = sh[0];
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin sh <= 10'h3FF; cnt <= 0; n <= 0; end
        else if (n == 0) begin
            if (send) begin sh <= {1'b1, data, 1'b0}; n <= 4'd10; cnt <= DIV - 1; end
        end else if (cnt != 0) cnt <= cnt - 1'b1;
        else begin sh <= {1'b1, sh[9:1]}; n <= n - 1'b1; cnt <= DIV - 1; end
endmodule
