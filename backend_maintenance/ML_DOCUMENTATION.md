# AURA Predictive Engine: Technical Documentation

## 1. Executive Summary
The AURA Predictive Engine is a **Cognitive Maintenance System** designed for OCP's critical industrial assets. It goes beyond simple failure prediction by automating the entire decision-making chain: **Detect → Diagnose → Assign**.

### Core Innovations
1.  **Hybrid Intelligence:** Combines Hard Physics Rules, Statistical ML, and Generative AI.
2.  **Context-Aware RAG:** Retrieves historical maintenance logs based on *specific physical symptoms*, effectively digitizing the "tribal knowledge" of senior engineers.
3.  **Semantic Dispatching:** Dynamically assigns the correct technician (Electrician vs. Mechanic) by analyzing the AI's diagnosis, overcoming static database labels.

---

## 2. Feature Engineering: The "Drift" Strategy

Raw sensor data is noisy. A vibration of `4.5 mm/s` might be normal under full load but critical at idle. To solve this, AURA calculates **Dynamic Trends** (Drifts) in real-time.

### The Math
For every sensor (Vibration, Temperature, Current), we calculate:
*   **Short-Term Mean ($Avg_{Short}$):** Window = 1 hour (Noise reduction).
*   **Long-Term Mean ($Avg_{Long}$):** Window = 24 hours (Baseline).
*   **The Drift:**
    $$Drift = Avg_{Short} - Avg_{Long}$$

### Interpretation
*   **Positive Drift (+):** Degradation (Friction, Siltation, Overheating).
*   **Negative Drift (-):** Disconnection (Broken belt, Cavitation, Leak).
*   **Zero Drift:** Stable operation.

---

## 3. The 4-Layer Inference Pipeline

When telemetry arrives, it passes through four "Intelligence Gates":

### Layer 1: The Physics Safety Net (Hard Rules)
Before invoking AI, we check immutable physical laws to ensure safety.
*   **Logic:** If `Temp > 90°C` OR `Vibration > 7 mm/s` $\rightarrow$ **CRITICAL ALERT**.
*   **Logic:** If `Amps < 1.0` $\rightarrow$ **OFFLINE** (Suppress false alarms).
*   **Role:** Acts as a fail-safe override against ML uncertainty.

### Layer 2: The Predictive Model (Random Forest)
If values are within physical limits but trending abnormally:
*   **Model:** Random Forest Classifier (100 Trees, Class Weighted).
*   **Training:** Learned from 2019-2020 historical data using a **"Time-To-Failure"** labeling strategy (24h pre-failure window).
*   **Role:** Detects subtle patterns that precede a breakdown.

### Layer 3: Context-Aware RAG (Generative AI)
Once an anomaly is flagged, the system consults OCP's history.
*   **Symptom Extraction:** The system identifies the root vector (e.g., "High Vibration" or "Low Amperage").
*   **Smart Retrieval:** It queries the `FailureEvents` database using **Dynamic Filters**:
    *   *If Vib > 5:* Search history for keywords: *"Bearing", "Alignment", "Screw"*.
    *   *If Temp > 75:* Search history for keywords: *"Winding", "Grease", "Cooling"*.
*   **Synthesis:** The LLM (Qwen 2.5) generates a diagnosis combining the **Current Data** + **Historical Precedents**.

### Layer 4: Semantic Dispatching (The Router)
Standard systems blindly assign alerts based on static asset codes (e.g., "Ventilator = Mechanic"). AURA is smarter.
*   **Analysis:** The system parses the LLM's text diagnosis.
*   **Routing Logic:**
    *   If diagnosis contains *"Winding/Voltage"* $\rightarrow$ Assign **ELECTRIQUE**.
    *   If diagnosis contains *"Pressure/Leak"* $\rightarrow$ Assign **HYDRAULIQUE**.
    *   Default $\rightarrow$ Assign **MECANIQUE**.
*   **Impact:** Prevents sending a mechanic to fix a blown fuse.

---

## 4. Training & Validation

### "Hold-One-Out" Chronological Validation
We strictly avoid random shuffling (`train_test_split`) to prevent "Time Leakage."
*   **Training Set:** Historical data up to the week *before* the last known failure.
*   **Test Set:** The 7 days surrounding the last specific breakdown.
*   **Goal:** Verify if AURA would have alerted the operator if it were running live during that specific week.

### Handling Imbalance
*   **Strategy:** `class_weight='balanced'`.
*   **Effect:** The model penalizes missing a breakdown 20x more than a false alarm, optimizing for **Recall**.

---

## 5. Summary of Performance
*   **Global Accuracy:** ~93%
*   **Recall on Normal State:** ~97% (Very low false alarm rate).
*   **Precision on Failures:** ~35%.
    *   *Interpretation:* When AURA alerts, there is a **1 in 3 chance** of immediate breakdown. This provides a high-confidence "Check Engine" signal for operators without overwhelming them with noise.

---

## 6. Conclusion
AURA is a **System of Intelligence**, not just a dashboard. By digitizing the historical context and understanding the *semantics* of failure, it empowers the maintenance team to act on **Root Causes**, not just symptoms.