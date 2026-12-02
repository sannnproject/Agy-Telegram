# SANN404 AGENT

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Rust](https://img.shields.io/badge/Rust-Edition%202021-E06D3B?style=flat-square&logo=rust&logoColor=white)](https://www.rust-lang.org/)
[![Telegram Bot](https://img.shields.io/badge/python--telegram--bot-22.8-26A5E4?style=flat-square&logo=telegram&logoColor=white)](https://github.com/python-telegram-bot/python-telegram-bot)
[![Tokio](https://img.shields.io/badge/Tokio-Async%20Runtime-000000?style=flat-square&logo=rust&logoColor=white)](https://tokio.rs/)
[![Shell](https://img.shields.io/badge/Shell-POSIX%20%2F%20Bash-4EAA25?style=flat-square&logo=gnu-bash&logoColor=white)](#build-dan-instalasi)
[![Architecture](https://img.shields.io/badge/Architecture-Hybrid%20Python%20%2B%20Rust-1F2937?style=flat-square)](#arsitektur-sistem)
[![Open Source](https://img.shields.io/badge/Open%20Source-SANN404%20FORUM%20GROUP-3FB984?style=flat-square)](#)

**SANN404 AGENT** adalah sistem kontrol berbasis Telegram untuk menjalankan dan memantau **Antigravity Headless CLI** (`agy`) secara jarak jauh di dalam workspace terisolasi. Proyek ini menggabungkan antarmuka dan orkestrasi asinkron berbahasa **Python 3** dengan binary eksekutor berkinerja tinggi berbahasa **Rust (`sann404-agent-core`)** yang berkomunikasi melalui protokol **JSON / NDJSON** lewat `stdin` dan `stdout`.

---

## Daftar Isi

- [Pembaruan Terbaru](#pembaruan-terbaru)
- [Bahasa Pemrograman dan Teknologi](#bahasa-pemrograman-dan-teknologi)
- [Arsitektur Sistem](#arsitektur-sistem)
- [Fitur Utama dan Logika Implementasi](#fitur-utama-dan-logika-implementasi)
- [Struktur Repositori](#struktur-repositori)
- [Prasyarat](#prasyarat)
- [Build dan Instalasi](#build-dan-instalasi)
- [Konfigurasi](#konfigurasi)
- [Daftar Perintah Telegram](#daftar-perintah-telegram)
- [Pengujian](#pengujian)
- [Catatan Keamanan](#catatan-keamanan)

---

## Pembaruan Terbaru

Berdasarkan commit terbaru pada repositori (`c73ba0b` hingga `fe69ce4`), sistem telah berevolusi dari protokol ACP (*Agent Client Protocol*) ke arsitektur **Antigravity Headless + Rust Core**:

1. **Penambahan Binary Eksekutor Rust (`rust/agent-core/src/main.rs`):**
   - Menyediakan binary native `sann404-agent-core` berbasis **Tokio** dan **Serde** untuk menerima payload JSON melalui `stdin`, memvalidasi direktori workspace dengan `canonicalize()`, menjalankan proses `agy -p --output-format stream-json`, dan meneruskan event secara real-time dalam format NDJSON ke `stdout`.
2. **Penggantian Client Python ke `AgentClient` (`core/agent_client.py`):**
   - Menggantikan komunikasi ACP lama dengan subprocess manager asinkron yang terhubung langsung ke `bin/sann404-agent-core` (atau path kustom lewat `SANN404_CORE`).
   - Mendukung pelacakan aktivitas granular (`init`, `step_update` untuk `tool`, `agent_response`, `checkpoint`, `user_input`, hingga `result` dan `error`).
3. **Otomatisasi Build Rilis Rust (`scripts/build.sh`):**
   - Menambahkan skrip Bash dengan `set -euo pipefail` untuk mengompilasi binary release via `cargo build --release` dan memasangnya langsung ke `bin/sann404-agent-core` dengan izin `755`.
4. **Penghentian Mode Permission Interaktif ACP (`handlers/permissions.py`):**
   - Callback `perm|` kini mengembalikan pemberitahuan bahwa permission ACP sudah tidak digunakan karena eksekusi telah beralih ke **Headless mode**.
5. **Integrasi `SessionManager` dengan Engine Headless (`core/session_manager.py`):**
   - Setiap sesi aktif dicatat dengan `"engine": "antigravity-headless"`, mendukung pemulihan otomatis saat startup melalui `restore_agents()`, serta isolasi repository per user lewat `open_workspace()`.

---

## Bahasa Pemrograman dan Teknologi

| Bahasa / Format | Cakupan | Dependensi / Tooling Utama | Peran dalam Sistem |
| :--- | :--- | :--- | :--- |
| **Python 3** | 27 file `.py` (4.968 baris) | `python-telegram-bot==22.8`, `httpx==0.28.1`, `anyio==4.16.0`, `asyncio` | Bot Telegram, manajemen sesi & workspace, autentikasi & API GitHub, Skill Manager, formatter HTML, dan auto file delivery |
| **Rust (Edition 2021)** | `rust/agent-core/` (`main.rs`, `Cargo.toml`, `Cargo.lock`) | `tokio` (`features = ["full"]`), `serde` (`derive`), `serde_json` | Binary `sann404-agent-core` untuk eksekusi headless CLI, parsing NDJSON real-time, pembacaan `stderr` terpisah, dan timeout guard |
| **POSIX Shell / Bash** | `scripts/build.sh` & skrip dinamis di `core/git_manager.py` | `bash`, `sh`, `cargo`, `git` | Kompilasi rilis binary Rust ke `bin/` serta autentikasi `GIT_ASKPASS` sementara tanpa menanam token ke URL |
| **JSON & Markdown** | `storage/*.json`, `SKILL.md` | JSON atomik, YAML frontmatter | Persistensi state agent (`agents.json`), cache model (`model_cache.json`), preferensi skill (`skill_selections.json`), token GitHub (`tokens.json`), dan definisi skill modular |

---

## Arsitektur Sistem

Seluruh instruksi mengalir melewati empat lapisan terisolasi dengan kontrol lock per pengguna dan batas waktu berlapis (*defense-in-depth timeout*).

```mermaid
flowchart TD
    U[Telegram User] -->|Command / Chat| BOT[main.py - python-telegram-bot 22.8]
    BOT -->|Whitelist & Routing| HD[handlers/*]
    HD -->|Per-user asyncio.Lock & Skill Context| SM[core/session_manager.py]
    SM -->|Kelola Sesi & Workspace| AC[core/agent_client.py]
    AC -->|stdin: JSON Request| RC[bin/sann404-agent-core - Rust Tokio]
    RC -->|Spawn Subprocess| CLI[agy -p --output-format stream-json]
    CLI -->|NDJSON Events| RC
    RC -->|stdout: init / step_update / result / error| AC
    AC -->|on_update Callback| HD
    HD -->|Live Spinner + HTML + File Delivery| U
```

### Kontrak Komunikasi Python <-> Rust Core (`stdin` / `stdout`)

**Input (`stdin` dari `core/agent_client.py` ke `sann404-agent-core`):**

```json
{
  "prompt": "Instruksi pengguna (termasuk konteks skill jika aktif)",
  "workspace": "/path/to/storage/workspaces/<user_id>",
  "conversation_id": "opsional-id-sesi-sebelumnya",
  "agy_path": "/path/atau/nama-binary/agy",
  "timeout_seconds": 900
}
```

**Output (`stdout` NDJSON dari `sann404-agent-core` ke `core/agent_client.py`):**

- `{"event": "init", "conversation_id": "..."}` — Menginisialisasi/menyimpan ID sesi agar instruksi berikutnya melanjutkan konteks yang sama (`--conversation <id>`).
- `{"event": "step_update", "data": {...}}` — Mengalirkan progres `tool` (`state`, `step_index`, `tool_info`), `agent_response` (`text_delta`), `checkpoint`, atau `user_input`.
- `{"event": "result", "result": {"status": "SUCCESS", "conversation_id": "...", "response": "..."}}` — Mengirim hasil final eksekusi.
- `{"event": "error", "error": "..."}` — Melaporkan kegagalan validasi `stdin`, workspace tidak valid, error CLI, atau timeout.

**Mekanisme Timeout Guard Berlapis:**
1. Antigravity CLI menerima argumen `--print-timeout <timeout_seconds>s` (default `900s`).
2. Rust Core membungkus pembacaan proses CLI dengan `tokio::time::timeout(timeout_seconds + 15s)`.
3. Python `AgentClient` membungkus komunikasi proses dengan `asyncio.wait_for(..., timeout=timeout_seconds + 30s)` dan melakukan `kill()` jika melewati batas.

---

## Fitur Utama dan Logika Implementasi

### 1. Live Activity Dashboard dan Streaming Respons (`handlers/chat.py`, `core/agent_client.py`)
- **Concurrency Guard Per User:** `CHAT_LOCKS` (`asyncio.Lock` per `user_id`) mencegah dua instruksi berjalan paralel pada sesi yang sama.
- **Live Spinner Dashboard:** `loading_animation()` memperbarui pesan status setiap `0.8` detik menggunakan `SPINNER_FRAMES` melalui `safe_edit()` (aman terhadap error Telegram `Message is not modified`).
- **Pelacakan Tool Granular:** `_handle_tool_step()` mencocokkan event tool berdasarkan `step_index` maupun status `running`, mengekstrak parameter penting (`CommandLine`, `AbsolutePath`, `file_path`, `directory`, `url`, `query`), menyimpan hingga `12` entri di `activity_log`, dan menampilkan `4` aktivitas terbaru ke dashboard Telegram (dibatasi `3900` karakter).
- **Streaming Teks Parsial:** Chunk `agent_message_chunk` di-buffer ke `response_buffer` dan dikirim sebagai preview tiap interval minimal `1.0` detik.
- **Konversi Markdown ke HTML & Pemecahan Pesan:** `markdown_to_html()` mengonversi blok kode (`<pre>`), inline code (`<code>`), tebal (`<b>`), miring (`<i>`), heading, dan daftar poin ke format HTML Telegram. Jika gagal karena tag HTML tidak valid, sistem otomatis melakukan fallback ke teks biasa. Pesan panjang dipecah dengan `split_text(limit=3500)`.
- **Auto Follow-Up Guard:** Apabila agent selesai mengeksekusi tool namun tidak mengembalikan teks laporan (`answer` kosong), `chat_message()` otomatis mengirim prompt lanjutan agar agent menyusun laporan akhir tanpa mengulang eksekusi tool atau mengubah file lagi.

### 2. Integrasi GitHub Aman (`handlers/github.py`, `core/github_auth.py`, `core/github_client.py`, `core/git_manager.py`)
- **Private Chat Only:** Seluruh interaksi `/github` dan callback `gh:` ditolak di grup dan hanya diizinkan pada private chat Telegram.
- **Manajemen Token PAT Classic (`ghp_`):**
  - Saat user mengirim token, pesan asli langsung dihapus dari riwayat chat menggunakan `message.delete()`.
  - Token diverifikasi ke GitHub API (`GET /user`) melalui `GitHubClient` (`httpx.AsyncClient`, API version `2022-11-28`, timeout `30s`) sebelum disimpan.
  - Token disimpan ke `storage/github/tokens.json` lewat penulisan file sementara dengan `os.open(..., 0o600)` dan `os.chmod(0o600)` pada direktori `0o700`.
- **Daftar & Pencarian Repository:** Mendukung paginasi `10` repo per halaman (`GET /user/repos` dengan `visibility=all`, afiliasi owner/collaborator/org member) serta pencarian via `GET /search/repositories`.
- **Clone Aman via `GIT_ASKPASS` Ephemeral:**
  - `GitManager.clone_repository()` membuat skrip shell sementara `.askpass_<user_id>.sh` (`chmod 0700`) yang membaca token dari variabel environment `SANN404_GITHUB_TOKEN` (dengan username `x-access-token`) dan menyetel `GIT_TERMINAL_PROMPT=0`.
  - Token tidak pernah disisipkan ke URL remote (`https://github.com/<owner>/<repo>.git`), dan file `.askpass` selalu dihapus di blok `finally` setelah clone selesai atau gagal (timeout `900s`).
  - Jika clone gagal, direktori tujuan yang setengah terbentuk dibersihkan otomatis.

### 3. Isolasi Workspace dan Persistensi Sesi (`core/session_manager.py`, `core/workspace_manager.py`)
- **Workspace Per User & Per Repo:**
  - Workspace default: `storage/workspaces/<user_id>/`
  - Workspace repository: `storage/workspaces/<user_id>/repositories/<owner>__<repo>/`
- **Validasi Path Ketat:**
  - `GitManager.get_repository_path()` memvalidasi nama `owner` dan `repository` dengan regex `^[A-Za-z0-9_.-]+$`, menolak `.` dan `..`, serta memastikan hasil `resolve()` berada di dalam direktori user (`is_relative_to()`).
  - `SessionManager.open_workspace()` memverifikasi `is_relative_to(allowed_root)` dan keberadaan direktori `.git` sebelum mengaktifkan agent pada repository tersebut.
  - `WorkspaceManager` menegakkan `is_relative_to()` pada seluruh operasi baca/tulis/daftar file dan menolak `symbolic link` pada operasi tulis dan hapus.
- **Persistensi & Pemulihan Atomik:** State agent disimpan ke `storage/agents.json` menggunakan pola tulis `.tmp` lalu `replace()`. Saat bot dijalankan ulang, `post_init()` memanggil `SessionManager.restore_agents()` untuk menghidupkan kembali seluruh sesi berstatus `active`.

### 4. Skill Manager Modular dan Installer GitHub (`handlers/skills.py`, `core/skill_installer.py`)
- **Pemilihan Skill (`/skill`):**
  - **AUTO Mode:** Menyisipkan blok instruksi `[SANN404 SKILL MODE: AUTO]` agar agent memilih skill global yang relevan secara otomatis dari `~/.gemini/config/skills/`.
  - **MANUAL Mode:** Menampilkan daftar skill terinstal dengan paginasi `8` item per halaman (`PAGE_SIZE = 8`). Saat aktif, konten `SKILL.md` disisipkan ke prompt dalam blok `[SANN404 ACTIVE SKILLS]` dengan batas `40.000` karakter per skill (`MAX_SKILL_CHARS`) dan `80.000` karakter total (`MAX_TOTAL_CHARS`). Preferensi disimpan per user di `storage/skill_selections.json`.
- **Auto-Install Skill via Chat:**
  - Jika pesan user memuat tautan `https://github.com/...` dan kata kunci instalasi (`skill`, `skills`, `install`, `pasang`, `tambahkan`, `tambah skill`), `chat_message()` otomatis mengarahkan ke `handle_skill_install()`.
  - `SkillInstaller.parse_github_url()` mendukung URL repositori root maupun URL folder spesifik (`/tree/<branch>/<subpath>`).
  - Melakukan shallow clone (`git clone --depth 1`, timeout `180s`) ke direktori sementara, mencari `SKILL.md` hingga kedalaman `MAX_DEPTH = 6` (mengabaikan `.git`, `node_modules`, `dist`, `build`, `__pycache__`, `.next`).
  - **Validasi Ketat:** Menolak symlink pada folder maupun file di dalam skill, mewajibkan YAML frontmatter `name` (`^[a-z0-9-]+$`, maks `64` karakter) dan `description`, membatasi ukuran `SKILL.md` maksimal `1 MB`, jumlah file maksimal `300` (`MAX_FILES`), serta ukuran total direktori skill maksimal `20 MB` (`MAX_SIZE`), sebelum memindahkannya secara atomik ke `~/.gemini/config/skills/<name>`.

### 5. Auto File Delivery (`handlers/chat.py`)
- Setelah agent selesai merespons, `send_generated_files()` memindai:
  1. Tautan `file://...` dan path absolut di dalam teks jawaban agent (`extract_file_paths()`).
  2. File `.zip` di dalam workspace yang dibuat atau dimodifikasi sejak tugas dimulai (`mtime >= started_at - 2s`), dengan mengabaikan direktori `.git`, `node_modules`, `.venv`, `__pycache__`, `.next`, dan `.cache`.
- Seluruh kandidat file diverifikasi menggunakan `resolve(strict=True)` dan `relative_to(workspace)` agar file di luar workspace tidak pernah terkirim.
- Pengiriman dibatasi maksimal `5` file per sesi dan maksimal ukuran `49 MB` per file sesuai batas Bot API Telegram.

### 6. Kontrol Akses dan Whitelist (`main.py`, `handlers/start.py`)
- Seluruh command handler, callback query handler (`perm|`, `sk:`, `gh:`, `new_agent`, `agent_status`, `stop_agent`), serta message handler (`github_message` pada `group=-1` dan `chat_message`) memeriksa `user.id in config["authorized_users"]`.

---

## Struktur Repositori

```text
.
├── main.py                              # Entrypoint bot Telegram, registrasi command & handler
├── requirements.txt                     # Dependensi Python (python-telegram-bot, httpx, anyio)
├── .gitignore                           # Mengabaikan .venv, config.json, storage/, bin/, target/
├── scripts/
│   └── build.sh                         # Skrip build cargo release -> bin/sann404-agent-core
├── rust/
│   └── agent-core/
│       ├── Cargo.toml                   # Manifest Rust 2021 (tokio, serde, serde_json)
│       ├── Cargo.lock                   # Lockfile dependensi Rust
│       └── src/
│           └── main.rs                  # Eksekutor Antigravity Headless CLI & streamer NDJSON
├── core/
│   ├── agent_client.py                  # Wrapper async Python ke binary Rust Core
│   ├── session_manager.py               # Manajemen sesi, persistensi agents.json, restore_agents
│   ├── workspace_manager.py             # Operasi file workspace terisolasi + anti-symlink
│   ├── git_manager.py                   # Validasi repo & git clone aman via GIT_ASKPASS
│   ├── github_auth.py                   # Penyimpanan lokal PAT Classic (chmod 0600)
│   ├── github_client.py                 # Client REST API GitHub asinkron berbasis httpx
│   ├── skill_installer.py               # Parser URL, validasi ketat, & installer SKILL.md
│   ├── model_manager.py                 # Cache metadata model (utilitas pendukung / legacy ACP)
│   ├── permission_manager.py            # Manajemen approval future (legacy ACP)
│   ├── acp_client.py                    # Client ACP lama (legacy, digantikan AgentClient)
│   └── acp_client.py.backup             # Arsip cadangan client ACP lama
├── handlers/
│   ├── start.py                         # /start, /new, /status, /stop & helper authorized()
│   ├── chat.py                          # Pemrosesan chat, spinner live, HTML, auto-followup, file delivery
│   ├── github.py                        # Dashboard /github, callback gh:*, & input handler group=-1
│   ├── skills.py                        # Manager /skill (AUTO/MANUAL) & builder konteks prompt
│   └── permissions.py                   # Penangan callback perm| (menandakan ACP nonaktif)
├── keyboards/
│   └── main_menu.py                     # Inline keyboard utama (New Agent, Agent Status, Stop Agent)
├── storage/
│   ├── acp_capabilities.json            # Cache kapabilitas ACP (legacy)
│   ├── model_cache.json                 # Cache daftar model
│   └── skill_selections.json            # Preferensi mode & skill terpilih per user
├── inspect_acp.py                       # Utilitas inspeksi ACP lama
├── test_acp.py                          # Uji coba ACP lama
├── test_client.py                       # Uji coba koneksi ACPClient
├── test_permission_integration.py       # Uji coba integrasi PermissionManager
├── test_permissions.py                  # Uji coba unit PermissionManager
├── test_sessions.py                     # Uji coba SessionManager
└── test_workspace.py                    # Uji coba WorkspaceManager & proteksi path traversal
```

---

## Prasyarat

- **Python** `3.10` atau lebih baru
- **Rust & Cargo** (`rustc` dan `cargo`, Edition 2021)
- **Git** CLI terpasang di `PATH`
- **Antigravity CLI (`agy`)** terpasang dan terautentikasi di sistem host
- **Token Bot Telegram** dari `@BotFather` dan daftar Telegram User ID yang diizinkan

---

## Build dan Instalasi

1. **Clone repositori dan masuk ke direktori proyek:**

```bash
git clone https://github.com/sanigantengbet-source/agent-rust.git
cd agent-rust
```

2. **Buat virtual environment dan pasang dependensi Python:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. **Kompilasi Rust Core Binary:**

```bash
chmod +x scripts/build.sh
./scripts/build.sh
```

Perintah di atas akan menjalankan `cargo build --release` pada `rust/agent-core` dan menyalin binary ke `bin/sann404-agent-core` dengan izin eksekusi `755`.

---

## Konfigurasi

File `config.json` di root proyek diabaikan oleh `.gitignore`. Buat file `config.json` dengan struktur berikut sebelum menjalankan bot:

```json
{
  "bot_token": "MASUKKAN_TOKEN_BOT_TELEGRAM_DI_SINI",
  "authorized_users": [
    123456789
  ]
}
```

| Kunci / Env Variable | Wajib | Default | Keterangan |
| :--- | :--- | :--- | :--- |
| `config.json -> bot_token` | Ya | - | Token bot Telegram dari `@BotFather` (aplikasi menolak jalan jika masih bernilai placeholder) |
| `config.json -> authorized_users` | Ya | - | Array berisi integer Telegram User ID yang berhak mengakses bot |
| `SANN404_CORE` (env) | Tidak | `bin/sann404-agent-core` | Override path binary `sann404-agent-core` yang dijalankan oleh `AgentClient` |
| `AGY_BIN` (env) | Tidak | `agy` | Override nama atau path lengkap executable Antigravity CLI |

### Menjalankan Bot

```bash
source .venv/bin/activate
python3 main.py
```

Saat inisialisasi berhasil, log terminal akan menampilkan:

```text
[OK] Session Manager initialized
[OK] Headless Agent Core ready
[OK] Skill Manager initialized
[OK] GitHub Manager initialized
[OK] Telegram commands registered
[OK] SANN404 AGENT started
```

---

## Daftar Perintah Telegram

| Perintah | Deskripsi | Catatan |
| :--- | :--- | :--- |
| `/start` | Menampilkan dashboard utama dan inline keyboard kontrol | Memerlukan user ID di `authorized_users` |
| `/new` | Membuat atau me-reset agent baru pada workspace isolasi user | Menutup client lama jika masih aktif |
| `/github` | Membuka dashboard GitHub, login PAT, daftar/cari repo, dan clone | Hanya dapat digunakan di private chat |
| `/skill` | Membuka Skill Manager (`AUTO MODE` / `MANUAL` dengan paginasi) | Membaca skill dari `~/.gemini/config/skills` |
| `/status` | Menampilkan status agent, ID sesi, model, dan path workspace | Menampilkan pesan bila belum ada agent aktif |
| `/stop` | Menghentikan proses agent aktif dan menandai status `stopped` | Tidak menghapus file di dalam workspace |
| `/help` | Menampilkan daftar perintah yang tersedia | - |

Selain slash command di atas:
- Mengirim **pesan teks biasa** akan langsung diteruskan ke agent aktif (atau otomatis memicu instalasi skill bila berisi link GitHub dan kata kunci instalasi skill).

---

## Pengujian

Repositori menyediakan skrip pengujian mandiri di root proyek:

| Skrip | Fokus Pengujian | Catatan |
| :--- | :--- | :--- |
| `test_workspace.py` | Pembuatan direktori, baca/tulis file, dan penolakan path traversal (`../../config.json`) | Berjalan lokal tanpa koneksi Telegram |
| `test_permissions.py` | Simulasi approval/timeout `PermissionManager` | Menguji modul permission legacy ACP |
| `test_sessions.py` | Pembuatan dan listing sesi pada `SessionManager` | Memanggil `SessionManager()` (memerlukan `bot` argumen bila disesuaikan dengan signature terbaru `SessionManager(bot)`) |
| `test_client.py` / `test_acp.py` / `test_permission_integration.py` | Pengujian alur `ACPClient` | Untuk verifikasi modul ACP legacy |

Jalankan pengujian workspace yang berdiri sendiri dengan:

```bash
python3 test_workspace.py
```

---

## Catatan Keamanan

- **Jangan pernah membagikan `config.json` atau isi `storage/github/tokens.json`** ke repositori publik.
- Pastikan direktori `~/.gemini/config/skills` tidak berisi symbolic link dari sumber tidak tepercaya; `SkillInstaller` secara default menolak seluruh folder/file yang mengandung symlink.
- Pastikan bot dijalankan di lingkungan dengan hak akses sistem yang sesuai dengan tingkat kepercayaan pengguna di dalam `authorized_users`, karena Antigravity Headless CLI mengeksekusi perintah langsung di dalam direktori workspace yang ditugaskan.
