#pragma once

#include <cstdint>
#include <limits>
#include <iostream>
#include <unordered_map>
#include <assert.h>
#include <vector>
#include <random>
#include <cmath>
#include <climits>
#include <cstdlib>
#include <string>

namespace MCTS{

/* ---- experiment switches (released flow only) ----
   PIGMAP_MODE   : mcts (default) | random | fixed
   PIGMAP_ACTION : action used by mode=fixed (0=delay,1=area,2=maxwire,3=totalwire)
   PIGMAP_REWARD : orig (default, released behaviour) | fixed (baseline set, signed double R)
   PIGMAP_ITERS  : number of MCTS iterations (rounds), default 10
   PIGMAP_PUCT   : exploration constant, default 50
   PIGMAP_SEED   : RNG seed for the prior noise / random mode, default 1
   With PIGMAP_REWARD=orig the int conversion of the reward is emulated the
   way x86 does it (any NaN/inf/out-of-range value becomes INT_MIN), since the
   released code divides by a baseline that is never set. */
struct ExpCfg
{
  std::string mode {"mcts"};
  int fixed_action {0};
  bool fix_reward {false};
  int iters {-1};
  double puct {-1};
  unsigned seed {1};
};

inline ExpCfg read_exp_cfg()
{
  ExpCfg c;
  if (auto v = std::getenv("PIGMAP_MODE")) c.mode = v;
  if (auto v = std::getenv("PIGMAP_ACTION")) c.fixed_action = std::atoi(v);
  if (auto v = std::getenv("PIGMAP_REWARD")) c.fix_reward = std::string(v) == "fixed";
  if (auto v = std::getenv("PIGMAP_ITERS")) c.iters = std::atoi(v);
  if (auto v = std::getenv("PIGMAP_PUCT")) c.puct = std::atof(v);
  if (auto v = std::getenv("PIGMAP_SEED")) c.seed = (unsigned)std::strtoul(v, nullptr, 10);
  return c;
}

inline double x86_int_cast(double x)
{
  if (!std::isfinite(x) || x >= 2147483648.0 || x < -2147483648.0) return (double)INT_MIN;
  return (double)(int)x;
}

class SimpleAction
{
public:
  static const size_t action_size { 3 };
  enum Action{
    delta_delay,
    delta_area,
    delta_wirelength
  };
  Action get_action(int const& choice)
  {
    if (choice < 0 || choice >= action_size) 
    {
      std::cerr << "Exceeded action amount boundary\n";
      throw std::out_of_range("Invalid action choice");
    }
    switch (choice)
    {
    case 0:
      return Action::delta_delay;
    case 1:
      return Action::delta_area;    
    case 2:
      return Action::delta_wirelength;
    default:{
      std::cerr<<"axceed action amount boundry\n";
      exit(0);
    } 
    }
  }
};

struct State
{
  // long term effect
  double Q {0};
  // exploration set to encourage exploration
  double P {1};
  // reward (released code: int; kept as double here, the int cast is emulated in orig mode)
  double R {0};
  // blocked if the node is being visited in parallel
  int B {0};
  // reward obtained from the implement
  double reward{0};
  // blocked child
  int blocked_child {0};
  // if the node is visited, it's 1, vice versus
  int visited {0};
  // if the node is the root node
  bool is_root {false};
  // if search should be terminated
  bool terminal_flag {false};

  // position of the state
  std::vector<State> children;
  // father node
  State* father { nullptr };
  // index of the node in state network
  std::string position = "R";

  bool terminal()
  {
    return terminal_flag;
  }
};

struct MCTS_params
{
  uint32_t search_iteration { 10 };
  uint32_t level_search { 15 };
  uint32_t sequence_length { 10 };
  uint32_t action_size { 4 };
  double PUCT { 50 };
  double lambda { 0.4 };
};

/*  The input implement should has following funtion:
      reward = take_action(int action) --> with given action, take action and return a reward
      terminal() --> if the agent should be terminated 
    The Position should has following function:
*/
template<typename Implement>
class MCTS_impl
{
  using DictState = std::unordered_map<std::string, State*>;
  using VecSequence = std::vector<char>;
public: 
  explicit MCTS_impl(Implement& MCTS_imple, MCTS_params const& ps): imple(MCTS_imple), param(ps), \
                                                action_size(ps.action_size), search_length_limit(param.sequence_length)
  {
    cfg = read_exp_cfg();
    if (cfg.iters > 0) param.search_iteration = cfg.iters;
    if (cfg.puct >= 0) param.PUCT = cfg.puct;
    rng.seed(cfg.seed);
    std::cout << "EXPCFG mode=" << cfg.mode << " action=" << cfg.fixed_action
              << " reward=" << (cfg.fix_reward ? "fixed" : "orig")
              << " iters=" << param.search_iteration << " puct=" << param.PUCT
              << " seed=" << cfg.seed << "\n";
    initialize_MCTS();
  };

