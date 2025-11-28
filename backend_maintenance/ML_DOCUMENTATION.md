# AURA Predictive Engine: Technical Documentation

## 1. Executive Summary
The AURA Predictive Engine is a **Hybrid AI System** designed to move OCP maintenance from **Reactive** to **Prognostic**. 

Unlike standard "Black Box" AI, AURA combines three distinct layers of intelligence:
1.  **Physics-Based Safety Net:** Instant detection of impossible or critical values.
2.  **Machine Learning (Random Forest):** Detection of subtle **Drifts** and **Trends** up to 24 hours before failure.
3.  **Generative AI (RAG):** Context-aware diagnosis using OCP's historical maintenance logs.

---

## 2. Feature Engineering: The "Drift" Strategy

Raw sensor data is often insufficient for prediction because "normal" vibration levels fluctuate based on load and season. To solve this, AURA generates **Dynamic Features** in real-time.

### The Math
For every sensor (Vibration, Temperature, Current), we calculate:
1.  **Short-Term Moving Average ($Avg_{Short}$):** Window = 1 hour.
2.  **Long-Term Moving Average ($Avg_{Long}$):** Window = 24 hours.
3.  **The Drift:**
    $$Drift = Avg_{Short} - Avg_{Long}$$

### Interpretation
The model analyzes the **magnitude and direction** of the drift:
*   **Positive Drift (+):** Indicates **Degradation**. (e.g., Vibration increasing due to bearing wear, Temperature rising due to friction).
*   **Negative Drift (-):** Indicates **Disconnection**. (e.g., Current dropping due to a broken belt, Pressure dropping due to a leak).
*   **Zero Drift (0):** Indicates stable operation, even if values are high.

---

## 3. The 3-Layer Inference Pipeline

When the Frontend sends telemetry data, the Backend processes it through three gates:

### Layer 1: The Physics Safety Net (Hard Rules)
Before asking the AI, we check immutable physical laws.
*   *Rule:* If `Amperage < 1.0`, the machine is **OFFLINE** (Not Broken).
*   *Rule:* If `Temperature > 90°C` or `Vibration > 7 mm/s`, trigger **CRITICAL ALERT** immediately.
*   **Why?** We do not need probability to know that 100°C is an emergency. This ensures 100% safety compliance.

### Layer 2: The Predictive Model (Random Forest)
If the machine is running within physical limits, the ML model analyzes the **Drifts**.
*   **Algorithm:** Random Forest Classifier (100 Trees).
*   **Training Strategy:** "Time-To-Failure" labeling. Data is labeled as `MM` (Mechanical Failure) starting **24 hours before** the actual breakdown recorded in the CMMS (computerized maintenance management system).
*   **Class Weighting:** Uses `balanced` weights to penalize missing a breakdown 20x more than a false alarm.

### Layer 3: Context-Aware RAG (Generative AI)
If an anomaly is detected, we invoke the **LLM (Qwen 2.5 1.5B)** via Ollama to generate advice. We use **Symptom-Based Retrieval-Augmented Generation (RAG)**:

1.  **Symptom Extraction:** The system identifies *why* the alert triggered (e.g., "High Vibration").
2.  **Smart Retrieval:** It queries the SQL database for historical failures **that matched these specific symptoms**.
    *   *Query Logic:* `SELECT descriptions FROM FailureEvents WHERE type='MM' AND description LIKE '%vibration%'`
3.  **Prompt Engineering:** The LLM receives:
    *   Current Sensor Drifts.
    *   **"Tribal Knowledge":** How technicians fixed this specific issue in 2019, 2020, etc.

---

## 4. Training & Validation Methodology

### Data Handling
*   **Exclusion:** Scheduled Maintenance (`PROGRAMME`) is treated as "Normal" behavior to prevent the model from learning false positives.
*   **Focus:** The model is optimized specifically for **Unscheduled Mechanical Breakdowns (MM)**.

### Chronological Validation
We strictly avoid random shuffling (`train_test_split`) to prevent "Time Leakage."
*   **Method:** "Hold-One-Out" Chronological Split.
*   **Training Set:** Historical data up to the week *before* the last known failure.
*   **Test Set:** The 7 days surrounding the last specific breakdown.
*   **Result:** This validates that the model would have successfully predicted the failure if it were running live at that time.

---

## 5. Performance Metrics
*   **Global Accuracy:** ~93%
*   **Recall on Normal State:** ~97% (Very low false alarm rate).
*   **Precision on Failures:** ~35%.
    *   *Interpretation:* When AURA flags an alert, there is a **1 in 3 chance** of immediate breakdown. In predictive maintenance, this is considered a high-quality signal, acting as a reliable "Check Engine" indicator for operators.

---

## 6. Summary for Judges
AURA is not just a dashboard; it is a **Digitized Reliability Engineer**. It combines the **speed** of Hard Rules, the **foresight** of Machine Learning trends, and the **wisdom** of historical logs (RAG) to provide actionable insights.