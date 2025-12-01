# 🤖 AURA Chatbot Architecture

## 📋 Project Overview

**Goal**: Build an intelligent, bilingual (English/French) chatbot assistant for the AURA predictive maintenance platform that:
- Answers questions about the dashboard, data, and solution
- Provides context-aware responses related to maintenance operations
- Politely rejects off-topic questions
- Integrates with the existing backend AI infrastructure

---

## 🎯 Current Status (Initial Assessment)

### ✅ What's Working
1. **Frontend Widget** ([AssistantWidget.tsx](file:///c:/Users/wafae/OneDrive/Desktop/AUR/front_end/components/AssistantWidget.tsx))
   - Beautiful UI with notification badges
   - Message display with warning/normal types
   - Smooth animations and responsive design
   - Dark mode support

2. **Backend AI Infrastructure**
   - OpenRouter integration (GPT-4o-mini) for maintenance diagnostics
   - Historical context retrieval (RAG)
   - Sensor data analysis
   - Alert system

### ❌ What's Missing
1. **No Chat API Endpoint**
   - Frontend has hardcoded responses
   - No backend `/api/chat/` endpoint exists
   - No integration between frontend and backend AI

2. **No Context Management**
   - No conversation history tracking
   - No user session management
   - No context about dashboard state

3. **No Bilingual Support**
   - Current AI prompts are in French only
   - No language detection/switching

4. **No Scope Filtering**
   - No mechanism to reject off-topic questions
   - No predefined knowledge base about the solution

---

## 🏗️ Architecture Design

### System Components

```mermaid
graph TB
    A[User] -->|Types question| B[AssistantWidget.tsx]
    B -->|POST /api/chat/| C[Chat API Endpoint]
    C -->|Detect intent| D[Intent Classifier]
    D -->|Get context| E[Context Manager]
    E -->|Query| F[Knowledge Base]
    E -->|Query| G[Live Dashboard Data]
    E -->|Query| H[Sensor History]
    D -->|Generate response| I[LLM OpenRouter]
    I -->|Return answer| C
    C -->|JSON response| B
    B -->|Display| A
```

### Data Flow

1. **User Input** → Frontend captures message
2. **Language Detection** → Identify English/French
3. **Intent Classification** → Determine if question is in-scope
4. **Context Gathering** → Collect relevant data (alerts, sensors, etc.)
5. **LLM Generation** → OpenRouter generates contextual response
- [ ] Add bilingual support (language detection)

**Files to Modify**:

**Allowed Topics**:
- Dashboard metrics and charts
- Sensor data interpretation
- Alert explanations
- Maintenance recommendations
- System status
- Historical failure analysis
- OCP operations

**Rejected Topics**:
- [ ] Build dynamic prompt with context

**Context Sources**:
1. **Live Data**: `/api/live-data/` (last 20 predictions)
- [ ] Handle API errors gracefully

**System Prompt Template**:
```
You are AURA, an AI assistant for OCP's predictive maintenance platform.
Language: {detected_language}
Context: {dashboard_data}
Recent Alerts: {alerts}
User Question: {question}

Provide helpful, concise answers about:
- Dashboard metrics and their meaning
- Sensor data interpretation
- Alert explanations
- Maintenance recommendations
- [ ] Display typing indicator
- [ ] Handle bilingual responses

---

### Phase 6: Testing & Refinement
**Status**: 🔴 Not Started

**Tasks**:
- [ ] Test English questions
- [ ] Test French questions
- [ ] Test off-topic rejection
- [ ] Test context awareness
- [ ] Test error scenarios
- [ ] Optimize response time
- [ ] Refine prompts based on feedback

---

## 🔄 Working Process

### Iterative Development Cycle

1. **I Propose** → Explain the next step and implementation approach
2. **You Review** → Ask questions, request clarifications
3. **I Implement** → Make the code changes
4. **You Test** → Try it out and provide feedback
5. **We Iterate** → Refine based on your feedback
6. **Update This Doc** → Track progress and learnings

### Communication Protocol

*This section will be updated as we make architectural decisions*

### Lessons Learned
*This section will capture insights from testing and iteration*

---

## 📝 Next Steps

**Immediate Action**: Start Phase 1 - Backend Chat API

**First Implementation**:
1. Create basic chat endpoint
2. Test with simple echo response
3. Add language detection
4. Integrate with OpenRouter

**Ready to begin?** Let me know and I'll start with Phase 1, Step 1!
