# 🤖 Relay | AI Social Media Reply Assistant

**Relay** is an intelligent orchestration platform designed to streamline social media engagement. By leveraging advanced Large Language Models (LLMs) and automated pipelines, Relay helps creators and brands manage high volumes of community interaction without losing the personal touch.

---

## 🚀 The Vision
In the era of viral content, creators often face a "bottleneck of engagement." Authentic connection becomes impossible when thousands of comments flood in. Relay solves this by acting as an **AI-powered filter and drafting assistant**, ensuring no valuable interaction is missed while maintaining brand safety through human-in-the-loop moderation.

---

## 🎯 The Problem
Traditional social media management is:
1.  **Overwhelming**: Manual replies to hundreds of comments are time-consuming.
2.  **Inconsistent**: Maintaining a consistent brand voice across different languages and intents is difficult.
3.  **Missing Context**: Simple automated replies often miss the nuance of a user's question or specific sentiment.
4.  **Inefficient**: Switching between platforms to manage engagement creates friction.

## ✨ The Solution: Relay
Relay transforms this workflow into a seamless, AI-integrated dashboard:
-   **Automated Fetching**: Pulls the latest comments directly from the YouTube API.
-   **Multi-Stage AI Analysis**:
    -   **Language Detection**: Automatically identifies the language of the comment to reply in kind.
    -   **Intent Classification**: Recognizes if a comment is a Query, Gratitude, Feedback, or Spam.
    -   **Contextual Understanding**: Summarizes the core meaning to ensure the reply is relevant.
-   **Intelligent Drafting**: Generates context-aware, brand-safe replies using Llama 3.1 (via Groq).
-   **Human-in-the-Loop Moderation**: A sleek Streamlit interface allows users to review, edit, and approve replies before they go live.
-   **Performance Tracking**: Integrated metrics for AI acceptance, rejection rates, and response times.

---

## 🛠️ Tech Stack
Relay is built with a modern, modular architecture:

| Component | Technology | Role |
| :--- | :--- | :--- |
| **Frontend** | [Streamlit](https://streamlit.io/) | Interactive moderator dashboard |
| **Orchestration** | [LangChain](https://www.langchain.com/) | LLM chain management and prompt logic |
| **Intelligence** | [Groq](https://groq.com/) (Llama 3.1 8B) | Ultra-fast inference for analysis and generation |
| **Data Layer** | [SQLite](https://www.sqlite.org/) | Reliable persistence for comments and history |
| **Integration** | [YouTube Data API v3](https://developers.google.com/youtube/v3) | Direct social media connectivity |
| **Language** | Python 3.10+ | Core application logic |

---

## 🏗️ Architecture Overview

Relay uses a "Chain of Thought" inspired pipeline for processing every comment:
1.  **Ingestion**: `youtube_client.py` fetches raw data.
2.  **Database**: `database.py` ensures exactly-once processing (deduplication).
3.  **The Processor**:
    -   `language_chain.py` → Identifies source language.
    -   `intent_chain.py` → Classifies the user's goal.
    -   `understanding_chain.py` → Extracts core meaning.
    -   `reply_chain.py` → Sythesizes a candidate reply with a validation loop to prevent hallucinations.
4.  **UI Layer**: `ui/app.py` presents the findings for human approval.

---

## 📥 Getting Started

### Prerequisites
- Python 3.10 or higher
- A [Groq API Key](https://console.groq.com/)
- YouTube API Credentials (`client_secret.json`)

### Installation & Setup

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/yourusername/relay-ai-assistant.git
    cd relay-ai-assistant
    ```

2.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Configuration**
    - Create a `.env` file from the example:
      ```bash
      cp .env.example .env
      ```
    - Add your `GROQ_API_KEY` to the `.env` file.
    - Place your `client_secret.json` in the root directory for YouTube OAuth.

4.  **Launch the App**
    ```bash
    streamlit run ui/app.py
    ```

---

## 🗺️ Roadmap
- [ ] **Multi-Platform Support**: Integration with X (Twitter), LinkedIn, and Instagram.
- [ ] **Custom Personas**: Allow users to define specific brand voices (Professional, Witty, Supportive).
- [ ] **Batch Processing**: One-click approval for high-confidence AI replies.
- [ ] **Advanced Analytics**: Sentiment trends and community engagement reports.

---

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

---
*Built with ❤️ for the creator community.*
