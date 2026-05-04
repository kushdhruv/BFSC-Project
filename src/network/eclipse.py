"""
Eclipse Attack + Selfish Mining Composition
===========================================

Models the scenario where an attacker eclipses a fraction of the honest network.
Eclipsed miners are fed the attacker's private chain, effectively boosting the
attacker's chain growth rate, although the attacker must share the rewards
with the eclipsed miners.
"""

import networkx as nx
import numpy as np

def generate_eclipse_graph(num_nodes=50, num_attacker=1, num_eclipsed=5, seed=42):
    """
    Generates a visual representation of an Eclipse Attack on a P2P network.
    
    Returns:
        G (networkx.Graph): The network topology.
        pos (dict): Node positions for plotting.
        node_colors (list): Colors for each node based on role.
    """
    G = nx.barabasi_albert_graph(num_nodes, 3, seed=seed)
    
    # Assign roles
    roles = {}
    for i in range(num_nodes):
        if i < num_attacker:
            roles[i] = 'attacker'
        elif i < num_attacker + num_eclipsed:
            roles[i] = 'eclipsed'
        else:
            roles[i] = 'honest'
            
    # In an eclipse attack, we sever all edges between eclipsed and honest nodes.
    # Eclipsed nodes only connect to the attacker nodes.
    edges_to_remove = []
    edges_to_add = []
    
    for u, v in G.edges():
        if (roles[u] == 'eclipsed' and roles[v] == 'honest') or \
           (roles[v] == 'eclipsed' and roles[u] == 'honest'):
            edges_to_remove.append((u, v))
            
    G.remove_edges_from(edges_to_remove)
    
    # Ensure eclipsed nodes are connected to the attacker
    for i in range(num_nodes):
        if roles[i] == 'eclipsed':
            attacker_node = i % num_attacker
            if not G.has_edge(i, attacker_node):
                G.add_edge(i, attacker_node)
                
    pos = nx.spring_layout(G, seed=seed)
    
    color_map = {
        'attacker': '#ff4b4b',  # red
        'eclipsed': '#ffa500',  # orange
        'honest': '#00bfff'     # blue
    }
    
    node_colors = [color_map[roles[i]] for i in range(num_nodes)]
    
    return G, pos, node_colors

def calculate_eclipse_profitability(alpha, alpha_eclipsed, base_revenue_fn):
    """
    Calculates the attacker's revenue under an eclipse attack.
    
    Args:
        alpha (float): Attacker's true hashrate.
        alpha_eclipsed (float): Eclipsed hashrate working on attacker's chain.
        base_revenue_fn (callable): Function taking (effective_alpha) and returning revenue.
                                    This can be an empirical MC runner or a theoretical formula.
                                    
    Returns:
        dict: Results containing effective hashrate and actual revenue.
    """
    if alpha + alpha_eclipsed >= 0.5:
        return {
            'q': alpha + alpha_eclipsed,
            'raw_revenue': 1.0,
            'attacker_revenue': alpha / (alpha + alpha_eclipsed),
            'profitable': (alpha / (alpha + alpha_eclipsed)) > alpha
        }
        
    q = alpha + alpha_eclipsed
    # Evaluate what the private chain's total revenue would be
    raw_revenue = base_revenue_fn(q)
    
    # The attacker only gets a proportional share of the blocks their chain won
    attacker_share = alpha / q
    attacker_revenue = raw_revenue * attacker_share
    
    return {
        'q': q,
        'raw_revenue': raw_revenue,
        'attacker_revenue': attacker_revenue,
        'profitable': attacker_revenue > alpha
    }