  void run()
  {
    // std::cout<<"run\n";
    State* node_ptr = &root;

    if (cfg.mode == "dp" || cfg.mode == "dp_repair")
    {
      // no search: nothing committed, every node mapped by the mapper's delay DP
      // (dp_repair: followed by the same exact-area pass forward() applies)
      double d = imple.evaluate_initial(cfg.mode == "dp_repair");
      best_seen = d;
      n_evals = 1;
      std::cout << "EVAL it=0 depth=0 action=-1 delay=" << d << " R=0 best_so_far=" << d << "\n";
      std::cout << "BEST delay=" << d << " evals=1\n";
      return;
    }

    for ( uint32_t i = 0; i < param.search_iteration; i++ )
    {
      // std::cout << "Iteration " << i << std::endl;
      root.visited++;
      auto prt = iter(root);

      // std::cout << "Current state: " << imple.get_state() << ", Reward: " << imple.get_reward() << std::endl;
    }
    std::cout << "BEST delay=" << best_reward << " evals=" << n_evals << "\n";
  }

  Implement* get()
  {
    if ( !imple.terminal()) {
      std::cerr<<"implement has not terminated!\n";
    }
    return &imple;
  }
private:
  // Initialize nodes in MCTS
  void initialize_MCTS()
  {
    // std::cout<<"initialize_mcts\n";
    root.is_root = true;
    init_node(root);
    root.visited++;
    auto baseline = imple.initialize();
    root.reward = baseline;
    if (cfg.fix_reward)
    {
      // delay of the starting state (every node on a temporary cell), measured
      // with the same STA as every other state; used as M0's delay and as the
      // normalisation baseline (the released code leaves the member at 0)
      double d0 = imple.evaluate_initial();
      imple.reinit();
      this->baseline = d0;
      root.reward = d0;
      std::cout << "INITIAL delay=" << d0 << "\n";
    }
  }

  // produce a gaussian noise distributed by normal distribution
  // (released code re-seeds from std::random_device on every call; seeded here for repeatability)
  double gaussian_rand(double m = 0.0, double v = 1)
  {
    std::normal_distribution<double> gaussian(m, v);
    return gaussian(rng);
  }

  void init_node(State& node)
  {
    // std::cout<<"action_size : "<<action_size<<"\n";
    for (int i = 0; i < action_size; i++)
    {
      State& child = node.children.emplace_back();
      child.father = &node;
      child.position = node.position + std::to_string(i);
      child.P = param.PUCT * (0.98 * 1/action_size + 0.02 * gaussian_rand(0.0, 1.0));
    }
  }

  double getValue(State const& node)
  {
    return (node.R + node.Q + get_U(node));
  }

  int bestAction(State const& node)
  {
    if (cfg.mode == "random")
    {
      std::uniform_int_distribution<int> pick(0, action_size - 1);
      return pick(rng);
    }
    if (cfg.mode == "fixed") return cfg.fixed_action;

    double best_value = std::numeric_limits<double>::lowest();
    int best_action = -1;
    int crt = -1;
    for (auto& child : node.children)
    {
      crt++;
      double value = getValue(child);

      if ( value > best_value )
      {
        best_value = value;
        best_action = crt;
      }
    }
    return best_action;
  }

  void simulate(State& node)
  { 
    // generate a seed of random integer
    init_node(node);
  }

