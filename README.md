# SANN AGENT | ANTIGRAVITY IN TELEGRAM 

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

---

## Overview

**SANN404 AGENT** adalah proyek Telegram AI Agent yang mengintegrasikan Antigravity CLI melalui Agent Client Protocol (ACP).

Proyek ini memungkinkan pengguna berinteraksi dengan AI coding agent secara langsung melalui Telegram. Agent dapat menerima instruksi, memahami workspace, menjalankan proses pengembangan, serta membantu mengelola repository GitHub.

SANN404 AGENT dirancang sebagai remote interface untuk Antigravity CLI, sehingga pengguna dapat mengakses kemampuan AI agent tanpa harus terus-menerus berinteraksi melalui terminal.

Proyek ini menggunakan penyimpanan lokal berbasis file JSON tanpa membutuhkan database eksternal.

## Features

### AI Agent Integration

- Integrasi Antigravity CLI melalui ACP.
- Komunikasi agent menggunakan JSON-RPC melalui STDIO.
- Membuat dan mengelola sesi agent.
- Menjalankan instruksi melalui Telegram.
- Mendukung interaksi dengan workspace proyek.
- Menerima pembaruan proses agent.
- Menangani permintaan permission dari agent.
- Mendukung pengiriman hasil pekerjaan melalui Telegram.

### Workspace Management

- Membuat workspace untuk setiap pengguna.
- Mengelola workspace agent.
- Membuka workspace repository GitHub.
- Menjalankan agent berdasarkan workspace aktif.
- Memisahkan workspace antar pengguna.

### GitHub Integration

- Menghubungkan akun GitHub menggunakan Personal Access Token.
- Menyimpan token secara lokal.
- Menampilkan informasi akun GitHub.
- Menampilkan daftar repository.
- Mendukung pencarian repository.
- Mendukung pagination daftar repository.
- Clone repository ke penyimpanan lokal.
- Membuka repository sebagai workspace AI Agent.
- Menjalankan instruksi AI langsung pada repository yang dipilih.

### Skills Management

- Melihat daftar skill yang tersedia.
- Menginstal skill dari repository GitHub.
- Mengelola skill yang telah terinstal.
- Memilih beberapa skill sekaligus.
- Menggunakan Auto Mode.
- Menghapus pilihan skill aktif.
- Mengintegrasikan konteks skill ke dalam instruksi agent.

### Telegram Interface

- Dashboard melalui perintah Telegram.
- Navigasi menggunakan inline keyboard.
- Status agent.
- Pengelolaan sesi.
- Pengelolaan permission.
- Integrasi GitHub.
- Pengelolaan skills.
- Pengiriman file hasil pekerjaan.

## Technology Stack

| Technology | Usage |
|---|---|
| Python | Core application |
| python-telegram-bot | Telegram Bot API |
| Antigravity CLI | AI coding agent |
| Agent Client Protocol (ACP) | Komunikasi dengan AI agent |
| JSON-RPC | Protocol komunikasi |
| HTTPX | HTTP client |
| Git | Repository management |
| GitHub REST API | GitHub integration |
| JSON | Local data storage |

## Architecture

SANN404 AGENT menggunakan arsitektur modular untuk memisahkan komunikasi Telegram, pengelolaan agent, integrasi GitHub, dan penyimpanan data.

Alur komunikasi utama:

1. Pengguna mengirim instruksi melalui Telegram.
2. Telegram Bot menerima pesan.
3. Handler memproses pesan dan menentukan agent aktif.
4. Session Manager menghubungkan pengguna dengan ACP Client.
5. ACP Client berkomunikasi dengan Antigravity CLI melalui STDIO.
6. Antigravity menjalankan instruksi pada workspace aktif.
7. Hasil dan pembaruan proses diteruskan kembali ke Telegram.

### Project Structure

```text
Agy-Telegram/
│
├── assets/
│
├── core/
│   ├── __init__.py
│   ├── acp_client.py
│   ├── acp_client.py.backup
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
├── test_acp.py
├── test_client.py
├── test_permission_integration.py
├── test_permissions.py
├── test_sessions.py
├── test_workspace.py
│
├── config.json
└── .gitignore
```

### Directory Description

