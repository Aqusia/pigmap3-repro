// same function, all six pairs compared at once
module top(input signed [127:0] a, b, c, d, output [127:0] f, output [1:0] g);
  wire ba = b >= a, ca = c >= a, da = d >= a, cb = c >= b, db = d >= b, dc = d >= c;
  wire [3:0] h = {da & db & dc, ca & cb & ~dc, ba & ~cb & ~db, ~ba & ~ca & ~da};
  assign f = {128{h[0]}} & a | {128{h[1]}} & b | {128{h[2]}} & c | {128{h[3]}} & d, g = {h[3] | h[2], h[3] | h[1]};
endmodule