  State* iter(State& node)
  {
    if (iteration > 0) imple.reinit();
    // std::cout<<"iteration : "<<iteration<<"\n";
    int i = 0;
    State* res = &node;
    State* r = &node;  // released code reads this pointer uninitialised (clang traps on it)
    while (!r->terminal() && i < search_length_limit)
    {
      r = res;
      res = forward(*res, i);
      i++;
      // std::cout<<"search depth is : "<<i<<"\t";
      // if(r->terminal()) std::cout<<"the node is set terminated\n";
    } 

    while (!res->is_root) 
    {
      if (res->father == nullptr)
      {
        std::cerr<<"Father node is nullptr\n";
      }
      res = backpropagate(*res);
    }     

    iteration++;
    
    return res;
  }

  // output final result of the implement
  

  // search forward for aquiring reward
  State* forward(State& node, int depth = 0)
  {
    // std::cout<<"searching position : "<<node.position<<"\n";
    /* the action is an integer */
    int action = bestAction(node);
    if (action < 0)
    {
      std::cerr << "failed to choose an action\n";
      throw std::out_of_range("Not select any choice");
    }
    // std::cout<<"\nThe best action is "<<action<<"\n";

    State& picked_child = node.children[action];
    std::string position = node.position + std::to_string(action);
    // expand a new node if it's unvisited
    if (!picked_child.visited)
    {
      if (state_ntk.find(position) == state_ntk.end())
      {
        init_node(picked_child);
        state_ntk[position] = &picked_child;
      }
      else
      {
        std::cerr << "node at position"<<picked_child.position
              <<" is unvisited but has been in state ntk\n";
        throw std::out_of_range("Invalid action choice");
      }
    }

    /* compute reward */
    double reward = imple.take_action(action, depth);

    imple.record_result(picked_child.position);
    if ( node.children[action].visited ) 
    { 
      // std::cout<<"Visited child's reward = "<<node.children[action].reward<<".\t"
      //   <<"Computed reward = "<<reward<<"\n"; 
      
    }
    else { 
      reward = imple.get_reward();
      double mulReward = imple.get_mulReward();
      if (reward < best_reward) { 
        best_reward = reward;
        imple.record_bestResult();
      }
      if (mulReward < best_mulReward)
      {
        best_mulReward = mulReward;
        imple.record_mulResult();
      }
    }
    // std::cout<<"reward : "<<reward<<"\n";
    picked_child.terminal_flag = imple.terminal();

    /* set explored child with parameters */
    picked_child.reward = reward;
    picked_child.R = cfg.fix_reward ? get_R(picked_child) : x86_int_cast(get_R(picked_child));
    picked_child.visited++;
    ++n_evals;
    if (imple.get_reward() < best_seen) best_seen = imple.get_reward();
    std::cout << "EVAL it=" << iteration << " depth=" << depth << " action=" << action
              << " delay=" << imple.get_reward() << " R=" << picked_child.R
              << " best_so_far=" << best_seen << "\n";

    return &picked_child;
  }

  State* backpropagate(State& node)
  {
    State* father = node.father;
    if ( ((node.Q + node.R) * param.lambda) > father->Q )
    {
      father->Q = (node.Q + node.R) * param.lambda;
      // std::cout<<"updated father "<<father->position<<" to "<<father->Q<<"\n";
    }
    return father;
  }

  #pragma region compute statistic
  double get_R(State const& child)
  {
    double R;
    auto const& father = *(child.father);
    if (father.reward > child.reward)
    {
      R = (sqrt((father.reward - child.reward) / baseline));
    } 
    else{
      R = -1 * (sqrt((child.reward - father.reward) / baseline));
    }
    return R;
  }

  double get_U(State const& child)
  {
    double U;
    auto const& father = *(child.father);
    U = child.P * (sqrt(father.visited / (child.visited + 1)));
    return U;
  }

  #pragma endregion


private:
  Implement& imple;
  MCTS_params param;   // released code keeps a const& to the caller's defaults
  ExpCfg cfg;
  std::mt19937 rng;
  int n_evals {0};
  double best_seen = std::numeric_limits<double>::max();
  DictState state_ntk;
  VecSequence sequence;
  State root;
  
  /*  */
  int iteration {0};
  int action_size;
  int search_length_limit;
  double baseline {0.0};


  /* statistic */
  double best_reward = std::numeric_limits<double>::max();
  double best_mulReward = std::numeric_limits<double>::max();
};
} 