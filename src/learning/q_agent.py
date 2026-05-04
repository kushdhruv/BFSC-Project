import numpy as np
import random
from collections import defaultdict

class QLearningSelfishMiner:
    """
    Q-Learning agent that discovers optimal selfish mining strategies dynamically.
    Instead of hardcoding SM1, this agent learns through trial and error.
    """
    def __init__(self, alpha: float, gamma_net: float, alpha_lr: float = 0.1, gamma_discount: float = 0.95, epsilon: float = 0.1):
        self.alpha = alpha  # Attacker hashrate
        self.gamma_net = gamma_net # Connectivity
        self.lr = alpha_lr # Learning rate
        self.discount = gamma_discount
        self.epsilon = epsilon
        
        # Q-table: state (la, lh, fork) -> action -> value
        # Actions: 0=Adopt, 1=Wait, 2=Override, 3=Match
        self.q_table = defaultdict(lambda: np.zeros(4))
        
    def get_valid_actions(self, state):
        la, lh, fork = state
        valid = [0, 1] # Adopt and Wait are always valid (Adopt makes sense if lh > 0)
        
        if la > lh:
            valid.append(2) # Override
        if la >= lh and lh > 0 and fork == 0:
            valid.append(3) # Match
            
        return valid

    def choose_action(self, state, explore=True):
        valid_actions = self.get_valid_actions(state)
        
        if explore and random.random() < self.epsilon:
            return random.choice(valid_actions)
            
        q_values = self.q_table[state]
        # Filter to only valid actions
        valid_q = {a: q_values[a] for a in valid_actions}
        # Get action with max Q
        best_action = max(valid_q, key=valid_q.get)
        return best_action
        
    def update_q(self, state, action, reward, next_state):
        valid_next_actions = self.get_valid_actions(next_state)
        next_max = max([self.q_table[next_state][a] for a in valid_next_actions]) if valid_next_actions else 0
        
        current_q = self.q_table[state][action]
        self.q_table[state][action] = current_q + self.lr * (reward + self.discount * next_max - current_q)

def simulate_q_learning(episodes=5000, max_steps=100, alpha=0.35, gamma_net=0.5):
    """
    Simulates the Q-learning agent learning to selfish mine over N episodes.
    """
    agent = QLearningSelfishMiner(alpha, gamma_net, epsilon=0.15)
    
    rewards_history = []
    
    for ep in range(episodes):
        # State: (la, lh, fork_active)
        state = (0, 0, 0)
        total_attacker_reward = 0
        total_honest_reward = 0
        
        for step in range(max_steps):
            action = agent.choose_action(state, explore=True)
            la, lh, fork = state
            
            reward_a = 0
            reward_h = 0
            next_fork = 0
            
            # Execute Action
            if action == 0: # Adopt
                reward_h += lh
                next_la, next_lh = 0, 0
            elif action == 2: # Override
                reward_a += (lh + 1)
                next_la = la - (lh + 1)
                next_lh = 0
            elif action == 3: # Match
                next_fork = 1
                next_la, next_lh = la, lh
            else: # Wait (or during a fork)
                next_la, next_lh = la, lh
                
            # Environment Step (Who finds the next block?)
            if next_fork == 1:
                # In a match race, the network decides
                if random.random() < alpha:
                    # Attacker finds block on top of their matched chain
                    reward_a += next_la + 1
                    next_la, next_lh = 0, 0
                    next_fork = 0
                else:
                    # Honest finds block
                    if random.random() < gamma_net:
                        # Honest mines on attacker's block
                        reward_a += next_la
                        reward_h += 1
                    else:
                        # Honest mines on honest block
                        reward_h += next_lh + 1
                    next_la, next_lh = 0, 0
                    next_fork = 0
            else:
                # Normal mining
                if random.random() < alpha:
                    next_la += 1
                else:
                    next_lh += 1
                    
            next_state = (min(next_la, 10), min(next_lh, 10), next_fork) # Cap state space
            
            # Immediate reward for Q-learning (focus on relative advantage)
            # A simple reward shaping: positive for attacker blocks, negative for honest blocks
            step_reward = reward_a - reward_h 
            
            agent.update_q(state, action, step_reward, next_state)
            
            total_attacker_reward += reward_a
            total_honest_reward += reward_h
            state = next_state
            
        # Calculate relative revenue for the episode
        if total_attacker_reward + total_honest_reward > 0:
            rel_rev = total_attacker_reward / (total_attacker_reward + total_honest_reward)
        else:
            rel_rev = 0
            
        rewards_history.append(rel_rev)
        
        # Decay epsilon
        if ep % 500 == 0:
            agent.epsilon = max(0.01, agent.epsilon * 0.9)
            
    return rewards_history, agent.q_table