| Directory / File | Description |
|---|---|
| `assets/` | Menyimpan aset proyek. |
| `core/` | Modul utama dan business logic aplikasi. |
| `handlers/` | Handler untuk pesan, command, dan callback Telegram. |
| `keyboards/` | Komponen inline keyboard Telegram. |
| `storage/` | Penyimpanan data lokal aplikasi. |
| `storage/github/` | Penyimpanan autentikasi GitHub secara lokal. |
| `storage/history/` | Penyimpanan data riwayat. |
| `storage/workspaces/` | Workspace dan repository pengguna. |
| `utils/` | Fungsi utilitas aplikasi. |
| `main.py` | Entry point aplikasi. |
| `config.json` | Konfigurasi aplikasi. |
| `requirements.txt` | Daftar dependensi Python. |
| `inspect_acp.py` | Utilitas inspeksi ACP. |
| `test_*.py` | File pengujian komponen aplikasi. |

## Installation

### Requirements

Pastikan lingkungan sudah memiliki:

- Python 3.10 atau lebih baru.
- Git.
- Antigravity CLI.
- Akun Google yang dapat digunakan untuk autentikasi Antigravity.
- Telegram Bot Token.
- GitHub Personal Access Token untuk fitur GitHub.

### 1. Clone Repository

```bash
git clone https://github.com/sannnproject/Agy-Telegram.git

cd Agy-Telegram
```

### 2. Create Virtual Environment

```bash
python -m venv .venv
```

Aktifkan virtual environment:

Linux:

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Antigravity CLI

Pastikan Antigravity CLI sudah terinstal dan dapat dijalankan melalui terminal.

Periksa instalasi:

```bash
agy --version
```

Pastikan perintah ACP tersedia:

```bash
agy acp --stdio
```

### 5. Authenticate Antigravity

Jalankan proses login:

```bash
agy acp --login
```

Ikuti instruksi autentikasi yang ditampilkan di terminal sampai proses login berhasil.

Pastikan akun sudah terautentikasi sebelum menjalankan bot.

### 6. Configure Application

Buka konfigurasi:

```bash
nano config.json
```

Sesuaikan konfigurasi aplikasi dengan lingkungan dan kredensial Telegram yang digunakan.

Jangan membagikan Telegram Bot Token atau kredensial autentikasi kepada orang lain.

### 7. Run Application

```bash
python main.py
```

Jika seluruh konfigurasi sudah benar, Telegram Bot akan mulai berjalan.

## Telegram Commands

Berikut daftar perintah yang tersedia:

| Command | Description |
|---|---|
| `/start` | Memulai bot dan menampilkan menu utama. |
| `/help` | Menampilkan informasi bantuan. |
| `/new` | Membuat sesi agent baru. |
| `/status` | Menampilkan status agent aktif. |
| `/stop` | Menghentikan sesi agent aktif. |
| `/github` | Membuka dashboard integrasi GitHub. |
| `/skill` | Mengelola dan memilih skills agent. |

Selain menggunakan command, pengguna dapat berinteraksi dengan agent melalui pesan Telegram biasa.

## GitHub Integration

SANN404 AGENT menyediakan integrasi GitHub agar pengguna dapat mengakses repository dan menjadikannya workspace AI Agent.

### How It Works

1. Jalankan `/github` melalui Telegram.
2. Pilih menu untuk menghubungkan akun GitHub.
3. Masukkan GitHub Personal Access Token.
4. Bot melakukan validasi token melalui GitHub API.
5. Setelah terhubung, pengguna dapat melihat daftar repository.
6. Pilih repository yang ingin digunakan.
7. Jalankan proses Clone & Open AI Agent.
8. Repository akan di-clone ke workspace lokal.
9. Agent dapat menerima instruksi berdasarkan repository tersebut.

### Personal Access Token

Integrasi GitHub menggunakan Personal Access Token untuk mengakses GitHub API dan melakukan proses clone repository.

Pastikan token memiliki permission yang sesuai dengan aktivitas yang ingin dilakukan.

Token disimpan secara lokal dan tidak seharusnya dimasukkan ke repository publik.

**Security Notice:** Jangan pernah membagikan Personal Access Token kepada pihak lain. Gunakan token dengan hak akses minimum yang diperlukan.

## Skills Management

SANN404 AGENT mendukung sistem skills untuk memperluas kemampuan dan konteks AI Agent.

Skills dapat diinstal dari repository GitHub yang menyediakan file `SKILL.md`.

### Available Capabilities

- Melihat skills yang tersedia.
- Menginstal skills.
- Memilih skills untuk sesi agent.
- Mengaktifkan beberapa skills sekaligus.
- Menggunakan Auto Mode.
- Menghapus pilihan skills aktif.

