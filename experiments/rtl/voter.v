// 1 when more than half of the 1001 inputs are 1
module top(input [1000:0] a, output f);
  reg [9:0] n; integer i;
  always @* begin n = 0; for (i = 0; i < 1001; i = i + 1) n = n + a[i]; end
  assign f = n > 500;
endmodule
