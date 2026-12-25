/* Restructure a circuit in another representation (AIG / XAG / MIG / XMG), or map it with emap.
   All algorithms are mockturtle's (lib/mockturtle, MIT); this file only strings them together.
     restructure <method> <in.aig> <out.aig>
     restructure emap[:relax %] <in.aig> <out.v> <genlib> [arrival times]      (a file with one number per input)
   methods: sop  SOP balancing (AIG)            esop  ESOP balancing (XAG)          xagbal  XOR-aware balancing (XAG)
            xag  graph mapping + algebraic depth rewriting (XAG)     mig  the same with majority gates     xmg  with majority + XOR
   Every method is repeated while the depth of the written AIG goes down (at most 6 rounds). */
#include <fstream>
#include <iostream>
#include <string>
#include <lorina/aiger.hpp>
#include <lorina/genlib.hpp>
#include <mockturtle/algorithms/balancing.hpp>
#include <mockturtle/algorithms/cleanup.hpp>
#include <mockturtle/algorithms/emap.hpp>
#include <mockturtle/algorithms/mapper.hpp>
#include <mockturtle/algorithms/mig_algebraic_rewriting.hpp>
#include <mockturtle/algorithms/node_resynthesis/mig_npn.hpp>
#include <mockturtle/algorithms/node_resynthesis/xag_npn.hpp>
#include <mockturtle/algorithms/node_resynthesis/xmg_npn.hpp>
#include <mockturtle/algorithms/xag_algebraic_rewriting.hpp>
#include <mockturtle/algorithms/xag_balancing.hpp>
#include <mockturtle/algorithms/xmg_algebraic_rewriting.hpp>
#include <mockturtle/io/aiger_reader.hpp>
#include <mockturtle/io/genlib_reader.hpp>
#include <mockturtle/io/write_aiger.hpp>
#include <mockturtle/io/write_verilog.hpp>
#include <mockturtle/networks/aig.hpp>
#include <mockturtle/networks/mig.hpp>
#include <mockturtle/networks/xag.hpp>
#include <mockturtle/networks/xmg.hpp>
#include <mockturtle/utils/tech_library.hpp>
#include <mockturtle/views/depth_view.hpp>
#include <mockturtle/views/fanout_view.hpp>
using namespace mockturtle;

/* copy between representations: majority and XOR are expanded where the target does not have them */
template <class To, class From>
To convert(From const& f) {
  To t;
  node_map<typename To::signal, From> m(f);
  m[f.get_constant(false)] = t.get_constant(false);
  f.foreach_pi([&](auto n) { m[n] = t.create_pi(); });
  topo_view<From>{f}.foreach_gate([&](auto n) {
    std::vector<typename To::signal> x;
    f.foreach_fanin(n, [&](auto s) { x.push_back(f.is_complemented(s) ? t.create_not(m[s]) : m[s]); });
    if constexpr (has_is_xor3_v<From>) if (f.is_xor3(n)) { m[n] = t.create_xor(t.create_xor(x[0], x[1]), x[2]); return; }
    if constexpr (has_is_xor_v<From>) if (f.is_xor(n)) { m[n] = t.create_xor(x[0], x[1]); return; }
    if (x.size() == 3) m[n] = t.create_maj(x[0], x[1], x[2]);
    else m[n] = t.create_and(x[0], x[1]);
  });
  f.foreach_po([&](auto s) { t.create_po(f.is_complemented(s) ? t.create_not(m[s]) : m[s]); });
  return cleanup_dangling(t);
}

template <class Ntk, class Resyn, class Rewrite>
aig_network through(aig_network const& a, Resyn const& resyn, Rewrite const& rewrite) {
  exact_library_params ep;
  exact_library<Ntk> lib(resyn, ep);
  map_params mp;
  mp.skip_delay_round = false;
  Ntk n = convert<Ntk>(a);
  Ntk g = map(n, lib, mp);
  g = cleanup_dangling(g);
  rewrite(g);
  return convert<aig_network>(cleanup_dangling(g));
}

int main(int argc, char** argv) {
  if (argc < 4) { std::cerr << "usage: restructure <method> <in.aig> <out> [genlib]\n"; return 1; }
  std::string const method = argv[1];
  aig_network aig;
  if (lorina::read_aiger(argv[2], aiger_reader(aig)) != lorina::return_code::success) { std::cerr << "cannot read " << argv[2] << "\n"; return 1; }
  if (method.rfind("emap", 0) == 0) {
    std::vector<gate> gates;
    if (argc < 5 || lorina::read_genlib(argv[4], genlib_reader(gates)) != lorina::return_code::success) { std::cerr << "cannot read the genlib\n"; return 1; }
    tech_library_params tps;
    tps.ignore_symmetries = false;
    tech_library<6> lib(gates, tps);
    emap_params ps;
    emap_stats st;
    if (method.size() > 5) ps.relax_required = std::stod(method.substr(5));
    if (argc > 5) { std::ifstream f(argv[5]); double t; while (f >> t) ps.arrival_times.push_back(t); }
    auto const res = emap<6>(aig, lib, ps, &st);
    if (st.mapping_error) { std::cerr << "emap failed\n"; return 1; }
    write_verilog_with_cell(res, argv[3]);
    std::cout << method << " area=" << st.area << " delay=" << st.delay << "\n";
    return 0;
  }
  uint32_t best = depth_view<aig_network>{aig}.depth(), start = best, rounds = 0;
  aig_network cur = aig, out = aig;
  for (; rounds < 6; ++rounds) {
    if (method == "sop") cur = sop_balancing(cur);
    else if (method == "esop") cur = convert<aig_network>(esop_balancing(convert<xag_network>(cur)));
    else if (method == "xagbal") { auto x = convert<xag_network>(cur); xag_balance(x, {.minimize_levels = true, .fast_mode = false}); cur = convert<aig_network>(cleanup_dangling(x)); }
    else if (method == "xag") cur = through<xag_network>(cur, xag_npn_resynthesis<xag_network, xag_network, xag_npn_db_kind::xag_complete>{}, [](auto& g) {
      depth_view<xag_network> d{g}; fanout_view f{d}; xag_algebraic_depth_rewriting_params p; p.strategy = p.aggressive; p.allow_rare_rules = true; xag_algebraic_depth_rewriting(f, p); });
    else if (method == "mig") cur = through<mig_network>(cur, mig_npn_resynthesis{true}, [](auto& g) {
      depth_view<mig_network> d{g}; mig_algebraic_depth_rewriting_params p; p.strategy = p.aggressive; mig_algebraic_depth_rewriting(d, p); });
    else if (method == "xmg") cur = through<xmg_network>(cur, xmg_npn_resynthesis{}, [](auto& g) {
      depth_view<xmg_network> d{g}; xmg_algebraic_depth_rewriting_params p; p.strategy = p.aggressive; xmg_algebraic_depth_rewriting(d, p); });
    else { std::cerr << "unknown method " << method << "\n"; return 1; }
    uint32_t const d = depth_view<aig_network>{cur}.depth();
    if (d >= best) break;
    best = d; out = cur;
  }
  if (rounds == 0) out = cur;   // not shallower, but still a different structure
  write_aiger(out, argv[3]);
  std::cout << method << " depth " << start << " -> " << depth_view<aig_network>{out}.depth() << " nodes " << aig.num_gates() << " -> " << out.num_gates() << " rounds " << rounds << "\n";
}
