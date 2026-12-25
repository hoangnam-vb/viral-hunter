# Viral Hunter AI - Local Windows MVP

## Development schedule and handoff

The authoritative step-by-step delivery plan is [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md). AI assistants (ChatGPT/Claude) must read it together with [PROJECT_HANDOFF.md](PROJECT_HANDOFF.md) before modifying code. Dates are estimates, not automated tasks. Next planned phase: S1 Growth Tracker V1. Follow the non-negotiable **no unnecessary code** rule.

A transparent trend research tool for YouTube Shorts candidates and manually supplied Facebook Reels metrics. It ranks velocity, acceleration, channel-relative lift, engagement, freshness and editorial follower potential. It does NOT download or repost source footage or scrape Facebook/TikTok.

## One-click start on Windows (no manual Python or ADB setup)

**First run:** Download the repository ZIP from GitHub, extract it into your own folder (for example `Documents\\ViralHunter`), then **double-click `START_VIRAL_HUNTER.bat`**. Keep the console open while the application is running.

The launcher runs `bootstrap_windows.ps1`, which:

1. Reuses an existing `.venv` when present; otherwise downloads an official **Python 3.13.17** Windows installer, verifies its SHA-256 and Authenticode signature, then installs Python **for this application without admin permissions**.
2. Creates `.venv` and installs `requirements.txt` only when the requirements fingerprint has changed.
3. Downloads **Android SDK Platform Tools** (ADB) from Google's official HTTPS URL if not already installed.
4. Creates local `.env` from `.env.example` without overwriting any existing API key, initializes SQLite and opens the local Streamlit dashboard. Subsequent launches skip completed installation steps.

**You still need to:** provide a YouTube Data API key for live YouTube scanning. Open **Cài đặt → YouTube API** in the dashboard, paste your own key, press **Lưu key YouTube**, then **Kiểm tra YouTube**. The app opens and manages content without the key, but it cannot collect YouTube data until one is provided. To collect immediately, click **Quét YouTube ngay** in Settings after saving the key; scheduled scans remain an optional separate setup.

**On Android:** the installer provides ADB, but you must unlock and authorize USB debugging on your own phone; the actual TikTok Post action remains manual. No auto-posting, rooting or privilege escalation.

**Optional AI:** Ollama and its multi-GB models are **not** silently downloaded as part of startup. The app's existing local AI idea feature still requires Ollama to be installed separately if you want to use it. This keeps one-click startup lightweight and predictable.

**Troubleshooting:** requires Windows 10/11 (64-bit x64/ARM64), internet on first launch and permission to write to the extracted folder. If a network request or certificate/hash check fails, setup stops with a message; rerun the same launcher after fixing the problem. Do not run it from inside an unextracted ZIP. Only `START_VIRAL_HUNTER.bat` remains.

## Configure connections inside the app

YouTube, Ollama and Android settings are in **Cài đặt**. Publishing tokens go in the local .env file.


| Tab | What to configure |
|---|---|
| **YouTube API** | Save or replace your key, remove the local saved key, and explicitly test the saved key. Detailed instructions and Google Cloud links are next to the input. |
| **AI Ollama** | Save the server URL and model, then check whether the server responds and the model is installed. Local Ollama does not need an API key. |
| **Android / ADB** | Optionally set the full path to `adb.exe`; leave it empty to use automatic discovery. |
| **Facebook & TikTok** | Explains the current CSV/manual workflows. For API posting see Agent đăng video.

### Get a YouTube key

