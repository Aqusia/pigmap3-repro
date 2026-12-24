#pragma once

/* MCTS of PigMap3 as written in the paper, Section III-B (the released search is in MCTS.hpp).

   State    partial mapping M_t, D_t = its delay from the incremental delay model (Algorithm 2)
   Action   0..3 = take top supergates from S_d, S_a, S_w, S_t
   Reward   eq. (1)  R = |dD| * sqrt(|dD| / baseline),  dD = D_t - D_{t+1}
   Return   eq. (2)  Q_{t,a} <- (N Q_{t,a} + Return) / (N + 1)
            eq. (3)  Return = value of the child state = k * max_a (Q_{t+1,a} + R_{t+1,a}), k = 0.5
   Select   MapUCT:  argmax_a (Q_{t,a} + R_{t,a}) until a state with an unexplored action

   Result   Definition 2 judges a recipe by QoR(M_R), the delay of the *final* mapped netlist, and
            counts every intermediate state: each evaluated state (M_0 included) is completed with
            the area-oriented mapping, and the recipe with the lowest completed delay wins. The
            reward uses the delay of the incomplete netlist (Algorithm 2), as the paper says.

   Where the paper leaves a choice open (see docs/PIGMAP3_REPAIR.md):
   - eq. (1) prints |dD|; we give the reward the sign of dD, since the text calls it the delay
     *improvement*. Taken literally, a step that makes the circuit slower would be rewarded.
   - baseline = mean of max(0, D_0 - D_i) over the states evaluated so far.
   - unexplored actions are tried in random order, and fully explored subtrees are skipped. */

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>

namespace MCTS {

struct MapUCT_params {
  uint32_t evaluations{100};  // evaluated states (the paper gives no number)
  uint32_t length{10};        // L, longest recipe
  double k{0.5};              // discount factor of eq. (3)
  uint32_t seed{1};
  bool random{false};            // experiment: pick any open action instead of argmax (Q + R)
  bool completed_reward{false};  // experiment: D_t = delay after completing the netlist, not Algorithm 2
};

/* Implement: paper_reset(), paper_commit(action) -> #supergates, paper_evaluate() -> delay D_t,
   paper_complete() -> delay of the netlist completed by area-oriented mapping, paper_done() -> all critical nodes mapped. */
template <typename Implement>
class MapUCT {
  static constexpr int num_actions = 4;
  struct Node {
    double delay{0};
    bool terminal{false};
    bool exhausted{false};
    std::array<int, num_actions> child{-1, -1, -1, -1};
    std::array<double, num_actions> Q{};
    std::array<uint32_t, num_actions> N{};
  };

 public:
  MapUCT(Implement& imple, MapUCT_params const& ps) : imple(imple), ps(ps), rng(ps.seed) {}

  /* Search from M_0 with delay `initial_delay`; returns the best recipe found. */
  std::vector<int> run(double initial_delay) {
    tree.clear();
    tree.push_back(Node{});
    tree[0].delay = initial_delay;
    best_delay = imple.paper_complete();
    std::cout << "EVAL 0 recipe= delay=" << initial_delay << " completed=" << best_delay << "\n";
    if (ps.completed_reward) tree[0].delay = initial_delay = best_delay;
    tree[0].terminal = tree[0].exhausted = imple.paper_done();
    uint32_t evals = 0;
    while (evals < ps.evaluations && !tree[0].exhausted) {
      imple.paper_reset();
      std::vector<std::pair<int, int>> path;  // (state, action)
      int t = 0;
      while (true) {
        int a = unexplored(t);
        bool expand = a >= 0;
        if (!expand) a = select(t);
        imple.paper_commit(a);
        path.emplace_back(t, a);
        if (!expand) {
          t = tree[t].child[a];
          continue;
        }
        Node leaf;
        leaf.delay = imple.paper_evaluate();
        leaf.terminal = leaf.exhausted = imple.paper_done() || path.size() >= ps.length;
        double const completed = imple.paper_complete();
        std::cout << "EVAL " << evals + 1 << " recipe=";
        for (auto const& s : path) std::cout << "dawt"[s.second];
        std::cout << " delay=" << leaf.delay << " completed=" << completed
                  << (imple.paper_done() ? " (all critical nodes mapped)" : "")
                  << "\n";
        if (ps.completed_reward) leaf.delay = completed;
        ++evals;
        gain_sum += std::max(0.0, initial_delay - leaf.delay);
        ++gain_count;
        tree[t].child[a] = static_cast<int>(tree.size());
        tree.push_back(leaf);
        if (completed < best_delay) {
          best_delay = completed;
          best_recipe.clear();
          for (auto const& s : path) best_recipe.push_back(s.second);
        }
        break;
      }
      backpropagate(path);
    }
    return best_recipe;
  }

  double get_best_delay() const { return best_delay; }

 private:
  double reward(int t, int a) const {
    double const base = gain_sum > 0 ? gain_sum / gain_count : tree[0].delay;
    double const d = tree[t].delay - tree[tree[t].child[a]].delay;
    return std::copysign(std::abs(d) * std::sqrt(std::abs(d) / base), d);
  }

  int unexplored(int t) {
    std::vector<int> open;
    for (int a = 0; a < num_actions; ++a)
      if (tree[t].child[a] < 0) open.push_back(a);
    if (open.empty()) return -1;
    return open[std::uniform_int_distribution<size_t>(0, open.size() - 1)(rng)];
  }

  int select(int t) {
    if (ps.random) {
      std::vector<int> open;
      for (int a = 0; a < num_actions; ++a)
        if (!tree[tree[t].child[a]].exhausted) open.push_back(a);
      return open[std::uniform_int_distribution<size_t>(0, open.size() - 1)(rng)];
    }
    int best = -1;
    double best_value = 0;
    for (int a = 0; a < num_actions; ++a) {
      if (tree[tree[t].child[a]].exhausted) continue;
      double const v = tree[t].Q[a] + reward(t, a);
      if (best < 0 || v > best_value) best = a, best_value = v;
    }
    return best;  // >= 0: an exhausted state is never entered
  }

  double value(int t) const {
    double best = 0;
    bool any = false;
    for (int a = 0; a < num_actions; ++a) {
      if (tree[t].child[a] < 0) continue;
      double const v = tree[t].Q[a] + reward(t, a);
      if (!any || v > best) best = v;
      any = true;
    }
    return any ? ps.k * best : 0.0;
  }

  void backpropagate(std::vector<std::pair<int, int>> const& path) {
    for (auto it = path.rbegin(); it != path.rend(); ++it) {
      auto [t, a] = *it;
      Node& n = tree[t];
      double const ret = value(n.child[a]);
      n.Q[a] = (n.N[a] * n.Q[a] + ret) / (n.N[a] + 1);
      n.N[a]++;
      n.exhausted = std::all_of(n.child.begin(), n.child.end(),
                                [&](int c) { return c >= 0 && tree[c].exhausted; });
    }
  }

  Implement& imple;
  MapUCT_params ps;
  std::mt19937 rng;
  std::vector<Node> tree;
  std::vector<int> best_recipe;
  double best_delay{0};
  double gain_sum{0};
  uint32_t gain_count{0};
};

}  // namespace MCTS
