// index of the highest 1, and whether there is one
module top(input [127:0] a, output reg [6:0] f, output g);
  integer i;
  always @* begin f = 0; for (i = 0; i < 128; i = i + 1) if (a[i]) f = i; end
  assign g = |a;
endmodule
