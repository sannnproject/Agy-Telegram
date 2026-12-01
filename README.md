# SANN404 AGENT

### Remote AI Agent Control Through Telegram

```{=html}
<p align="left">
```
`<img src="https://img.shields.io/badge/SANN404-AGENT-111827?style=for-the-badge" alt="SANN404 AGENT"/>`{=html}
`<img src="https://img.shields.io/badge/Open%20Source-Project-16A34A?style=for-the-badge&logo=github&logoColor=white" alt="Open Source"/>`{=html}
`<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>`{=html}
`<img src="https://img.shields.io/badge/Telegram-Bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram"/>`{=html}
```{=html}
</p>
```
```{=html}
<p align="left">
```
`<img src="https://img.shields.io/badge/Antigravity-CLI-4285F4?style=flat-square&logo=google&logoColor=white" alt="Antigravity"/>`{=html}
`<img src="https://img.shields.io/badge/Protocol-ACP-7C3AED?style=flat-square" alt="ACP"/>`{=html}
`<img src="https://img.shields.io/badge/GitHub-Integration-181717?style=flat-square&logo=github" alt="GitHub"/>`{=html}
`<img src="https://img.shields.io/badge/Storage-Local%20JSON-16A34A?style=flat-square&logo=json" alt="JSON"/>`{=html}
`<img src="https://img.shields.io/badge/Database-Not%20Required-22C55E?style=flat-square" alt="No Database"/>`{=html}
```{=html}
</p>
```
**SANN404 AGENT** is an open-source Telegram-based remote control
interface for Antigravity AI Agent.

The project integrates Telegram Bot, Python Backend, Antigravity CLI,
and Agent Client Protocol (ACP) to provide remote access to an AI coding
agent through a messaging interface.

Users can send instructions, manage agent sessions, connect GitHub
accounts, browse repositories, clone projects, activate workspaces, and
interact with their AI Agent remotely.

The application runs in the user's own Linux environment. Telegram acts
as the remote interface, while the AI Agent and project workspace run
locally.

------------------------------------------------------------------------

## Overview

SANN404 AGENT uses a local-first architecture. The Python backend
communicates with Antigravity CLI through ACP using JSON-RPC over
standard input and output.

### Architecture

``` text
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
```

------------------------------------------------------------------------

## Features

### Telegram AI Agent

-   Send prompts through Telegram.
-   Forward instructions to Antigravity through ACP.
-   Receive agent activity updates.
-   Display processing status.
-   Manage agent sessions.
-   Receive generated responses.
-   Automatically deliver available output files.

### Antigravity CLI Integration

-   Launch Antigravity through ACP.
-   JSON-RPC request and response handling.
-   ACP notification processing.
-   Agent session management.
-   Permission request handling.
-   Asynchronous process management.
-   Workspace-specific agent sessions.

### GitHub Integration

-   Connect GitHub using a Personal Access Token.
-   Validate GitHub credentials.
-   Display connected account information.
-   Browse repositories.
-   Search repositories.
-   Navigate repository results using pagination.
-   View repository information.
-   Clone repositories locally.
-   Activate cloned repositories as AI Agent workspaces.

Currently, repository cloning uses the repository's default branch.

### Skill Management

-   View available skills.
-   Install skills from GitHub repositories.
-   Select multiple skills.
-   Auto Mode.
-   Clear selected skills.
-   Paginated skill selection.
-   Integrate skill instructions into AI prompts.

Skills use the `SKILL.md` format and are installed into the Antigravity
skill configuration directory.

### Workspace Management

-   Maintain separate user workspaces.
-   Store cloned repositories locally.
-   Provide project directories for the AI Agent.
-   Keep project files on the local machine.
-   Reuse previously cloned repositories.

### Session Management

-   Create new agent sessions.
-   Retrieve active agent information.
-   Display session status.
-   Close agent sessions.
-   Store session metadata locally.
-   Associate sessions with project workspaces.

### Permission Handling

ACP permission requests can be processed through the Telegram interface,
allowing users to handle agent permission requests remotely.

Always review permission requests carefully, especially when working
with unfamiliar repositories.

### Local Storage

SANN404 AGENT does not require an external database.

Application data is stored locally using JSON files and local
directories.

No mandatory dependency on PostgreSQL, MySQL, MongoDB, Supabase, or
Firebase.

------------------------------------------------------------------------

## Technology Stack

  Technology            Purpose
  --------------------- ------------------------------
  Python                Backend application
  python-telegram-bot   Telegram integration
  Antigravity CLI       AI Agent engine
  ACP                   Agent communication protocol
  JSON-RPC              Client-server communication
  asyncio               Asynchronous execution
  HTTPX                 GitHub API requests
  Git                   Repository management
  JSON                  Local storage
  Linux                 Runtime environment