1. Open [Google Cloud Console](https://console.cloud.google.com/), sign in, and create or select a project.
2. Open **APIs & Services → Library**, find **YouTube Data API v3**, and press **Enable**.
3. Open [Credentials](https://console.cloud.google.com/apis/credentials) → **Create credentials → API key**.
4. Edit the key: under **API restrictions**, select **Restrict key → YouTube Data API v3**, then save.
5. In the app, open **Cài đặt → YouTube API**, paste the key into the password field, press **Lưu key YouTube**, then **Kiểm tra YouTube**. Saving and verifying connectivity are separate operations.

The app requests public metadata, so it needs an API key, not a Google password or OAuth client secret. For this Python desktop client, website HTTP-referrer restrictions do not match the request flow; a fixed public IP can be restricted where available. See the official [YouTube authorization guide](https://developers.google.com/youtube/data/guides/authentication) and [Google key restrictions](https://docs.cloud.google.com/api-keys/docs/add-restrictions-api-keys). The in-app guide also explains disabled APIs, invalid keys, quota and connection errors.

**Local storage:** settings are saved to the app folder's ignored `.env` file and applied to the running app. Existing `DB_PATH` and unrelated fields are preserved. This file is **not encrypted**; keep it private. The stored key is not prefilled into the UI. Leaving the input empty keeps the existing key; **Xóa key đã lưu** removes it locally and does not revoke it in Google Cloud. Connection checks run only when requested, and errors do not display the key or raw request URL.

## Automation on Windows

Open Task Scheduler -> Create Task -> Triggers -> New -> Daily, repeat every 3 hours for 1 day -> Actions -> Start a program -> select the full path of `START_VIRAL_HUNTER.bat` and set arguments to `--scan` -> Start in: enter the project folder -> Settings: do not start a new instance if already running. Use an account with local file write access. Windows must be on and connected to the internet for scheduled scans.

At 8 scans/day x 8 searches each, planned discovery is 64 `search.list` calls/day, under the default 100-calls/day search bucket as documented in December 2026. Manual extra scans, retries and other apps using the same project can increase usage. Check actual quotas in Google Cloud.

## Data acquisition

- YouTube: `search.list` with `regionCode=VN`, `relevanceLanguage=vi`, `videoDuration=short`, recent publication timestamps. Search order alternates between newest and most viewed in successive 3-hour windows. `videos.list` verifies duration <=180 seconds but **does not prove a video is a YouTube Short**, because the API does not return a definitive Short-format flag for these search results. Follow official policies; the app uses metadata and statistics only.
- Facebook Reels: import CSV containing data you obtained with permission or through a legitimate source. Get `reels_example.csv` from the dashboard. Use stable source `id`, and specify `observed_at` for repeat samples. Dates may be ISO-8601 with timezone; naive dates are interpreted as UTC+7.
- TikTok: a link to manual title search is generated; record possible matches in review fields. Absence of search results is *not* proof no matching video exists.

## Optional original creative with local AI

Install [Ollama for Windows](https://ollama.com/download/windows), run `ollama pull qwen3:4b`, and start Ollama. In **Cài đặt → AI Ollama**, keep `http://localhost:11434/api/generate` and `qwen3:4b` (or enter your own local server/model), press **Lưu Ollama**, then **Kiểm tra Ollama đã lưu**. This checks the server's model list without downloading a model or generating content. Use **Radar xu hướng → Ý tưởng mới** to generate an idea. The model receives only title, category and creator; it does NOT watch the source clip. The prompt asks it to propose a new shoot/script, not to reupload. See [Windows setup](https://docs.ollama.com/windows) and [local API authentication](https://docs.ollama.com/api/authentication).

## Metrics and score

A 0-100 experimental score uses:
- 28% view velocity (observed difference across >=2 snapshots if >=0.5 hour apart; otherwise approximation since publish)
- 16% acceleration (3 observations; otherwise neutral)
- 15% baseline lift against >=3 other videos of the same creator collected when 12-168 hours old; otherwise neutral
- 14% weighted engagement (likes + 3 x comments) / views; missing values neutral
- 12% freshness (exponential decay over 72 hours)
- 15% manually reviewed series/follower fit (1-5)

Confidence is lower with less history; sort uses score x confidence. YouTube collector deletes old public-source records and snapshots at the 30-day mark when run. Apply YouTube API aggregation and data retention policies before using in production. These weights and thresholds are adjustable experiments, not TikTok's official algorithm. Facebook views and YouTube Shorts views are defined differently; rank within a platform before interpreting across-platform differences.

## Rights and content rules

- `rights_status`: unknown, requested, licensed, owned, denied, idea_only.
- For owned or licensed media, add evidence (written grant, license terms, ownership records); verify music, people, and third-party rights too.
- `idea_only` means independent filming or creation based on the idea, not copying the source footage.
- Unknown or denied rights never authorize reuse. Modifying a copy is not the same as having reuse permission.
- YouTube API policies prohibit downloading / storing audiovisual content without explicit approval; this project does not do that.

## Tests

`python -m unittest discover -s tests -v`

## What this MVP does not implement

- Full Meta public Reels crawling, platform-wide TikTok video search, reliable cross-platform fingerprint matching, automated source media acquisition, auto-posting, TikTok account analytics connectors, or guaranteed performance.
- The TikTok Content Posting API requires approval and scope permissions; unaudited direct posts are private-only. Publishing should be added as a separate, permissioned workflow after human review.

## Documentation

YouTube API: https://developers.google.com/youtube/data
YouTube quotas: https://developers.google.com/youtube/data/determine_quota_cost
YouTube API policies: https://developers.google.com/youtube/terms/developer-policies/
TikTok posting API: https://developers.tiktok.com/docs/en/content-posting-api-overview
Facebook Page API: https://developers.facebook.com/docs/graph-api/reference/page
Meta Content Library: https://developers.facebook.com/documentation/meta-content-library

## NEW: Publish from your Android phone (Redmi Note 13 or compatible Android)

Your requirement is respected: **TikTok publishing happens in the Android TikTok app, not in a Windows browser or via the TikTok server posting API**. The PC prepares and transfers approved original/licensed MP4 videos. The actual final posting action is performed manually on the phone. No TikTok UI auto-clicking, account automation or background publishing is included.

### First-time setup (USB cable)

1. The one-click launcher downloads official [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools) into the project's `platform-tools/` folder. If using a different installation, enter the full path to `adb.exe` in **Cài đặt → Android / ADB** and save; leaving it empty restores automatic discovery.
2. On Redmi Note 13: Settings -> About phone -> Detailed info and specs -> tap OS/MIUI version multiple times until Developer options are enabled. Go to Settings -> Additional settings -> Developer options -> enable **USB debugging**. Exact labels may differ with HyperOS/MIUI version.
3. Connect the phone using a USB **data** cable. Unlock the phone and approve the **Allow USB debugging?** prompt for your trusted PC. Do not enable bootloader unlocking, rooting or security-disable options.
4. Open **Đăng qua Android → Kết nối** and click **Kiểm tra kết nối Android**. It should show your phone's actual model and serial. If you see `unauthorized`, look at the phone screen and authorize. If empty, try a known data-capable cable or a different USB port.
5. Start the dashboard and open **Đăng qua Android → Kết nối** to check the phone. In **Chuyển video**, upload an **original/authorized MP4**, enter your caption and verify rights, then click **Chuyển video sang Android**. The **Sau khi chuyển** tab explains the remaining phone steps.
6. TikTok on the Android phone -> press `+` -> Upload -> choose the video from the phone media library (`Internal storage/Movies/ViralHunter` if browsing via Files) -> review details -> **you press Post manually**. The caption is also stored beside the video as a UTF-8 `_caption.txt` for reference. Some Android devices may need time to index a newly transferred video.
7. After a successful transfer, the PC records `local_data/android_handoffs.jsonl` with state `transferred_to_phone_NOT_published`. This is NOT an attestation that TikTok has received/published anything. Update publishing status yourself after confirming the post and save its TikTok link.

### Command-line alternative

```powershell
python android_publisher.py status
python android_publisher.py stage "C:\\Videos\\my_original.mp4" --rights owned --caption "Video mới của tôi #giaitri"
python android_publisher.py open-tiktok
```

Only local MP4 files with `owned` or `licensed` rights are allowed through the handoff. A licensed video requires a license/authorization reference. The software never downloads or alters source media from YouTube or Facebook. Neither USB transfer nor running TikTok on the phone guarantees that the video will be recommended or counted as organic content.

**Notes:** USB debugging is a powerful development feature. Only authorize a trusted computer and turn it off when no longer needed. TikTok and Android may change UI and media-indexing behavior; this handoff intentionally avoids fragile UI automation and policy evasion.

The software uses the phone model reported by ADB. It has not been tested on the user's physical handset; successful logic tests do not establish Windows installer or Android device compatibility.

## Security / public repository hygiene

- Never commit `.env`, API keys, passwords, authentication tokens, personal videos, SQLite databases, scan logs, or local Android handoff history.
- `.env.example` leaves the YouTube key empty and includes connection defaults, not credentials. The launcher creates `.env` if needed; enter your key in **Cài đặt → YouTube API**. The local `.env` is unencrypted and must remain private.
- Before committing future changes, review `git status`, `git diff --cached`, and the files to be pushed. The `.gitignore` is preventive, not a guarantee for already tracked files.
- All YouTube data access is performed at runtime using your own API key. This repository does not contain an API key or credentials for any linked accounts.

## UI/UX refresh — Vietnamese dashboard

The Streamlit dashboard has six sections in the sidebar. Long screens are split into tabs so related tasks remain together:

| Screen | Tabs |
|---|---|
| **Radar xu hướng** | Bảng xếp hạng; Chi tiết & kiểm duyệt; Ý tưởng mới; Hướng dẫn |
| **Nhập Facebook Reels** | Kho video đã quét, Bổ sung Reels từ CSV; Hướng dẫn & CSV mẫu |
| **Content Queue** | Danh sách; Chi tiết & tiến độ; Thêm ý tưởng, Kho video đã quét |
| **Phân tích TikTok** | Kho video đã quét, TikTok đã đăng, Theo chủ đề, Từng video, CSV tùy chọn |
| **Đăng qua Android** | Kết nối; Chuyển video; Sau khi chuyển, Kho video đã quét |
| **Cài đặt** | YouTube API; AI Ollama; Android / ADB; Facebook & TikTok |

The visual system uses a light, high-contrast teal/navy theme. Radar keeps accent-insensitive Vietnamese search, platform, age, score, confidence and rights filters; a selectable ranking table; compact KPIs; CSV export; and a per-video editorial review form. Select a video in **Bảng xếp hạng** before opening its detail or idea tab. After saving a review the page updates automatically.

- Open the dashboard with `START_VIRAL_HUNTER.bat` on Windows after completing setup.
- `ui_helpers.py` contains testable filtering, safe-link handling and TikTok analytics validation.
- `settings_page.py` contains the settings UI and official setup guides; `app_settings.py` handles local persistence, input validation and explicit connection checks. No new dependencies or database tables are required for this update.
- `.streamlit/config.toml` defines the local visual theme (no credentials).
- The Android flow continues to require an explicit user action to publish inside TikTok on the phone.

Run `python -m unittest discover -s tests -v` to check the dashboard helper logic. These are logic tests, not screenshots or tests on a physical Android handset.

## Content Queue — from trend idea to Android publishing (MVP)

The dashboard now includes **🎬 Content Queue** between Facebook import and TikTok analytics. The existing SQLite database is upgraded automatically on startup with a `content_queue` table; running `initialize()` again is safe and keeps existing rows.

1. In **Radar xu hướng → Bảng xếp hạng**, select a candidate, open **Ý tưởng mới**, enter your **own new idea title**, and save to Content Queue. Only one queue item may reference the same source candidate. Alternatively add an independent idea from **Content Queue → Thêm ý tưởng**.
2. In **Content Queue → Danh sách**, select an item, then open **Chi tiết & tiến độ** to edit its original idea title, series/topic, and caption. Change status from **Ý tưởng** (`idea`) to **Đang sản xuất** (`production`), then **Sẵn sàng** (`ready`) when your own or licensed MP4 is prepared. This step does not download or grant rights to source footage.
3. In **Đăng qua Android**, optionally select a queue item in `ready` status. Choose your local MP4, confirm rights, and transfer it via USB/ADB. A **successful transfer** changes that queue entry to `transferred` and records the destination path. It does not post or touch TikTok's Publish button.
4. Open TikTok on **your Android phone**, upload and publish manually. Return to **Content Queue**, select **Đã đăng (tự xác nhận)** (`posted`), paste the actual HTTPS TikTok video link, and save. The system validates the TikTok link format but **does not verify that TikTok published or indexed the video**.
5. To see your progress, filter by status. The counts distinguish unpublished ideas from self-confirmed posts. Enter TikTok metrics for posted videos directly in **TikTok đã đăng**. The app stores the latest totals locally by post URL. An optional CSV temporarily replaces the report.

**Source retention:** YouTube reference rows may expire under data-retention rules. The queue keeps your independently written idea even when its source row is removed; its optional source link then disappears. Do not use a source reference as proof of reuse permission. The queue is a small extension of `core.py` and `dashboard.py`, with SQLite only; no new services, frameworks, or dependencies were added.

**Test:** `python -m unittest discover -s tests -v`. See the current PR/CI results for the test count and validation evidence; logic tests do not replace a physical Windows/Android smoke test.

## System Diagnostics V1 · 24/12/2026

Chạy **START_VIRAL_HUNTER.bat** rồi mở **🩺 Chẩn đoán hệ thống**. Chọn **Kiểm tra toàn bộ hệ thống**
hoặc chỉ thử một dịch vụ trong **Kết nối API**. Kiểm tra YouTube dùng hạn mức. Ollama chỉ liệt kê
model. Android chỉ liệt kê trạng thái thiết bị. Kho video đã quét đọc trực tiếp từ SQLite khi mở từng màn hình. Chọn video để thêm vào hàng đợi. CSV chỉ dùng cho dữ liệu bổ sung.
Kiểm tra lại sau khi sửa lỗi hoặc đổi cấu hình. Màu xanh thể hiện kết quả lần kiểm tra đã ghi nhận.

Lọc **Nhật ký hệ thống**, chọn sự kiện rồi mở **Chẩn đoán lỗi chi tiết**. Trong **Báo cáo hỗ trợ kỹ thuật**,
chọn **Chuẩn bị báo cáo** để tải TXT, JSON, CSV hoặc AI.txt. Biểu tượng sao chép trên khối mã
sao chép nội dung. Đọc lại báo cáo trước khi chia sẻ. Ứng dụng không tự gửi nhật ký.

Log tại `local_data/logs/` gồm system.log, startup.log và launcher.log dự phòng, mỗi loại khoảng
5 MiB/tệp và tối đa ba bản xoay vòng. Nếu không thể ghi, có thể chỉ thấy lỗi trên cửa sổ launcher.
Xem mục System Diagnostics V1 cuối PROJECT_HANDOFF.md để biết thay đổi, kiểm thử và giới hạn.

### 🚨 Trung tâm lỗi

Trong thanh bên, mở **Trung tâm lỗi** để tìm lỗi và cảnh báo trên toàn bộ nhật ký còn lưu,
50 sự kiện mỗi trang. Chọn **Chỉ API**, YouTube hoặc Ollama, lọc theo ngày, mức độ và từ khóa.
Chọn **Xem chi tiết sự cố** để đọc hướng dẫn, xem chuỗi lời gọi và tải JSON đã lọc.
Nút kiểm tra YouTube dùng hạn mức. Kiểm tra kết nối thành công chưa xác nhận thao tác quét
hoặc tạo ý tưởng thành công. Dùng **Tải lại nhật ký** để cập nhật danh sách.

Nếu **Quét YouTube ngay** thất bại, sao chép mã tác vụ dưới thông báo rồi tìm mã đó
trong **Trung tâm lỗi**. Chỉ chia sẻ mã lỗi, HTTP, lý do và endpoint. Không chia sẻ key.

## Phân kênh Facebook và TikTok

1. Trong Content Queue → Chi tiết & tiến độ, lưu trạng thái **Sẵn sàng**.
2. Trong **Phân kênh**, nhập hoặc chọn tên kênh và chọn MP4 thành phẩm. Kiểm tra tên trước khi lưu vì ứng dụng khóa lựa chọn ngay khi phân kênh. Có thể chọn một kênh Facebook và một kênh TikTok cho cùng video.
3. Nếu cần chuyển qua USB, chọn đúng video và kênh trong Đăng qua Android, chọn lại đúng MP4 rồi chuyển. Bạn tự kiểm tra tài khoản và đăng trên điện thoại.
4. Quay lại **Phân kênh** và xác nhận link bài đăng riêng cho từng nền tảng. Cột Facebook và TikTok cho biết kênh đã chọn và trạng thái từng bài. Trạng thái Đã đăng trong bộ lọc cũ chỉ tính TikTok.

Quy tắc áp dụng trong dashboard dùng chung một cơ sở dữ liệu SQLite. Ứng dụng đối chiếu mục hàng đợi và SHA-256 của MP4, không lưu bản video trong cơ sở dữ liệu. Đổi tên không làm thay đổi dấu nhận dạng. Tệp đã chỉnh sửa hoặc mã hóa lại ở mục khác có thể không được nhận diện. Bài TikTok cũ chỉ được khóa theo mục hàng đợi vì chưa có dấu nhận dạng tệp. Ứng dụng không kiểm soát đăng thủ công bên ngoài, công cụ dòng lệnh hoặc máy dùng cơ sở dữ liệu khác.

### Lịch sử đăng

Mở **Lịch sử đăng**, chọn TikTok hoặc Facebook Reels rồi chọn tên kênh. Dùng tên riêng cho từng tài khoản trên cùng nền tảng. Danh sách tính bài đã xác nhận bằng link hoặc qua hồ sơ Android, sắp theo thời điểm xác nhận (giờ Việt Nam). Bài cũ thiếu thông tin kênh được tách riêng. Không nhập toàn bộ lịch sử từ mạng xã hội.

## Agent đăng video

Mặc định chưa bật kênh nào. Chạy START_VIRAL_HUNTER.bat trên Windows và giữ máy thức, cửa sổ khởi động mở. Nếu chạy Streamlit riêng, chạy thêm `python posting_agent.py` trong cùng thư mục và môi trường Python. Chỉ dùng một tiến trình agent. Kiểm tra tín hiệu trong màn hình **Agent đăng video**.

1. Thêm từng ID Trang Facebook hoặc username TikTok. Đặt giờ đăng hằng ngày theo UTC+7 và từ khóa lọc tên tệp riêng cho mỗi kênh. Bật lịch sau khi xác nhận quyền. Giờ mặc định 19:30 có thể đổi. Khi lịch đã có bài, đổi giờ chỉ áp dụng cho bài kế tiếp.
2. Facebook cần Page access token trong .env, ví dụ AGENT_FACEBOOK_123 cho Page ID 123. Không chia sẻ token. TikTok dùng Android qua USB, không dùng API hoặc token. Mở khóa một máy đã bật USB debugging, xác nhận ADB, mở TikTok ở đúng @username và kiểm tra quyền riêng tư trước khi bật lịch. Không thao tác khác trên máy khi agent đang gửi. Mỗi lượt chỉ dùng tài khoản đang mở, không tự chuyển tài khoản.
3. Đặt MP4 thành phẩm sở hữu hoặc có phép vào media/approved, trực tiếp trong thư mục, tối đa 200 MB. Mỗi tên tệp nên mô tả video, ví dụ meo_con_choi_bong.mp4. Chỉ đưa tệp sẵn sàng xuất bản vào đây. Các giới hạn thời lượng và định dạng của nền tảng vẫn áp dụng. Kho Radar không phải nguồn MP4. Agent quét mỗi phút, bỏ qua tệp mới ghi dưới 60 giây. Ollama nhận tối đa 80 tên tệp khớp và từ khóa, không xem nội dung hình ảnh. Nếu lỗi, chọn theo tên. Ưu tiên kênh có ít bài tự động hoàn tất hơn.
4. Khi bật lịch TikTok, bạn cho phép agent nhấn Đăng trên máy. Agent kiểm tra Hồ sơ, chuyển MP4, kiểm tra SHA-256, mở qua Android Share và tìm các nút theo nhãn tiếng Việt hoặc Anh. Caption tự động dùng tên tệp bỏ dấu và mã công khai vh… để đối chiếu. Trễ hơn 10 phút sẽ dời sang ngày kế tiếp. Tạm dừng không thu hồi bài đã gửi.
5. Sau khi đăng, agent quay về Hồ sơ và kiểm tra mỗi phút. Chỉ ghi lịch sử khi khớp đúng @username và mã trong video. Nếu chỉ thấy lượt xem, agent thử mở tối đa ba ô video có nhãn phù hợp. Thời gian lưu là thời điểm xác minh. Link chỉ lưu khi màn hình hiển thị link chính xác. Với chuyển thủ công qua Android, giữ mã trong caption và chạy agent để tự đối chiếu.
6. Giao diện TikTok thay đổi theo máy. Nếu không thấy nhãn, không khớp hồ sơ hoặc bài chưa xuất hiện, kiểm tra trên điện thoại và xác nhận link trong Agent đăng video. Không gửi lại khi chưa kiểm tra. Các lịch TikTok trước khi đổi sang Android cần bật lại. Facebook tiếp tục dùng API.
