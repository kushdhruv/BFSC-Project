# Understand the 8 Research Modules: A Simplified Guide

This document breaks down exactly what each of the 8 simulation modules in this project does. It explains the goal of the module, the variables and constraints we tested, the assumptions we made, and our final research findings.

---

## Module 1: Baseline MDP (The Foundation)
**What We Are Trying To Do:**  
We are re-creating the original, theoretical mathematical model of "Selfish Mining" (created by Eyal & Sirer). This serves as our "baseline" truth. It answers the basic question: *If network conditions are perfect, at what hashrate does cheating become profitable?*

**Constraints & Variables Tested:**  
*   **$\alpha$ (Attacker Hashrate):** Tested between **5% to 45%**.
*   **$\gamma$ (Network Connectivity):** Tested between **0.0 to 1.0**. (This is the percentage of honest miners who accidentally mine on the attacker's block during a tie).

**What We Took Into Consideration (Assumptions):**  
*   We assumed network delay is strictly **zero**. Ties are resolved instantly based purely on $\gamma$.
*   We assumed the difficulty of mining stays exactly the same forever.

**Our Findings:**  
If $\gamma$ is high (the attacker has great network connections), they can be profitable with just 25% hashrate. However, in the real world, $\gamma$ is rarely above 0.5. Therefore, under "perfect" baseline conditions, an attacker realistically needs **>33% hashrate** to ensure they don't lose money.

---

## Module 2: Delay Impact (The Novel Contribution)
**What We Are Trying To Do:**  
The baseline model assumed internet communication is instant. We know it isn't. We wanted to see what happens when we inject physical latency (delay) into block propagation. Does a slow network make selfish mining easier or harder?

**Constraints & Variables Tested:**  
*   **$\alpha$ (Attacker Hashrate):** Tested between **15% to 30%**.
*   **$d_{a,h}$ (Network Delay):** Tested between **0.1 seconds to 2.0 seconds**.

**What We Took Into Consideration (Assumptions):**  
*   The attacker has 0 internal delay and hears about honest blocks instantly.
*   Honest miners waste their computational power on "stale" (old) blocks while waiting for the newest block to propagate across the slow internet.

**Our Findings:**  
Network delay **massively benefits the attacker**. Because honest miners waste time due to latency, the attacker's *effective* hashrate is artificially inflated. An attacker with just 20% hashrate can become highly profitable if the network delay is larger than 1.0 seconds.

---

## Module 3: Heuristic Detection Engine
**What We Are Trying To Do:**  
If an attacker is selfish mining, they will cause a lot of "orphan" blocks (blocks that honest miners found but were discarded). We built an engine to mathematically detect these spikes in orphan rates to catch attackers in real-time.

**Constraints & Variables Tested:**  
*   **Z-Score Threshold:** Tested between **1.0 to 10.0**. (How abnormal the orphan rate must be to trigger an alarm).
*   **Rolling Window Size:** Tested between **100 to 5000 blocks**. (How much history the detector looks at).

**What We Took Into Consideration (Assumptions):**  
*   Honest networks have a predictable, normal rate of orphaned blocks.
*   The attacker releases their secret blocks in sudden "bursts," which heavily distorts that normal rate.

**Our Findings:**  
Heuristic detection is highly effective. If we observe the network over a long window (>2000 blocks), we can detect block withholding attacks with **>95% accuracy**. Short observation windows cause false alarms due to natural variance (luck).

---

## Module 4: Eclipse Attack + Composition
**What We Are Trying To Do:**  
What if the attacker is weak, but they manage to hack the routers/connections of honest miners? An Eclipse Attack isolates a portion of the honest network so they only hear from the attacker. We wanted to see how this composition changes profitability.

**Constraints & Variables Tested:**  
*   **$\alpha$ (Base Hashrate):** Tested between **10% to 20%**.
*   **$\alpha_E$ (Eclipsed Hashrate):** Tested between **5% to 20%**. (The amount of honest hashrate the attacker successfully isolated).

**What We Took Into Consideration (Assumptions):**  
*   Eclipsed nodes are completely cut off from the honest network.
*   They are tricked into mining on the attacker's private chain.

**Our Findings:**  
This is the most devastating attack. An attacker with a weak 20% hashrate (normally highly unprofitable) can become **massively profitable** by eclipsing just 15% of the network. Defending the P2P network layer from sybil/eclipse attacks is just as important as overall hashrate distribution.

---

## Module 5: Multi-Pool Coalition Simulator (MPSMC)
**What We Are Trying To Do:**  
If the threshold to attack is 33%, and no single pool has 33%, what if two 15% pools team up? We modeled multiple independent pools colluding over the internet to share a private chain. 

**Constraints & Variables Tested:**  
*   **$\alpha_1, \alpha_2$ (Pool Hashrates):** Tested between **10% to 25%** each.
*   **$d_{int}$ (Internal Sync Delay):** Tested between **0 to 120 seconds**. (The latency required for the two pools to securely talk to each other).

**What We Took Into Consideration (Assumptions):**  
*   The colluding pools must coordinate over the public internet, introducing a delay ($d_{int}$).
*   This delay causes a "Coordination Bias" ($q_c$), meaning the pools might accidentally orphan each other's blocks because they didn't sync fast enough.

**Our Findings:**  
If pools can sync in <10 seconds, collusion is highly profitable. However, if their sync delay exceeds 60 seconds, the communication overhead destroys the attack. We call this the **"Miner's Dilemma"**—the physical latency of the internet naturally prevents massive cartels from forming successfully.

---

## Module 6: Difficulty Adjustment Exploitation
**What We Are Trying To Do:**  
Bitcoin automatically adjusts its "mining difficulty" every 2 weeks based on how fast blocks are being found. We simulated how a selfish miner hiding blocks tricks the network into lowering the difficulty.

**Constraints & Variables Tested:**  
*   **$\alpha$ (Attacker Hashrate):** Tested between **10% to 45%**.
*   **Epochs (Timeframes):** Tested across **1 to 20 difficulty adjustment periods**.

**What We Took Into Consideration (Assumptions):**  
*   The attacker sustains their attack for months (crossing multiple epoch boundaries).
*   The honest network does not intervene or hard-fork.

**Our Findings:**  
Selfish mining is a long-term game. In the short term, the attacker takes a huge risk. But if sustained over >5 epochs, the network difficulty drops significantly. This creates a massive compounding bonus, artificially inflating the attacker's future revenue far beyond what stationary models predict.

---

## Module 7: Proof-of-Stake Validator Withholding
**What We Are Trying To Do:**  
We wanted to prove that block withholding isn't just a Proof-of-Work (Bitcoin) problem. We adapted the attack to Ethereum 2.0's Proof-of-Stake mechanism (LMD-GHOST).

**Constraints & Variables Tested:**  
*   **Stake Fraction:** Tested between **10% to 45%** of the total ETH staked.
*   **Attestation Delay:** Tested between **0 to 5 slots** (How long the attacker withholds their votes).

**What We Took Into Consideration (Assumptions):**  
*   The attacker knows exactly when they are chosen to propose a block.
*   The network applies a "Proposer Boost" weight to timely blocks.

**Our Findings:**  
PoS is highly vulnerable to micro-timing attacks. Because validators know their slots in advance, an attacker with >30% stake can execute a highly precise "1-slot withholding" attack. This weaponizes the Proposer Boost to successfully cause chain reorganizations against honest nodes.

---

## Module 8: Cartel Scaling (The Tragedy of the Commons)
**What We Are Trying To Do:**  
Following up on Module 5, we asked: *What is the optimal size of a cartel?* If combining 2 pools is good, is combining 20 pools better? We scaled the number of pools ($N$) to see when the attack breaks down.

**Constraints & Variables Tested:**  
*   **$N$ (Number of Pools):** Scaled up to the 50% network limit.
*   **$d_{hop}$ (Delay Added Per Pool):** Tested between **0 to 30 seconds**. (The overhead added to the gossip protocol for every new member joining).

**What We Took Into Consideration (Assumptions):**  
*   Total cartel revenue must be split evenly among all $N$ participants.
*   Gossip delay increases linearly as the cartel grows ($d_{int} = d_{hop} \times (N-1)$).

**Our Findings:**  
This is our most novel finding. **There is a strict mathematical limit to selfish mining cartels.** While adding more members increases total hashrate, the "Tragedy of the Commons" takes over. The compounding communication delay destroys coordination, and the total revenue must be diluted among too many people. A selfish mining cartel naturally caps out at a very small size (typically 3 or 4 pools) before individual profits plunge into the negative.

---

## Module 9: Adaptive Q-Learning Attacker (The Original Contribution)
**What We Are Trying To Do:**  
Existing research assumes attackers follow a fixed, pre-calculated mathematical strategy (like SM1). We wanted to see if an AI (specifically a Reinforcement Learning agent) could **discover** selfish mining strategies on its own without being told the rules of SM1.

**Constraints & Variables Tested:**  
*   **$\alpha$ (Attacker Hashrate):** Tested between **10% to 49%**.
*   **$\gamma$ (Connectivity):** Tested between **0.0 to 1.0**.
*   **Training Episodes:** Scaled from **1,000 to 20,000 episodes** to track the learning curve.

**What We Took Into Consideration (Assumptions):**  
*   The agent starts with zero knowledge (a random Q-table).
*   The agent learns by receiving rewards for selfish blocks and penalties for losing races.
*   The state space includes attacker lead, honest lead, and active forks.

**Our Findings:**  
This is our most important original contribution. The AI successfully **re-discovers the SM1 strategy** purely through trial and error. As training progresses, the agent's revenue ratio clearly climbs from a "clueless" baseline to significantly out-performing an honest miner. This proves that real-world attackers don't need academic papers to cheat—they can simply deploy learning algorithms to find the most profitable way to exploit a protocol.