------------------------------------------------------------------------

## Project Structure

``` text
Agy-Telegram/
│
├── assets/
│
├── core/
│   ├── __init__.py
│   ├── acp_client.py
│   ├── git_manager.py
│   ├── github_auth.py
│   ├── github_client.py
│   ├── model_manager.py
│   ├── permission_manager.py
│   ├── session_manager.py
│   ├── skill_installer.py
│   └── workspace_manager.py
│
├── handlers/
│   ├── __init__.py
│   ├── chat.py
│   ├── github.py
│   ├── permissions.py
│   ├── skills.py
│   └── start.py
│
├── keyboards/
│   ├── __init__.py
│   └── main_menu.py
│
├── storage/
│   ├── acp_capabilities.json
│   ├── agents.json
│   ├── github/
│   │   └── tokens.json
│   ├── history/
│   ├── model_cache.json
│   ├── skill_selections.json
│   └── workspaces/
│
├── utils/
│
├── inspect_acp.py
├── main.py
├── requirements.txt
│
├── test_acp.py
├── test_client.py
├── test_permission_integration.py
├── test_permissions.py
├── test_sessions.py
└── test_workspace.py
```

### Directory Explanation

  Directory / File     Description
  -------------------- -----------------------------------------------------
  `core/`              Core application logic and integrations.
  `handlers/`          Telegram commands and message handlers.
  `keyboards/`         Telegram inline keyboards and interface components.
  `assets/`            Project assets.
  `storage/`           Local application data and runtime storage.
  `utils/`             Shared utilities and helper functions.
  `main.py`            Main application entry point.
  `config.json`        Local application configuration.
  `requirements.txt`   Python dependencies.
  `inspect_acp.py`     ACP inspection utility.
  `test_*.py`          Application tests.

### Core Modules

  Module                    Responsibility
  ------------------------- ------------------------------------------
  `acp_client.py`           ACP communication with Antigravity.
  `git_manager.py`          Git repository operations.
  `github_auth.py`          GitHub authentication and token storage.
  `github_client.py`        GitHub API integration.
  `model_manager.py`        Model management component.
  `permission_manager.py`   Permission request management.
  `session_manager.py`      AI Agent session management.
  `skill_installer.py`      Skill installation and management.
  `workspace_manager.py`    Workspace management.

------------------------------------------------------------------------

## Requirements

Prepare the following before installation:

-   Linux environment.
-   Python 3.11 or newer.
-   pip.
-   Git.
-   Antigravity CLI.
-   Telegram Bot Token.
-   Google account for Antigravity authentication.
-   Internet connection.

The application can run in Linux environments, including Andronix,
provided the required dependencies and CLI runtime are supported.

------------------------------------------------------------------------

## Installation

### 1. Clone Repository

``` bash
git clone https://github.com/sannnproject/Agy-Telegram.git
```

### 2. Enter Project Directory

``` bash
cd Agy-Telegram
```

### 3. Create Virtual Environment

``` bash
python -m venv .venv
```

### 4. Activate Virtual Environment

``` bash
source .venv/bin/activate
```

### 5. Install Dependencies

``` bash
pip install -r requirements.txt
```

### 6. Configure Telegram Bot