Skill yang dipilih akan ditambahkan ke konteks instruksi sebelum dikirimkan kepada AI Agent.

Lokasi instalasi skills mengikuti direktori konfigurasi skills Antigravity pada lingkungan pengguna.

## Local Storage

SANN404 AGENT menggunakan penyimpanan lokal berbasis file JSON.

Tidak diperlukan database eksternal seperti PostgreSQL, MySQL, atau MongoDB.

Data aplikasi disimpan di dalam direktori `storage/`.

Beberapa data yang dikelola secara lokal meliputi:

- Informasi sesi agent.
- Konfigurasi kemampuan ACP.
- Cache model.
- Pilihan skills.
- Informasi autentikasi GitHub.
- Workspace repository.
- Data riwayat.

Penyimpanan lokal membuat aplikasi dapat berjalan tanpa ketergantungan pada layanan database eksternal.

**Important:** Data autentikasi, workspace, dan riwayat pengguna merupakan data runtime. Jangan memasukkan data pribadi atau kredensial ke dalam repository publik.

## Security

Keamanan merupakan bagian penting dari penggunaan SANN404 AGENT.

Beberapa hal yang perlu diperhatikan:

- Jangan membagikan Telegram Bot Token.
- Jangan membagikan GitHub Personal Access Token.
- Jangan mengunggah file konfigurasi yang berisi kredensial.
- Jangan mengunggah data autentikasi dari direktori storage.
- Batasi permission token GitHub sesuai kebutuhan.
- Gunakan repository dan workspace yang memang memiliki izin akses.
- Periksa perintah yang dijalankan agent sebelum memberikan persetujuan.
- Hindari memberikan akses terhadap direktori sensitif yang tidak diperlukan.

Data token GitHub disimpan secara lokal dengan pembatasan permission file pada sistem yang mendukungnya.

Namun, penyimpanan lokal bukan berarti token terenkripsi. Keamanan tetap bergantung pada keamanan perangkat dan lingkungan tempat aplikasi dijalankan.

## Testing

Proyek menyediakan beberapa file pengujian untuk membantu memeriksa komponen aplikasi.

Daftar pengujian:

```text
test_acp.py
test_client.py
test_permission_integration.py
test_permissions.py
test_sessions.py
test_workspace.py
```

Jalankan pengujian menggunakan:

```bash
python -m unittest discover
```

Untuk memeriksa sintaks file Python:

```bash
python -m compileall core handlers keyboards utils
```

## Development Status

SANN404 AGENT masih dalam tahap pengembangan.

Fitur yang telah dikembangkan mencakup:

- Integrasi Telegram Bot.
- Integrasi Antigravity CLI melalui ACP.
- Manajemen sesi agent.
- Workspace management.
- Permission handling.
- GitHub authentication.
- GitHub repository browsing.
- Repository cloning.
- Skills management.
- Local JSON storage.

Pengembangan selanjutnya dapat mencakup peningkatan stabilitas ACP, pengelolaan repository, pengalaman pengguna, serta penambahan kemampuan agent.

## Contributing

Kontribusi terbuka untuk pengembangan SANN404 AGENT.

Jika ingin berkontribusi:

1. Fork repository ini.
2. Buat branch baru.
3. Lakukan perubahan sesuai kebutuhan.
4. Pastikan perubahan tidak merusak fitur yang sudah tersedia.
5. Jalankan pengujian.
6. Kirim Pull Request dengan deskripsi perubahan yang jelas.

Repository:

https://github.com/sannnproject/Agy-Telegram

Untuk melaporkan bug atau memberikan saran pengembangan, silakan gunakan GitHub Issues.

## Disclaimer

SANN404 AGENT merupakan proyek independen dan bukan produk resmi Google, Antigravity, Telegram, maupun GitHub.

Antigravity CLI, Telegram Bot API, dan GitHub API merupakan layanan pihak ketiga yang memiliki ketentuan penggunaan masing-masing.

Pengguna bertanggung jawab atas penggunaan kredensial, permission, repository, workspace, dan perintah yang dijalankan melalui AI Agent.

Pastikan penggunaan proyek tetap mengikuti ketentuan layanan masing-masing platform.

## Credits

**Created and developed by SANN404 FORUM GROUP.**

Project Repository:

https://github.com/sannnproject/Agy-Telegram

<p align="center">
  <strong>SANN404 AGENT</strong><br>
  AI Coding Agent. Telegram Interface. Local Control.
</p>

<p align="center">
  POWERED BY SANN404 FORUM GROUP
</p>
