// largest of four signed numbers and its index; on ties the higher index. Two rounds, as one would first write it
module top(input signed [127:0] a, b, c, d, output [127:0] f, output [1:0] g);
  wire s0 = b >= a, s1 = d >= c;
  wire signed [127:0] x = s0 ? b : a, y = s1 ? d : c;
  wire s = y >= x;
  assign f = s ? y : x, g = {s, s ? s1 : s0};
endmodule