Create a Telegram bot using [@BotFather](https://t.me/BotFather).

Obtain your bot token and configure the application using the
configuration format expected by the project.

Never publish your actual bot token.

### 7. Configure Authorized Users

Configure the Telegram user ID allowed to access the bot.

Restricting access is important because the bot can interact with local
files and agent operations.

### 8. Install and Authenticate Antigravity CLI

Install Antigravity CLI according to its official installation
documentation.

Verify installation:

``` bash
agy --version
```

Authenticate your Google account:

``` bash
agy acp --login
```

Follow the authentication process until the CLI confirms that the
account is logged in.

### 9. Start Application

``` bash
python main.py
```

The Telegram bot should now be available.

------------------------------------------------------------------------

## Telegram Commands

  Command     Description
  ----------- --------------------------------------------
  `/start`    Start the bot and open the main interface.
  `/help`     Display usage instructions.
  `/new`      Create a new AI Agent session.
  `/status`   Display active agent status.
  `/stop`     Stop or close the active agent.
  `/skill`    Open skill management.
  `/github`   Open GitHub integration dashboard.

------------------------------------------------------------------------

## GitHub Integration

GitHub integration allows users to access repositories through their
connected GitHub account.

### Authentication

1.  Open `/github`.
2.  Select the GitHub connection option.
3.  Submit a Personal Access Token.
4.  The application validates the token.
5.  Account information is displayed after successful authentication.

### Repository Workflow

``` text
Telegram
    |
    v
/github
    |
    v
Connect GitHub
    |
    v
Personal Access Token
    |
    v
GitHub API Validation
    |
    v
Repository Dashboard
    |
    v
Select Repository
    |
    v
Clone Repository
    |
    v
Activate AI Workspace
    |
    v
Send Instructions
```

### Token Storage

GitHub tokens are stored locally:

``` text
storage/github/tokens.json
```

This file contains sensitive credentials and must never be committed to
a public repository.

------------------------------------------------------------------------

## Skills

Skills provide additional instructions and capabilities for Antigravity
AI Agent.

A skill generally contains a `SKILL.md` file describing how the agent
should perform a particular task.

Examples of skill categories:

-   Frontend Development
-   Backend Development
-   React Development
-   Next.js Development
-   Code Review
-   Debugging
-   GitHub Workflow
-   UI/UX Development

### Skill Storage

Installed Antigravity skills are stored in:

``` text
~/.gemini/config/skills/
```

Skills installed on one machine are not automatically included when
another user clones this repository.

------------------------------------------------------------------------

## Workspace and Runtime Data

The `storage/` directory contains application runtime information.

  Path                              Description
  --------------------------------- ------------------------------------------
  `storage/agents.json`             Agent session metadata.
  `storage/acp_capabilities.json`   ACP capability information.
  `storage/model_cache.json`        Model cache data.
  `storage/skill_selections.json`   Selected skill information.
  `storage/github/`                 GitHub authentication data.
  `storage/history/`                Local history data.
  `storage/workspaces/`             User workspaces and cloned repositories.

Runtime data and personal credentials should not be committed to the
public repository.

------------------------------------------------------------------------

## Security

SANN404 AGENT interacts with local files, external APIs, Git
repositories, and AI Agent processes.

Security recommendations:

-   Keep Telegram Bot Tokens private.
-   Never publish GitHub Personal Access Tokens.
-   Never share OAuth authorization codes.
-   Restrict bot access using Telegram User IDs.
-   Use GitHub tokens with minimum required permissions.
-   Keep credentials outside public source code.
-   Do not commit personal workspace data.
-   Review agent permission requests.
-   Inspect unfamiliar repositories before using them.
-   Run the bot in an environment you control.

GitHub tokens are stored locally with filesystem permission
restrictions. They are not encrypted by the application.

------------------------------------------------------------------------

## Testing

The repository includes test files for several application components.

``` text
test_acp.py
test_client.py
test_permission_integration.py
test_permissions.py
test_sessions.py
test_workspace.py
```

Run an individual test:

``` bash
python test_acp.py
```

Or run the available tests using pytest if it is installed and
compatible with the project:

``` bash
pytest
```

------------------------------------------------------------------------

## Development Status

SANN404 AGENT is an actively developed open-source project.

Implemented components include:

-   Telegram Bot integration.
-   Antigravity CLI integration.
-   ACP communication.
-   JSON-RPC request handling.
-   Agent session management.
-   Local workspace management.
-   GitHub authentication.
-   Repository listing and search.
-   Repository cloning.
-   Workspace activation.
-   Skill management.
-   Permission handling.
-   Local JSON storage.
-   Automatic file delivery.

Additional improvements and features may be introduced in future
updates.

------------------------------------------------------------------------

## Contributing

Contributions are welcome.

If you want to contribute:

1.  Fork this repository.
2.  Create a new branch.
3.  Make your changes.
4.  Test your implementation.
5.  Submit a Pull Request.

Please maintain the existing project architecture and avoid introducing
unnecessary dependencies.

For bug reports and feature requests, use the repository's GitHub Issues
section.

------------------------------------------------------------------------

## Disclaimer

SANN404 AGENT is an independent open-source integration project.

This project is not an official Google product and is not affiliated
with, endorsed by, or sponsored by Google.

Antigravity CLI is an external dependency and must be installed and
authenticated separately.

Users are responsible for complying with the terms of service and
applicable policies of the services they use.

------------------------------------------------------------------------

## Credits

Developed and maintained by:

**SANN404 FORUM GROUP**

Building practical, modular, and extensible open-source software.

------------------------------------------------------------------------

```{=html}
<p align="center">
```
`<strong>`{=html}SANN404 AGENT`</strong>`{=html} `<br/>`{=html} Remote
AI Agent Control Through Telegram `<br/>`{=html}`<br/>`{=html}
`<sub>`{=html}POWERED BY SANN404 FORUM GROUP`</sub>`{=html}
```{=html}
</p>
```
