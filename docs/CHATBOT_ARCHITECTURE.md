# 🤖 AURA Chatbot Architecture (Final)

## 📋 Project Overview

**Goal**: Build an intelligent, bilingual (English/French) chatbot assistant for the AURA predictive maintenance platform that:
- Answers questions about the dashboard, data, and solution
- Provides context-aware responses related to maintenance operations
- Politely rejects off-topic questions (Robust Scope Enforcement)
- Integrates with HR data to manage field technicians

---

## 🏗️ Final Architecture Design

### System Components

```mermaid
graph TB
    A[User] -->|Types question| B[AssistantWidget.tsx]
    B -->|POST /api/chat/| C[Chat API Endpoint]
    C -->|Get Context| D[Context Manager]
    D -->|Query| E[Live Dashboard Data]
    D -->|Query| F[Sensor History]
    D -->|Query| G[Alerts & Failures]
    D -->|Query| H[HR / Technicians]
    C -->|Generate Response| I[LLM (OpenRouter GPT-4o-mini)]
    I -->|Return Answer| C
    C -->|JSON Response| B
    B -->|Display| A
```

### Data Flow

1. **User Input**: Frontend captures message (e.g., "Who is available?").
2. **Context Gathering**: Backend fetches:
    -   **Live Status**: Current temperature, vibration, confidence.
    -   **Alerts**: Active warnings in the last 24h.
    -   **History**: Similar past failures.
    -   **HR Data**: List of available technicians (`MaintenancePersonnel`).
3. **LLM Processing**:
    -   **System Prompt**: Enforces scope (rejects "coffee machine"), sets language (EN/FR), and provides context.
    -   **Generation**: GPT-4o-mini generates a natural response using the real data.
4. **Response**: JSON sent back to frontend.

---

## 🚀 Features Delivered

### 1. 🧠 Intelligent Backend
-   **No Hardcoded Keywords**: Uses LLM semantic understanding for robust intent detection.
-   **RAG (Retrieval-Augmented Generation)**: Injects real-time DB data into every prompt.

### 2. 👥 HR Integration
-   **Technician Lookup**: Can answer "Who is available?" by querying `MaintenancePersonnel`.
-   **Specialist Routing**: Can identify electrical vs. mechanical specialists.

### 3. 🛡️ Robust Scope Enforcement
-   **Strict Filtering**: Rejects non-industrial maintenance queries (e.g., cars, home appliances).
-   **Security**: Does not execute code or reveal internal system prompts.

### 4. 🌐 Bilingual Support
-   **Seamless Switching**: Automatically detects and replies in English or French.

### 5. 🔄 Conversation Management
-   **New Conversation Button**: Small refresh icon in header allows users to start fresh instantly.
-   **Complete Reset**: Clears both UI messages and deletes history from database (`DELETE /api/chat/clear/`).
-   **User-Friendly UX**: Instant hover tooltip "Start New Conversation".

---

## 🔄 Development Phases (Completed)

| Phase | Status | Description |
| :--- | :--- | :--- |
| **Phase 1: Backend API** | 🟢 Complete | Created `/api/chat/` and `ChatMessage` model. |
| **Phase 2: Intent Logic** | 🟢 Complete | Moved from keywords to LLM-based routing. |
| **Phase 3: Context RAG** | 🟢 Complete | Integrated Sensors, Alerts, and History. |
| **Phase 4: LLM Integration** | 🟢 Complete | Connected OpenRouter (GPT-4o-mini). |
| **Phase 5: Frontend UI** | 🟢 Complete | Built `AssistantWidget.tsx` with animations. |
| **Phase 6: Testing** | 🟢 Complete | Verified with Stress Tests. |
| **Phase 7: HR Integration** | 🟢 Complete | Added Technician data availability. |

---

## 🎓 Lessons Learned
-   **LLM > Keywords**: For natural language, semantic understanding is far superior to keyword matching.
-   **Context is Key**: The chatbot is only as smart as the data you give it. Adding HR data immediately made it more useful.
-   **Robustness**: "Hard" tests (like the coffee machine example) are essential to prevent scope creep.

---

## 📝 Maintenance Guide
-   **To Add New Data**: Update `get_chatbot_context` in `views.py`.
-   **To Change Scope**: Edit the `system_prompt` in `get_llm_response`.
-   **To Update UI**: Modify `AssistantWidget.tsx`.
