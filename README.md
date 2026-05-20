# Discord 24/7 Voice Self-Bot

Giữ tối đa **10 Discord account** online trong voice channel liên tục bằng `discord.py-self`.

> ⚠️ **Cảnh báo**: Self-bot vi phạm Discord ToS. Chỉ dùng cho mục đích nghiên cứu/học thuật trên tài khoản không quan trọng.

---

## Cấu trúc thư mục

```
online_keeper/
├── main.py            # Entry point, chạy asyncio.gather() 10 bot
├── selfbot.py         # Class VoiceSelfBot
├── config.json        # Cấu hình mặc định (tokens & channel_id)
├── .env.example       # Mẫu file .env cho Docker
├── Dockerfile         # Docker image
├── docker-compose.yml # Orchestration với env vars
├── requirements.txt   # Python dependencies
└── .gitignore
```

---

## Cách lấy User Token

1. Mở **Discord Web** → `F12` → tab **Console**
2. Paste đoạn sau và nhấn Enter:
```js
webpackChunkdiscord_app.push([[Math.random()],{},e=>{m=[];for(let c in e.c)m.push(e.c[c])}]);m.filter(m=>m?.exports?.default?.getToken!==void 0).map(m=>m.exports.default.getToken())
```
3. Copy token xuất hiện trong output

---

## Cách lấy Voice Channel ID

1. Discord → **Settings** → **Advanced** → bật **Developer Mode**
2. Chuột phải vào voice channel → **Copy Channel ID**

---

## Cách chạy

### A. Chạy local với `.venv` (phát triển)

```bash
# 1. Tạo virtual environment
python3 -m venv .venv

# 2. Kích hoạt venv
source .venv/bin/activate          # Linux / macOS
# .venv\Scripts\activate           # Windows

# 3. Cài dependencies
pip install -r requirements.txt

# 4. Chỉnh config.json với tokens và channel_id thực
nano config.json

# 5. Chạy
python main.py
```

---

### B. Chạy bằng Docker Compose (production)

```bash
# 1. Copy và điền token + channel ID
cp .env.example .env
nano .env

# 2. Build image
docker compose build

# 3. Chạy nền (detached)
docker compose up -d

# 4. Xem log realtime
docker compose logs -f

# 5. Dừng
docker compose down
```

#### Xem log bot.log trực tiếp trên host
```bash
tail -f bot.log
```

---

## Cấu hình `config.json`

| Trường | Mô tả |
|---|---|
| `channel_id` | ID voice channel cần join |
| `tokens` | Danh sách user token |
| `settings.startup_delay_seconds` | Độ trễ (giây) giữa các bot khi khởi động |
| `settings.reconnect_delay_seconds` | Độ trễ trước khi reconnect khi bị kick |
| `settings.status` | `online` / `idle` / `dnd` / `invisible` |
| `settings.activity_type` | `listening` / `playing` / `watching` |
| `settings.activity_name` | Tên activity hiển thị |

---

## Override bằng environment variables (Docker)

| Env Var | Mô tả |
|---|---|
| `DISCORD_CHANNEL_ID` | Override `channel_id` trong config.json |
| `DISCORD_TOKENS` | Danh sách token cách nhau bằng dấu phẩy |

---

## Tính năng

- ✅ Chạy **N account** đồng thời qua `asyncio.gather()`
- ✅ **Self-mute + self-deafen** để giảm traffic
- ✅ **Auto-reconnect** khi bị kick khỏi voice channel
- ✅ **Startup delay lệch pha** — tránh flood login đồng thời
- ✅ Log ra **stdout** và **bot.log** song song
- ✅ Override config hoàn toàn qua **env vars** (Docker friendly)
- ✅ Resource limits trong Docker Compose (`256MB RAM`, `0.5 CPU`)
- ✅ Restart policy: `unless-stopped`
