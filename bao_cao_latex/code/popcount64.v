// Dem so bit 1 cua tu 64 bit, tach 2 nhip:
//   nhip 1: 8 nhom x 8 bit -> 8 so 4 bit (thanh ghi)
//   nhip 2: cay cong 3 tang -> 7 bit     (thanh ghi)
`timescale 1ns/1ps
module popcount64 (
    input  wire        clk,
    input  wire [63:0] d,
    output reg  [6:0]  cnt
);
    reg [31:0] g;                       // 8 nhom, moi nhom 4 bit
    integer i;
    always @(posedge clk)
        for (i = 0; i < 8; i = i + 1)
            g[4*i +: 4] <= (({3'b0,d[8*i  ]} + {3'b0,d[8*i+1]})
                          + ({3'b0,d[8*i+2]} + {3'b0,d[8*i+3]}))
                         + (({3'b0,d[8*i+4]} + {3'b0,d[8*i+5]})
                          + ({3'b0,d[8*i+6]} + {3'b0,d[8*i+7]}));

    wire [4:0] a0 = g[3:0]   + g[7:4];
    wire [4:0] a1 = g[11:8]  + g[15:12];
    wire [4:0] a2 = g[19:16] + g[23:20];
    wire [4:0] a3 = g[27:24] + g[31:28];
    wire [5:0] b0 = a0 + a1;
    wire [5:0] b1 = a2 + a3;
    always @(posedge clk) cnt <= b0 + b1;
endmodule
