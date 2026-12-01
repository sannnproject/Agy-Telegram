# SANN404 AGENT🤖

### Remote AI Agent Control Through Telegram

<p align="left">
  <img src="https://img.shields.io/badge/SANN404-AGENT-111827?style=for-the-badge" alt="SANN404 AGENT"/>
  <img src="https://img.shields.io/badge/Open%20Source-Project-16A34A?style=for-the-badge&logo=github&logoColor=white" alt="Open Source"/>
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/Telegram-Bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram"/>
</p>

<p align="left">
  <img src="https://img.shields.io/badge/Antigravity-CLI-4285F4?style=flat-square&logo=google&logoColor=white" alt="Antigravity"/>
  <img src="https://img.shields.io/badge/Protocol-ACP-7C3AED?style=flat-square" alt="ACP"/>
  <img src="https://img.shields.io/badge/GitHub-Integration-181717?style=flat-square&logo=github" alt="GitHub"/>
  <img src="https://img.shields.io/badge/Storage-Local%20JSON-16A34A?style=flat-square&logo=json" alt="JSON"/>
  <img src="https://img.shields.io/badge/Database-Not%20Required-22C55E?style=flat-square" alt="No Database"/>
</p>

**SANN404 AGENT** is an open-source Telegram-based remote control interface for Antigravity AI Agent.

The project integrates Telegram Bot, Python Backend, Antigravity CLI, and Agent Client Protocol (ACP) to provide remote access to an AI coding agent through a messaging interface.

Users can send instructions, manage agent sessions, connect GitHub accounts, browse repositories, clone projects, activate workspaces, and interact with their AI Agent remotely.

The application runs in the user's own Linux environment. Telegram acts as the remote interface, while the AI Agent and project workspace run locally.

---

## Overview

SANN404 AGENT uses a local-first architecture. The Python backend communicates with Antigravity CLI through ACP using JSON-RPC over standard input and output.

### Architecture

```text
Telegram User
      |
      v
Telegram Bot
      |
      v
Python Backend
      |
      +-------------------+
      |         |         |
      v         v         v
   Session   GitHub     Skill
   Manager   Manager   Manager
      |         |         |
      +---------+---------+
                |
                v
             ACP Client
                |
          JSON-RPC / stdio
                |
                v
          Antigravity CLI
                |
                v
             AI Agent
                |
                v
          Local Workspace
