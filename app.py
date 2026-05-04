import streamlit as st
import numpy as np
import pandas as pd
import time
import os
import json

# Ensure the working directory is correct so imports work
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.strategies import SM1Strategy, OptimalStrategy, HonestStrategy
from src.core.monte_carlo import MonteCarloEngine
from src.delay.simulator import DelaySimulator
from src.detector.engine import Detector, generate_honest_stream, generate_attack_stream
import matplotlib.pyplot as plt
import networkx as nx
from src.network.eclipse import generate_eclipse_graph, calculate_eclipse_profitability
from src.network.coalition import (
    CoalitionConfig, CoalitionSimulator, detect_collusion,
    selfish_mining_revenue_sm1, profit_threshold, compute_qc,
    coalition_revenue_analytical, shapley_values, find_dstar,
    coalition_revenue_analytical, shapley_values, find_dstar,
    generate_profit_heatmap_data, analyze_optimal_coalition_size
)
from src.network.difficulty import DifficultyConfig, DifficultyExploitSimulator, penalty_difficulty_adjustment
from src.network.pos_validator import PoSConfig, PoSWithholdingSimulator
from src.learning.q_agent import simulate_q_learning

# Page Config
st.set_page_config(
    page_title="Selfish Mining Dashboard",
    page_icon="⛏️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("⛏️ Advanced Selfish Mining Simulator & Detector")
st.markdown("""
Welcome to the research-grade proof of concept. This dashboard allows you to independently verify the underlying mathematics and simulations of the Selfish Mining project.
""")

# Load sweep insights
try:
    with open('data/insights.json', 'r') as f:
        sweep_insights = json.load(f)
except Exception:
    sweep_insights = {}

def render_insights(module_key):
    if module_key in sweep_insights:
        data = sweep_insights[module_key]
        
        st.markdown("---")
        
        # Header with Module Name and Multi-Miner Badge
        header_text = f"🔬 Research Conclusions: {data.get('module_name', 'Mass Sweep Data')}"
        if data.get('is_multi_miner', False):
            header_text += " 👥 *(Multi-Miner Attack)*"
        st.header(header_text)
        
        st.markdown(f"To back our findings, we simulated **{data.get('total_cases', 'thousands of'):,}** network configurations spanning this module's parameter space. Below are the definitive conclusions.")
        
        c1, c2 = st.columns([1, 1.5])
        
        with c1:
            st.subheader("Simulated Parameter Space")
            st.metric("Vulnerable Parameter Space", f"{data.get('vulnerable_space_percent', 0):.1f}%")
            st.caption("Percentage of simulated constraint combinations where the attack yielded a positive return. *Note: This does not mean an attack succeeds this often in reality.*")
            
            if data.get('variables'):
                st.markdown("**Constraint Variables Explored:**")
                for var_name, var_desc in data['variables'].items():
                    st.markdown(f"- **{var_name}:** {var_desc}")
            
            st.markdown("**Core Assumptions:**")
            for assumption in data.get('assumptions', []):
                st.markdown(f"- {assumption}")
                
        with c2:
            st.subheader("Key Findings")
            st.markdown(f"📈 **Best Case Scenario:**\n{data.get('best_case', '')}")
            st.markdown(f"📉 **Worst Case Scenario:**\n{data.get('worst_case', '')}")
            st.info(f"💡 **Optimal Real-World Action:**\n{data.get('optimal_action', '')}")
            
            if data.get('clarification'):
                st.warning(f"**Research Clarification:** {data.get('clarification')}")


tab_theory, tab_baseline, tab_delay, tab_detector, tab_eclipse, tab_coalition, tab_difficulty, tab_pos, tab_optimal_size, tab_learning = st.tabs([
    "📖 Theory & Math", 
    "📊 Module 1: Baseline MDP", 
    "⏱️ Module 2: Delay Impact", 
    "🛡️ Module 3: Detection",
    "🕸️ Module 4: Eclipse",
    "🤝 Module 5: Coalition",
    "⚙️ Module 6: Difficulty",
    "🔷 Module 7: PoS Attack",
    "📈 Module 8: Cartel Scaling",
    "🧠 Module 9: Adaptive Q-Learning"
])

# ==========================================
# TAB: THEORY & MATH
# ==========================================
with tab_theory:
    st.header("Mathematical Foundation")
    st.markdown("The core equations driving all 7 simulation modules are provided below for full transparency and reproducibility.")

    col_t1, col_t2 = st.columns(2)
    with col_t1:
        st.subheader("1. Relative Revenue")
        st.latex(r"R_{pool} = \frac{r_a}{r_a + r_h}")
        st.markdown("$r_a$ = attacker main-chain blocks, $r_h$ = honest blocks.")

        st.subheader("2. Honest Baseline")
        st.latex(r"E[R_{honest}] = \alpha")
        st.markdown("Under honest mining, revenue equals hashrate fraction.")

        st.subheader("3. Delay-Augmented Hashrate")
        st.latex(r"\alpha_{eff} \approx \alpha + f(d_{a,h}, \lambda)")
        st.markdown("Propagation delay causes honest miners to waste work on stale tips.")

        st.subheader("4. Z-Score Detection")
        st.latex(r"Z = \frac{x - \mu_{baseline}}{\sigma_{baseline}}")
        st.markdown("Flags orphan rate deviations from baseline.")

    with col_t2:
        st.subheader("5. SM1 Revenue (Sapirshtein Closed-Form)")
        st.latex(r"\text{REV}_{SM1} = \frac{\alpha(1-\alpha)^2(4\alpha + \gamma(1-2\alpha)) - \alpha^3}{1 - \alpha(1 + (2-\alpha)\alpha)}")
        st.markdown("Exact analytical formula for SM1 strategy revenue (Eyal & Sirer 2014).")

        st.subheader("6. Coordination Bias q꜀")
        st.latex(r"q_c = e^{-(1-\alpha_c) \cdot \frac{\lambda}{3600} \cdot d_{int}}")
        st.markdown("Exponential decay penalty for coalition internal sync delay $d_{int}$.")

        st.subheader("7. Coalition Revenue")
        st.latex(r"\text{REV}_C = \text{REV}_{SM1}(\alpha_c,\, \gamma \cdot q_c) \times q_c")
        st.markdown("Double penalty: reduced γ and coordination overhead.")

        st.subheader("8. Shapley Value")
        st.latex(r"\phi_i = \tfrac{1}{2}\bigl[v(\{P_1,P_2\}) + v(\{P_i\}) - v(\{P_j\})\bigr]")
        st.markdown("Fair revenue distribution for 2-pool coalition.")

    # Interactive Sapirshtein formula verifier
    st.divider()
    st.subheader("📐 Interactive Sapirshtein Formula Calculator")
    tc1, tc2, tc3 = st.columns(3)
    with tc1:
        t_alpha = st.slider("α (hashrate)", 0.05, 0.45, 0.30, 0.01, key="t_alpha")
    with tc2:
        t_gamma = st.slider("γ (connectivity)", 0.0, 1.0, 0.5, 0.05, key="t_gamma")
    with tc3:
        sm1_rev = selfish_mining_revenue_sm1(t_alpha, t_gamma)
        thresh = profit_threshold(t_gamma)
        st.metric("SM1 Revenue", f"{sm1_rev:.4f}")
        st.metric("Profit Threshold α̂", f"{thresh:.4f}")
        if sm1_rev > t_alpha:
            st.success(f"✓ Profitable: {sm1_rev:.4f} > {t_alpha:.2f}")
        else:
            st.warning(f"✗ Not profitable: {sm1_rev:.4f} ≤ {t_alpha:.2f}")


# ==========================================
# TAB: BASELINE MDP
# ==========================================
with tab_baseline:
    st.header("📊 Baseline MDP Verification")
    st.markdown("Compare the **closed-form Sapirshtein SM1 formula** with Monte Carlo simulation results.")

    # Always-visible analytical revenue curves
    st.subheader("Analytical Revenue Curves (Closed-Form)")
    b_gamma_curve = st.select_slider("γ for curve", options=[0.0, 0.25, 0.5, 0.75, 1.0], value=0.0, key="b_gamma_curve")
    fig_rev, ax_rev = plt.subplots(figsize=(10, 4))
    alphas = np.linspace(0.01, 0.49, 100)
    sm1_revs = [selfish_mining_revenue_sm1(a, b_gamma_curve) for a in alphas]
    upper_bound = [a / (1 - a) for a in alphas]
    ax_rev.plot(alphas, sm1_revs, color='#7c3aed', linewidth=2.5, label='SM1 Revenue (closed-form)')
    ax_rev.plot(alphas, alphas, color='#10b981', linewidth=1.5, linestyle='--', label='Honest baseline (y=α)')
    ax_rev.plot(alphas, upper_bound, color='#f59e0b', linewidth=1.5, linestyle=':', label='Upper bound α/(1-α)')
    b_thresh = profit_threshold(b_gamma_curve)
    ax_rev.axvline(x=b_thresh, color='#ef4444', linewidth=1, linestyle='--', alpha=0.7, label=f'Threshold α̂={b_thresh:.3f}')
    ax_rev.set_xlabel('Attacker Hashrate α'); ax_rev.set_ylabel('Revenue')
    ax_rev.set_ylim(0, 0.8); ax_rev.legend(fontsize=8)
    ax_rev.set_title(f'SM1 Revenue vs Hashrate (γ={b_gamma_curve})')
    fig_rev.patch.set_alpha(0.0); ax_rev.patch.set_alpha(0.0)
    ax_rev.tick_params(colors='#94a3b8'); ax_rev.xaxis.label.set_color('#94a3b8'); ax_rev.yaxis.label.set_color('#94a3b8')
    ax_rev.title.set_color('white')
    for spine in ax_rev.spines.values(): spine.set_color('#333')
    ax_rev.legend(facecolor='#1a1a2e', edgecolor='#333', labelcolor='#ccc', fontsize=8)
    st.pyplot(fig_rev)

    st.divider()
    st.subheader("Monte Carlo Simulation")
    col1, col2 = st.columns([1, 2])
    with col1:
        alpha = st.slider("Hashrate Fraction (α)", min_value=0.05, max_value=0.45, value=0.30, step=0.05)
        gamma = st.slider("Connectivity (γ)", min_value=0.0, max_value=1.0, value=0.0, step=0.1)
        episodes = st.number_input("Episodes (Monte Carlo)", min_value=1, max_value=100, value=5)
        blocks = st.number_input("Blocks per Episode", min_value=1000, max_value=100000, value=5000)
        # Show analytical prediction
        analytical_sm1 = selfish_mining_revenue_sm1(alpha, gamma)
        st.metric("Analytical SM1 Prediction", f"{analytical_sm1:.4f}")
        run_baseline_btn = st.button("▶ Run Baseline Simulation", type="primary")

    with col2:
        if run_baseline_btn:
            with st.spinner("Running Monte Carlo simulations..."):
                engine = MonteCarloEngine(alpha=alpha, gamma=gamma, num_episodes=episodes, blocks_per_episode=blocks)
                honest_res = engine.run(HonestStrategy())
                sm1_res = engine.run(SM1Strategy())
                st.success("Simulation Complete!")

                mc1, mc2, mc3 = st.columns(3)
                mc1.metric("Honest Revenue", f"{np.mean(honest_res.revenues):.4f}")
                mc2.metric("SM1 Revenue (MC)", f"{sm1_res.mean_revenue:.4f}")
                mc3.metric("Analytical SM1", f"{analytical_sm1:.4f}")

                st.latex(f"R_{{pool}} = {sm1_res.mean_revenue:.4f} \\pm {sm1_res.ci_upper - sm1_res.mean_revenue:.4f} \\text{{ (95\\% CI)}}")

                if sm1_res.mean_revenue > alpha:
                    st.success(f"**Profitable!** SM1 revenue ({sm1_res.mean_revenue:.4f}) > α ({alpha:.3f}).")
                else:
                    st.warning(f"**Not Profitable.** SM1 revenue ({sm1_res.mean_revenue:.4f}) ≈ α ({alpha:.3f}).")

                df = pd.DataFrame({
                    "Episode": range(1, episodes + 1),
                    "Honest Revenue": honest_res.revenues,
                    "SM1 Revenue": sm1_res.revenues,
                    "Analytical SM1": [analytical_sm1] * episodes
                })
                st.dataframe(df, use_container_width=True)
                
    st.divider()
    render_insights('baseline')

# ==========================================
# TAB: DELAY IMPACT
# ==========================================
with tab_delay:
    st.header("⏱️ Delay Impact Simulator (Novel Contribution)")
    st.markdown("Simulate the network delay $d_{a,h}$ using an event-driven framework.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        d_alpha = st.slider("Hashrate ($\\alpha$)", min_value=0.05, max_value=0.35, value=0.10, step=0.05, key="d_alpha")
        d_delay = st.slider("Network Delay $d_{a,h}$ (seconds)", min_value=0.0, max_value=1.0, value=0.5, step=0.1)
        d_blocks = st.number_input("Simulation Length (Blocks)", min_value=1000, value=10000, step=1000)
        
        run_delay_btn = st.button("▶ Run Delay Simulation", type="primary")
        
    with col2:
        if run_delay_btn:
            with st.spinner(f"Simulating {d_blocks} blocks with {d_delay}s delay..."):
                from src.delay.simulator import DelayConfig
                cfg = DelayConfig(alpha=d_alpha, delay_ah=d_delay, total_blocks=d_blocks, seed=42)
                sim = DelaySimulator(cfg)
                result = sim.run()
                
                st.subheader("Simulation Metrics")
                
                # Math display
                r_a = result.attacker_blocks
                r_h = result.honest_blocks if result.honest_blocks > 0 else 1 # prevent div by zero
                rev = result.attacker_revenue
                
                st.latex(r"R_{pool} = \frac{" + str(r_a) + r"}{" + str(r_a) + " + " + str(r_h) + "} = " + f"{rev:.4f}")
                
                if rev > d_alpha:
                    st.success(f"**Hypothesis H2 Validated!** Revenue ({rev:.4f}) > $\\alpha$ ({d_alpha:.2f}) despite $\\alpha < 0.33$.")
                else:
                    st.info(f"Not profitable. Revenue ({rev:.4f}) <= $\\alpha$ ({d_alpha:.2f}).")
                
                metrics = {
                    'attacker_blocks': result.attacker_blocks,
                    'honest_blocks': result.honest_blocks,
                    'orphaned_honest': result.orphaned_honest,
                    'orphaned_attacker': result.orphaned_attacker,
                    'effective_hashrate': result.effective_hashrate
                }
                st.json(metrics)
                
    st.divider()
    render_insights('delay')

# ==========================================
# TAB: DETECTION ENGINE
# ==========================================
with tab_detector:
    st.header("🛡️ Heuristic Detection Engine")
    st.markdown("Run a simulated block stream (half honest, half attacker) through the dual-signal detector.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        z_thresh = st.number_input("Z-Score Threshold", min_value=1.0, max_value=10.0, value=3.0, step=0.5)
        b_thresh = st.number_input("Burst Threshold", min_value=2, max_value=10, value=3)
        window = st.number_input("Rolling Window Size", min_value=100, max_value=5000, value=1000)
        
        run_detector_btn = st.button("▶ Run Detection", type="primary")
        
    with col2:
        if run_detector_btn:
            with st.spinner("Generating stream and analyzing..."):
                stream, attack_windows = generate_attack_stream(num_blocks=5000, attack_start=2000, attack_end=4000)
                
                detector = Detector(window_size=window, z_threshold=z_thresh, burst_threshold=b_thresh)
                res = detector.analyze_stream(stream)
                
                st.subheader("Detection Results")
                st.latex(f"\\text{{Total Alerts Fired}} = {res.num_alerts}")
                st.latex(f"\\text{{Max Z-Score Observed}} = {res.max_z_score:.2f}")
                
                if res.num_alerts > 0:
                    st.error(f"🚨 Attack Detected! Ground truth attack window: {attack_windows[0]}")
                    
                    # Display the first few alerts mathematically
                    st.markdown("**Alert Log Sample:**")
                    for idx, alert in enumerate(res.alerts[:5]):
                        st.markdown(f"- Block {alert.block_height}: $Z = {alert.z_score:.2f} > {z_thresh}$, Burst = {alert.burst_count}")
                else:
                    st.success("✅ No attacks detected.")

    st.divider()
    render_insights('detector')

# ==========================================
# TAB: ECLIPSE ATTACK
# ==========================================
with tab_eclipse:
    st.header("🕸️ Eclipse Attack + Selfish Mining Composition")
    st.markdown("Visualize the impact of isolating a portion of the honest network (Eclipse Attack) and forcing them to mine on the attacker's private chain.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        e_alpha = st.slider("Attacker Hashrate ($\\alpha$)", min_value=0.05, max_value=0.30, value=0.15, step=0.05)
        e_eclipsed = st.slider("Eclipsed Honest Hashrate ($\\alpha_E$)", min_value=0.0, max_value=0.30, value=0.10, step=0.05)
        
        run_eclipse_btn = st.button("▶ Run Eclipse Simulation", type="primary")
        
        st.markdown("""
        ### Theory
        By eclipsing honest nodes, the attacker effectively adds their hash power to the private chain.
        $q_{effective} = \\alpha + \\alpha_E$
        
        The attacker wins the longest-chain races using $q_{effective}$, but only keeps $\\frac{\\alpha}{q_{effective}}$ of the revenue.
        """)
        
    with col2:
        # Show graph
        st.subheader("Network Topology Visualization")
        fig, ax = plt.subplots(figsize=(8, 4))
        
        # Calculate node counts proportionally (total 50 nodes)
        n_attacker = max(1, int(e_alpha * 50))
        n_eclipsed = int(e_eclipsed * 50)
        
        G, pos, colors = generate_eclipse_graph(num_nodes=50, num_attacker=n_attacker, num_eclipsed=n_eclipsed)
        nx.draw(G, pos, node_color=colors, with_labels=False, node_size=100, ax=ax, edge_color="gray", alpha=0.7)
        
        # Custom legend
        import matplotlib.patches as mpatches
        red_patch = mpatches.Patch(color='#ff4b4b', label='Attacker')
        orange_patch = mpatches.Patch(color='#ffa500', label='Eclipsed (Isolated)')
        blue_patch = mpatches.Patch(color='#00bfff', label='Honest (Public)')
        ax.legend(handles=[red_patch, orange_patch, blue_patch], loc='best')
        
        # Transparent background
        fig.patch.set_alpha(0.0)
        ax.patch.set_alpha(0.0)
        st.pyplot(fig)
        
        if run_eclipse_btn:
            with st.spinner("Running Monte Carlo simulation over eclipsed network..."):
                def base_rev_fn(q):
                    engine = MonteCarloEngine(alpha=q, gamma=0.0, num_episodes=5, blocks_per_episode=5000)
                    return engine.run(SM1Strategy()).mean_revenue
                
                res = calculate_eclipse_profitability(e_alpha, e_eclipsed, base_rev_fn)
                
                st.subheader("Simulation Results")
                st.latex(f"q_{{effective}} = {res['q']:.2f}")
                
                # Analytical verification
                analytical_raw = selfish_mining_revenue_sm1(res['q'], 0.0)
                analytical_attacker = analytical_raw * (e_alpha / res['q'])
                
                c_raw1, c_raw2 = st.columns(2)
                with c_raw1:
                    st.metric("Raw Revenue $R_{raw}$ (MC)", f"{res['raw_revenue']:.4f}")
                    st.metric("Attacker Revenue $R_{attacker}$ (MC)", f"{res['attacker_revenue']:.4f}")
                with c_raw2:
                    st.metric("Expected $R_{raw}$ (Analytical)", f"{analytical_raw:.4f}")
                    st.metric("Expected $R_{attacker}$ (Analytical)", f"{analytical_attacker:.4f}")
                
                if res['profitable']:
                    st.success(f"**Highly Profitable!** By eclipsing just {e_eclipsed*100:.0f}% of the network, an attacker with {e_alpha*100:.0f}% hashrate achieved {res['attacker_revenue']*100:.1f}% revenue.")
                else:
                    st.info(f"Not profitable. Attacker revenue ({res['attacker_revenue']:.4f}) <= $\\alpha$ ({e_alpha:.2f}).")

    st.divider()
    render_insights('eclipse')

# ==========================================
# TAB: COALITION (Enhanced with q꜀, d*, heatmap)
# ==========================================
with tab_coalition:
    st.header("🤝 Multi-Pool Coalition Simulator (MPSMC)")
    st.markdown("Simulate multi-pool selfish mining coalitions with **coordination bias q꜀** and **break-even delay d\\* analysis**.")

    # ── Controls ──
    ctrl1, ctrl2 = st.columns(2)
    with ctrl1:
        st.subheader("Pool Configuration")
        c_pool1 = st.slider("Pool 1 Hashrate (α₁)", 0.05, 0.30, 0.20, 0.01, key="c1")
        c_pool2 = st.slider("Pool 2 Hashrate (α₂)", 0.05, 0.30, 0.15, 0.01, key="c2")
        c_gamma = st.slider("Network Connectivity (γ)", 0.0, 1.0, 0.5, 0.05, key="cg")
    with ctrl2:
        st.subheader("Coordination Parameters")
        c_d_int = st.slider("Internal Sync Delay d_int (seconds)", 0, 600, 30, 5, key="cd")
        c_lambda = st.slider("Block Rate λ (blocks/hour)", 1.0, 12.0, 6.0, 0.5, key="cl")
        alpha_c = c_pool1 + c_pool2

    # Validate
    if alpha_c >= 0.5:
        st.error("Combined hashrate must be < 50%.")
    else:
        # Compute analytics
        qc_val = compute_qc(alpha_c, c_lambda, c_d_int)
        gamma_eff = c_gamma * qc_val
        rev_c = coalition_revenue_analytical(c_pool1, c_pool2, c_gamma, qc_val)
        rev_no_penalty = coalition_revenue_analytical(c_pool1, c_pool2, c_gamma, 1.0)
        dstar = find_dstar(c_pool1, c_pool2, c_gamma, c_lambda)
        thresh = profit_threshold(c_gamma)
        phi1, phi2 = shapley_values(c_pool1, c_pool2, c_gamma, qc_val)

        # ── Live Metrics ──
        st.divider()
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("α_combined", f"{alpha_c:.2f}")
        m2.metric("q꜀", f"{qc_val:.4f}")
        m3.metric("γ_eff", f"{gamma_eff:.4f}")
        m4.metric("REV꜀", f"{rev_c:.4f}", delta=f"{rev_c - alpha_c:+.4f}")
        m5.metric("d* (break-even)", f"{dstar:.0f}s")

        # Status
        if rev_c > alpha_c:
            st.success(f"✅ **Coalition Profitable!** REV꜀={rev_c:.4f} > α꜀={alpha_c:.2f}  |  d*={dstar:.0f}s (current d_int={c_d_int}s < d*)")
        else:
            st.error(f"❌ **Coalition Unprofitable.** REV꜀={rev_c:.4f} ≤ α꜀={alpha_c:.2f}  |  d_int={c_d_int}s exceeds break-even d*={dstar:.0f}s")

        # ── Threshold Reduction Theorem ──
        with st.expander("📐 Threshold Reduction Theorem", expanded=True):
            th1, th2, th3 = st.columns(3)
            solo1 = selfish_mining_revenue_sm1(c_pool1, c_gamma)
            solo2 = selfish_mining_revenue_sm1(c_pool2, c_gamma)
            with th1:
                st.markdown(f"**P₁ solo:** α₁={c_pool1:.2f}")
                if solo1 > c_pool1:
                    st.success(f"REV={solo1:.4f} > α₁ ✓")
                else:
                    st.error(f"REV={solo1:.4f} ≤ α₁ ✗ Sub-threshold")
            with th2:
                st.markdown(f"**P₂ solo:** α₂={c_pool2:.2f}")
                if solo2 > c_pool2:
                    st.success(f"REV={solo2:.4f} > α₂ ✓")
                else:
                    st.error(f"REV={solo2:.4f} ≤ α₂ ✗ Sub-threshold")
            with th3:
                st.markdown(f"**Coalition:** α꜀={alpha_c:.2f}")
                if rev_c > alpha_c:
                    st.success(f"REV={rev_c:.4f} > α꜀ ✓ Profitable!")
                else:
                    st.warning(f"REV={rev_c:.4f} ≤ α꜀ ✗")
            st.caption(f"Profit threshold at γ={c_gamma}: α̂ = {thresh:.4f}")

        # ── Charts Row 1: Revenue curve + Profit Heatmap ──
        ch1, ch2 = st.columns(2)

        with ch1:
            st.subheader("Revenue vs Coalition Hashrate")
            fig1, ax1 = plt.subplots(figsize=(6, 4))
            a_range = np.linspace(0.01, 0.49, 80)
            rev_qc_curve = [selfish_mining_revenue_sm1(a, c_gamma * compute_qc(a, c_lambda, c_d_int)) * compute_qc(a, c_lambda, c_d_int) for a in a_range]
            rev_ideal = [selfish_mining_revenue_sm1(a, c_gamma) for a in a_range]
            ax1.plot(a_range, rev_ideal, color='#f59e0b', linewidth=1.5, linestyle=':', label='REV (q꜀=1, ideal)')
            ax1.plot(a_range, rev_qc_curve, color='#7c3aed', linewidth=2.5, label=f'REV with q꜀ (d={c_d_int}s)')
            ax1.plot(a_range, a_range, color='#10b981', linewidth=1.5, linestyle='--', label='Honest (y=α)')
            ax1.axvline(x=alpha_c, color='#ef4444', linewidth=1, linestyle='--', alpha=0.7)
            ax1.scatter([alpha_c], [rev_c], color='#ef4444', s=80, zorder=5, label=f'Current α꜀={alpha_c:.2f}')
            ax1.set_xlabel('Coalition Hashrate α꜀'); ax1.set_ylabel('Revenue')
            ax1.set_ylim(0, 0.7)
            fig1.patch.set_alpha(0.0); ax1.patch.set_alpha(0.0)
            ax1.tick_params(colors='#94a3b8'); ax1.xaxis.label.set_color('#94a3b8'); ax1.yaxis.label.set_color('#94a3b8')
            for s in ax1.spines.values(): s.set_color('#333')
            ax1.legend(facecolor='#1a1a2e', edgecolor='#333', labelcolor='#ccc', fontsize=7, loc='upper left')
            st.pyplot(fig1)

        with ch2:
            st.subheader("Profit Region Heatmap (α₁ × α₂)")
            hm_data = generate_profit_heatmap_data(c_gamma, c_lambda, c_d_int, step=0.02)
            fig2, ax2 = plt.subplots(figsize=(6, 4))
            if hm_data['profitable']:
                p = list(zip(*hm_data['profitable']))
                ax2.scatter(p[0], p[1], c='#10b981', s=12, alpha=0.7, label='Profitable')
            if hm_data['unprofitable']:
                u = list(zip(*hm_data['unprofitable']))
                ax2.scatter(u[0], u[1], c='#ef4444', s=12, alpha=0.4, label='Unprofitable')
            ax2.scatter([c_pool1], [c_pool2], c='#f59e0b', s=100, marker='*', zorder=5, label='Current config')
            ax2.set_xlabel('Pool 1 Hashrate α₁'); ax2.set_ylabel('Pool 2 Hashrate α₂')
            ax2.set_title(f'Profit Regions (γ={c_gamma}, d_int={c_d_int}s)')
            fig2.patch.set_alpha(0.0); ax2.patch.set_alpha(0.0)
            ax2.tick_params(colors='#94a3b8'); ax2.xaxis.label.set_color('#94a3b8'); ax2.yaxis.label.set_color('#94a3b8')
            ax2.title.set_color('white')
            for s in ax2.spines.values(): s.set_color('#333')
            ax2.legend(facecolor='#1a1a2e', edgecolor='#333', labelcolor='#ccc', fontsize=8)
            st.pyplot(fig2)

        # ── Charts Row 2: q꜀ decay + Break-even analysis ──
        ch3, ch4 = st.columns(2)

        with ch3:
            st.subheader("q꜀ Coordination Decay vs Sync Delay")
            fig3, ax3 = plt.subplots(figsize=(6, 4))
            d_range = np.linspace(0, 600, 200)
            qc_curve = [compute_qc(alpha_c, c_lambda, d) for d in d_range]
            ax3.plot(d_range, qc_curve, color='#06b6d4', linewidth=2.5)
            ax3.axvline(x=dstar, color='#ef4444', linewidth=1.5, linestyle='--', label=f'd*={dstar:.0f}s')
            ax3.axhline(y=qc_val, color='#f59e0b', linewidth=1, linestyle=':', alpha=0.5, label=f'Current q꜀={qc_val:.3f}')
            ax3.scatter([c_d_int], [qc_val], color='#f59e0b', s=80, zorder=5)
            ax3.set_xlabel('Internal Sync Delay d_int (s)'); ax3.set_ylabel('q꜀')
            ax3.set_ylim(0, 1.05)
            ax3.fill_between(d_range, 0, qc_curve, alpha=0.1, color='#06b6d4')
            fig3.patch.set_alpha(0.0); ax3.patch.set_alpha(0.0)
            ax3.tick_params(colors='#94a3b8'); ax3.xaxis.label.set_color('#94a3b8'); ax3.yaxis.label.set_color('#94a3b8')
            for s in ax3.spines.values(): s.set_color('#333')
            ax3.legend(facecolor='#1a1a2e', edgecolor='#333', labelcolor='#ccc', fontsize=8)
            st.pyplot(fig3)

        with ch4:
            st.subheader("Break-Even Analysis (Miner's Dilemma)")
            fig4, ax4 = plt.subplots(figsize=(6, 4))
            d_sweep = np.linspace(0, min(dstar * 2, 600), 100)
            rev_sweep = [coalition_revenue_analytical(c_pool1, c_pool2, c_gamma, compute_qc(alpha_c, c_lambda, d)) for d in d_sweep]
            ax4.plot(d_sweep, rev_sweep, color='#7c3aed', linewidth=2.5, label='REV꜀(d_int)')
            ax4.axhline(y=alpha_c, color='#10b981', linewidth=1.5, linestyle='--', label=f'Honest baseline α꜀={alpha_c:.2f}')
            ax4.axvline(x=dstar, color='#ef4444', linewidth=1.5, linestyle='--', label=f'd*={dstar:.0f}s')
            ax4.fill_between(d_sweep, alpha_c, rev_sweep, where=[r > alpha_c for r in rev_sweep], alpha=0.15, color='#10b981', label='Profit zone')
            ax4.fill_between(d_sweep, alpha_c, rev_sweep, where=[r <= alpha_c for r in rev_sweep], alpha=0.15, color='#ef4444', label='Loss zone')
            ax4.scatter([c_d_int], [rev_c], color='#f59e0b', s=80, zorder=5, label=f'Current d_int={c_d_int}s')
            ax4.set_xlabel('Internal Sync Delay d_int (s)'); ax4.set_ylabel('Revenue')
            fig4.patch.set_alpha(0.0); ax4.patch.set_alpha(0.0)
            ax4.tick_params(colors='#94a3b8'); ax4.xaxis.label.set_color('#94a3b8'); ax4.yaxis.label.set_color('#94a3b8')
            for s in ax4.spines.values(): s.set_color('#333')
            ax4.legend(facecolor='#1a1a2e', edgecolor='#333', labelcolor='#ccc', fontsize=7, loc='upper right')
            st.pyplot(fig4)

        # ── Shapley Values ──
        st.divider()
        sh1, sh2 = st.columns([1, 2])
        with sh1:
            st.subheader("Shapley Value Allocation")
            st.latex(r"\phi_1 = " + f"{phi1:.4f}")
            st.latex(r"\phi_2 = " + f"{phi2:.4f}")
            df_shapley = pd.DataFrame({
                "Pool": ["Pool 1", "Pool 2"],
                "Hashrate (αᵢ)": [c_pool1, c_pool2],
                "Shapley φᵢ": [phi1, phi2],
                "Proportional": [rev_c * c_pool1 / alpha_c, rev_c * c_pool2 / alpha_c],
                "Net Gain": [phi1 - c_pool1, phi2 - c_pool2],
            })
            st.dataframe(df_shapley, use_container_width=True)
        with sh2:
            fig5, ax5 = plt.subplots(figsize=(6, 3))
            x_pos = np.arange(2)
            bars_hash = ax5.bar(x_pos - 0.15, [c_pool1, c_pool2], 0.3, color='#94a3b8', label='Hashrate αᵢ', alpha=0.7)
            bars_shap = ax5.bar(x_pos + 0.15, [phi1, phi2], 0.3, color='#7c3aed', label='Shapley φᵢ')
            ax5.set_xticks(x_pos); ax5.set_xticklabels(['Pool 1', 'Pool 2'])
            ax5.set_ylabel('Value')
            fig5.patch.set_alpha(0.0); ax5.patch.set_alpha(0.0)
            ax5.tick_params(colors='#94a3b8'); ax5.yaxis.label.set_color('#94a3b8')
            for s in ax5.spines.values(): s.set_color('#333')
            ax5.legend(facecolor='#1a1a2e', edgecolor='#333', labelcolor='#ccc', fontsize=8)
            st.pyplot(fig5)

        # ── Monte Carlo Simulation ──
        st.divider()
        st.subheader("Monte Carlo Verification")
        run_coalition_btn = st.button("▶ Run Coalition Simulation", type="primary")
        if run_coalition_btn:
            with st.spinner("Running coalition simulations..."):
                pools = [c_pool1, c_pool2]
                cfg = CoalitionConfig(pool_hashrates=pools, gamma=c_gamma, d_int=c_d_int, lambda_rate_hr=c_lambda, total_blocks=50000, seed=42)
                sim = CoalitionSimulator(cfg)
                res = sim.run()

                r1, r2, r3 = st.columns(3)
                r1.metric("Simulated REV꜀", f"{res.coalition_revenue:.4f}")
                r2.metric("Analytical REV꜀", f"{rev_c:.4f}")
                r3.metric("q꜀ Used", f"{res.qc_used:.4f}")

                df_dist = pd.DataFrame({
                    "Pool": [f"Pool {i+1}" for i in range(len(pools))],
                    "Hashrate (αᵢ)": pools,
                    "Revenue Share": res.per_pool_revenue,
                    "Net Profit": res.per_pool_profit_margin
                })
                st.dataframe(df_dist, use_container_width=True)

    st.divider()
    render_insights('coalition')

# ==========================================
# TAB: DIFFICULTY
# ==========================================
with tab_difficulty:
    st.header("⚙️ Difficulty Adjustment Exploitation")
    st.markdown("Observe how block withholding naturally lowers network difficulty, secretly boosting future attacker profitability.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        diff_alpha = st.slider("Attacker Hashrate ($\\alpha$)", 0.10, 0.45, 0.30, 0.05, key="diff_alpha")
        diff_epochs = st.number_input("Number of Epochs to Simulate", 1, 20, 5)
        diff_beta = st.slider("Defense: Penalty Factor ($\\beta$)", 0.0, 5.0, 0.0, 0.5, help="Set >0 to apply orphan-rate penalty to difficulty adjustments.")
        
        run_diff_btn = st.button("▶ Run Difficulty Simulation", type="primary")
        
    with col2:
        if run_diff_btn:
            with st.spinner("Simulating difficulty epochs..."):
                cfg = DifficultyConfig(alpha=diff_alpha, num_epochs=diff_epochs, seed=42)
                sim = DifficultyExploitSimulator(cfg)
                res = sim.run()
                
                st.subheader("Epoch Tracking")
                
                epoch_data = []
                for ep in res.epochs:
                    epoch_data.append({
                        "Epoch": ep.epoch_number,
                        "Difficulty": ep.difficulty,
                        "Orphaned Blocks": ep.orphaned_blocks,
                        "Attacker Rev": ep.epoch_revenue
                    })
                
                st.dataframe(pd.DataFrame(epoch_data), use_container_width=True)
                
                st.subheader("Exploit Summary")
                
                # Analytical verification
                analytical_base = selfish_mining_revenue_sm1(diff_alpha, 0.0) # Gamma 0 assumption
                
                c_diff1, c_diff2 = st.columns(2)
                with c_diff1:
                    st.latex(f"\\text{{Baseline (Stationary) Revenue}} = {res.baseline_revenue:.4f}")
                    st.latex(f"\\text{{Dynamic Difficulty Revenue}} = {res.total_attacker_revenue:.4f}")
                with c_diff2:
                    st.metric("Expected SM1 (Analytical, γ=0)", f"{analytical_base:.4f}")
                    
                bonus = res.difficulty_exploit_bonus
                if bonus > 0:
                    st.success(f"**Exploit Verified!** Attacker gained a {bonus*100:.2f}% revenue bonus purely due to the difficulty adjustment dropping.")
                else:
                    st.info("No meaningful difficulty exploit observed.")

    st.divider()
    render_insights('difficulty')

# ==========================================
# TAB: POS ATTACK
# ==========================================
with tab_pos:
    st.header("🔷 Proof-of-Stake Validator Withholding (Ethereum LMD-GHOST)")
    st.markdown("Simulate selfish mining adapted to Proof-of-Stake. Attacker withholds attestations to delay honest block weight, potentially causing a reorg.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        pos_stake = st.slider("Attacker Stake Fraction", 0.10, 0.45, 0.30, 0.05)
        pos_delay = st.slider("Attestation Withholding (Slots)", 0, 5, 1, 1)
        pos_boost = st.slider("Proposer Boost", 0.0, 0.5, 0.4, 0.1, help="Ethereum uses ~40% proposer boost weight.")
        
        run_pos_btn = st.button("▶ Run PoS Simulation", type="primary")
        
    with col2:
        if run_pos_btn:
            with st.spinner("Simulating validator attestations and fork choice..."):
                cfg = PoSConfig(stake_fraction=pos_stake, attestation_delay=pos_delay, proposer_boost=pos_boost, seed=42)
                sim = PoSWithholdingSimulator(cfg)
                res = sim.run()
                
                st.subheader("LMD-GHOST Simulation Results")
                
                # Analytical PoW comparison
                analytical_pow = selfish_mining_revenue_sm1(pos_stake, 0.0)
                
                c_pos1, c_pos2 = st.columns(2)
                with c_pos1:
                    st.latex(f"R_{{attacker}} = {res.attacker_revenue:.4f}")
                    st.latex(f"\\text{{Reorg Rate}} = {res.reorg_rate*100:.2f}\\%")
                with c_pos2:
                    st.metric("PoW SM1 Equivalent (Analytical)", f"{analytical_pow:.4f}")
                
                
                if res.attacker_revenue > pos_stake:
                    st.success(f"**PoS Selfish Mining Profitable!** Attacker revenue ({res.attacker_revenue:.4f}) > Stake fraction ({pos_stake:.2f})")
                else:
                    st.info(f"Not profitable. Revenue ({res.attacker_revenue:.4f}) <= Stake ({pos_stake:.2f})")
                    
                st.markdown("### Slot Log (First 10 Slots)")
                slot_data = []
                for slot in res.slot_results[:10]:
                    slot_data.append({
                        "Slot": slot.slot_number,
                        "Proposer": slot.proposer_type,
                        "Attestations": slot.attestations_received,
                        "Reorged": slot.was_reorged
                    })
                st.dataframe(pd.DataFrame(slot_data), use_container_width=True)

    st.divider()
    render_insights('pos')


# ==========================================
# TAB: OPTIMAL COALITION SIZE
# ==========================================
with tab_optimal_size:
    st.header("📈 Module 8: Cartel Scaling & The Tragedy of the Commons")
    st.markdown("Analyze how the profitability of a Multi-Miner coalition changes as more pools join. When does the cartel become too big to succeed?")

    col_opt1, col_opt2 = st.columns([1, 2.5])
    with col_opt1:
        opt_alpha = st.slider("Base Hashrate per Pool ($\\alpha_{base}$)", 0.01, 0.15, 0.05, 0.01)
        opt_gamma = st.slider("Network Connectivity ($\\gamma$)", 0.0, 1.0, 0.5, 0.1)
        opt_dhop = st.number_input("Delay Added Per Pool ($d_{hop}$ seconds)", 0.0, 30.0, 5.0, 1.0)
        opt_lambda = st.number_input("Block Rate (blocks/hr)", 1.0, 12.0, 6.0, 0.5)
        
        run_opt_btn = st.button("▶ Run Scaling Analysis", type="primary")
        
        st.markdown("""
        ### Theory
        Adding more pools to the cartel increases total hashrate $\\alpha_c$, which helps cross the profitability threshold.
        
        **However:**
        1. Total revenue $R_c$ must be split $N$ ways.
        2. Gossip delay $d_{int}$ grows linearly with each new member, causing severe $q_c$ decay (the Miner's Dilemma).
        """)

    with col_opt2:
        if run_opt_btn:
            with st.spinner("Analyzing cartel scaling dynamics..."):
                scaling_data = analyze_optimal_coalition_size(
                    alpha_base=opt_alpha, 
                    gamma=opt_gamma, 
                    lambda_rate_hr=opt_lambda, 
                    d_hop=opt_dhop, 
                    max_n=int(0.49 // opt_alpha)
                )
                
                if not scaling_data:
                    st.error("Cannot simulate: base hashrate too large or invalid.")
                else:
                    # Prepare dataframe
                    df_scaling = pd.DataFrame(scaling_data)
                    
                    st.subheader("Profitability Curve (Net Profit per Pool)")
                    fig_opt, ax_opt = plt.subplots(figsize=(8, 4))
                    
                    # Plot Net Profit
                    ax_opt.plot(df_scaling['n_pools'], df_scaling['net_profit'], color='#10b981', linewidth=2.5, marker='o')
                    ax_opt.axhline(0, color='#ef4444', linewidth=1.5, linestyle='--')
                    
                    # Formatting
                    ax_opt.set_xlabel('Number of Pools in Cartel (N)')
                    ax_opt.set_ylabel('Net Profit Margin vs Honest')
                    ax_opt.set_xticks(df_scaling['n_pools'])
                    
                    fig_opt.patch.set_alpha(0.0); ax_opt.patch.set_alpha(0.0)
                    ax_opt.tick_params(colors='#94a3b8'); ax_opt.xaxis.label.set_color('#94a3b8'); ax_opt.yaxis.label.set_color('#94a3b8')
                    for s in ax_opt.spines.values(): s.set_color('#333')
                    
                    st.pyplot(fig_opt)
                    
                    # Find optimal
                    max_profit_row = df_scaling.loc[df_scaling['net_profit'].idxmax()]
                    if max_profit_row['net_profit'] > 0:
                        st.success(f"**Optimal Cartel Size:** {int(max_profit_row['n_pools'])} pools. Maximum net profit margin: +{max_profit_row['net_profit']*100:.2f}% per pool.")
                    else:
                        st.error("No profitable cartel size exists under these constraints. Delay penalties destroy any hashrate advantages.")
                        
                    with st.expander("View Raw Scaling Data"):
                        st.dataframe(df_scaling.style.format({
                            'alpha_c': '{:.2f}', 'd_int': '{:.1f}s', 'qc': '{:.4f}', 
                            'rev_c': '{:.4f}', 'rev_per_pool': '{:.4f}', 'net_profit': '{:.4f}'
                        }), use_container_width=True)

    st.divider()
    render_insights('cartel_scaling')


# ==========================================
# TAB: ADAPTIVE Q-LEARNING
# ==========================================
with tab_learning:
    st.header("🧠 Module 9: Adaptive Selfish Mining (RL-Based)")
    st.markdown("Instead of using a fixed mathematical strategy (like SM1), this module uses a **Q-Learning Agent** that learns the optimal time to withhold or release blocks through trial and error.")

    col_q1, col_q2 = st.columns([1, 2.5])
    with col_q1:
        q_alpha = st.slider("Attacker Hashrate ($\\alpha$)", 0.1, 0.49, 0.35, 0.05)
        q_gamma = st.slider("Connectivity ($\\gamma$)", 0.0, 1.0, 0.5, 0.1)
        q_episodes = st.select_slider("Training Episodes", options=[1000, 5000, 10000, 20000], value=5000)
        
        run_q_btn = st.button("🚀 Train & Simulate Agent", type="primary")
        
        st.markdown("""
        ### How it Learns
        The agent receives a **reward** for every block it adds to the main chain and a **penalty** for every honest block.
        
        Over thousands of episodes, it fills a **Q-Table** that maps every state $(l_a, l_h, fork)$ to the most profitable action.
        """)

    with col_q2:
        if run_q_btn:
            with st.spinner(f"Agent is learning for {q_episodes} episodes..."):
                history, q_table = simulate_q_learning(
                    episodes=q_episodes,
                    alpha=q_alpha,
                    gamma_net=q_gamma
                )
                
                st.subheader("Learning Progress (Revenue Ratio)")
                
                # Plot moving average of revenue
                window = 100
                moving_avg = pd.Series(history).rolling(window=window).mean()
                
                fig_q, ax_q = plt.subplots(figsize=(8, 4))
                ax_q.plot(history, alpha=0.1, color='#94a3b8', label='Per Episode')
                ax_q.plot(moving_avg, color='#3b82f6', linewidth=2, label=f'{window}-Ep Moving Avg')
                ax_q.axhline(q_alpha, color='#ef4444', linestyle='--', label='Honest Baseline')
                
                ax_q.set_xlabel('Episode')
                ax_q.set_ylabel('Relative Revenue')
                ax_q.legend()
                
                # Dark theme for plot
                fig_q.patch.set_alpha(0.0); ax_q.patch.set_alpha(0.0)
                ax_q.tick_params(colors='#94a3b8'); ax_q.xaxis.label.set_color('#94a3b8'); ax_q.yaxis.label.set_color('#94a3b8')
                for s in ax_q.spines.values(): s.set_color('#333')
                
                st.pyplot(fig_q)
                
                st.info(f"**Final Learned Performance:** After training, the agent achieved a relative revenue of **{moving_avg.iloc[-1]:.4f}** (Honest was {q_alpha:.4f}).")
                
                with st.expander("Explore Learned Q-Table (Sample States)"):
                    # Sample some common states
                    sample_states = [(1,0,0), (0,1,0), (2,1,0), (1,1,1)]
                    q_data = []
                    for s in sample_states:
                        if s in q_table:
                            q_vals = q_table[s]
                            q_data.append({
                                "State (la, lh, fork)": str(s),
                                "Adopt": q_vals[0],
                                "Wait": q_vals[1],
                                "Override": q_vals[2],
                                "Match": q_vals[3]
                            })
                    if q_data:
                        st.table(pd.DataFrame(q_data))
                    else:
                        st.write("Agent is still exploring. Try more episodes.")

    st.divider()
    render_insights('adaptive_learning')

