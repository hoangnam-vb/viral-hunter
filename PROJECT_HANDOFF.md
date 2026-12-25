# VIRAL HUNTER AI — TÀI LIỆU BÀN GIAO DỰ ÁN CHO AI / LẬP TRÌNH VIÊN

> **Phạm vi tài liệu.** Các mốc bên dưới phản ánh phiên bản tại thời điểm lập kế hoạch và bàn giao. Từ bản [8c3f98a](https://github.com/hoangnam-vb/viral-hunter/commit/8c3f98a), phần mềm đã có kho video dùng chung, phân kênh, lịch sử riêng từng kênh và chế độ đăng theo lịch. Xem [hướng dẫn hiện hành](README.md) để phân biệt đăng thủ công và tự động. Luồng TikTok tự động chưa được kiểm thử trên điện thoại thật.


**Phiên bản tài liệu:** cập nhật 24/12/2026 (giờ Việt Nam, UTC+7)
**Repository chính:** https://github.com/hoangnam-vb/viral-hunter  
**Nhánh phát hành:** main  
**Mốc main làm nền cho cập nhật cài đặt/tab:** commit `dc76d46e9c989714c0e788e75e45fe14ebb256a7`; bằng chứng PR/kiểm thử của thay đổi tiếp theo ghi trong DEVELOPMENT_ROADMAP.md.
**Nền tảng:** Windows 10/11 + Python 3.11–3.13 + Streamlit + SQLite + điện thoại Android kết nối USB/ADB.  
**Mục tiêu:** Tài liệu tự chứa để bàn giao cho ChatGPT, Claude, Claude Code, các AI lập trình khác hoặc người bảo trì mới.

> **BẮT BUỘC:** Đọc toàn bộ tài liệu này và mã nguồn hiện tại trước khi sửa. Tài liệu mô tả **trạng thái đã xác minh vào ngày ghi ở trên**, không phải lời khẳng định rằng mọi tính năng tương lai đã hoàn tất. Khi tài liệu khác mã nguồn trong nhánh main, phải kiểm tra mã nguồn, thử nghiệm và cập nhật tài liệu. Không đoán chức năng.

---

## 0. Chỉ thị ngắn gọn cho AI mới nhận dự án

Bạn là kỹ sư bảo trì và phát triển **Viral Hunter AI**. Chủ dự án muốn phần mềm phát hiện video YouTube Shorts / Facebook Reels đang tăng trưởng nhanh tại Việt Nam, hỗ trợ xây kênh TikTok tăng follower. Máy tính xử lý dữ liệu, chấm điểm, chuẩn bị nội dung; **việc đăng TikTok thực hiện bằng ứng dụng TikTok trên điện thoại Android của chủ dự án**. Trong MVP hiện tại thao tác cuối cùng **do người dùng nhấn trên điện thoại**, phần mềm không tự đăng.

**Quy tắc tối cao: KHÔNG CODE THỪA Ở BẤT KỲ CHỖ NÀO.**

- Chỉ viết đủ mã để giải quyết yêu cầu đã được xác nhận; không triển khai tính năng “biết đâu cần”.
- Trước khi tạo hàm, lớp, file, package hay dependency mới: tìm xem code hiện tại đã xử lý được chưa; ưu tiên sửa và tái sử dụng.
- Không copy/paste cùng logic vào nhiều file; nhưng cũng **không trừu tượng hóa quá sớm** thành framework, repository pattern, service layer hay hệ thống plugin phức tạp.
- Không để code chết, biến không dùng, import thừa, TODO vô chủ, nhánh giả, mock trá hình tính năng thực, nút giao diện không hoạt động.
- Không viết lại toàn bộ chương trình khi yêu cầu chỉ thay đổi một phần; giữ tính tương thích với database, CSV, các file .bat và Android.
- Tách logic có thể kiểm thử ra khỏi giao diện khi thật sự cần; hàm ngắn, tên rõ, luồng một chiều, lỗi rõ nguyên nhân. Chỉ thêm comment cho **lý do** không hiển nhiên, tránh comment nhắc lại câu lệnh.
- Không hardcode khóa API, mật khẩu, dữ liệu riêng tư; không ghi nội dung media có bản quyền trái phép vào repository.
- Không tuyên bố “đã đăng TikTok”, “đã đối chiếu toàn TikTok” hoặc “video chắc chắn viral” nếu chưa có bằng chứng.
- Luôn kiểm thử phù hợp; sửa nhỏ thì test đúng chỗ; sửa luồng cốt lõi thì chạy toàn bộ test. Tạo PR và xác nhận CI trước khi merge main.
- Mỗi thay đổi phải trả lời được: **(1) phục vụ yêu cầu nào; (2) sửa file nào; (3) có thể xóa bớt gì; (4) test nào chứng minh; (5) có đổi hành vi hiện tại không**.

## 1. Mục đích kinh doanh và nguyên tắc sản phẩm

1. **Phát hiện xu hướng sớm:** tìm các video có tốc độ tăng view đáng chú ý, không chỉ những video đã có hàng triệu view.
2. **Đánh giá tín hiệu:** điểm viral, độ tin cậy, độ mới, tương tác, khả năng làm nội dung thành chuỗi kéo follower.
3. **Lưu và kiểm duyệt:** người dùng đánh dấu quyền sử dụng, mức độ trùng nội dung TikTok, ghi chú và chủ đề.
4. **Khuyến nghị sản xuất nội dung gốc:** nghiên cứu chủ đề và tạo video của chính mình hoặc dùng tư liệu đã có quyền.
5. **Xuất bản bằng Android:** máy tính chuyển MP4 được phép sử dụng sang điện thoại của chủ dự án, mở TikTok; chủ dự án kiểm tra và nhấn Đăng.
6. **Đo kết quả:** chỉ số quan trọng là **follower mới / 1.000 lượt xem**, không phải view đơn thuần.

**Phạm vi nội dung:** tổng hợp viral tại Việt Nam (hài hước, thú cưng, sự thật thú vị, mẹo vặt, ẩm thực, thử thách, khám phá, chuyện cảm động). Chủ đề có thể thay đổi từ danh sách truy vấn YouTube.

**Quyết định không được tự ý đảo ngược:** công cụ nghiên cứu xu hướng **không phải** hệ thống tải video YouTube/Facebook để đăng lại hàng loạt. Quyền sở hữu footage, hình ảnh, lời thoại, nhạc và quyền sử dụng thương mại phải được xác minh độc lập.

## 2. Những gì đã có / chưa có (đừng hứa sai)

| Thành phần | Tình trạng tại phiên bản đối chiếu | Nơi xem |
|---|---|---|
| Quét YouTube qua API chính thức | Có mã nguồn; cần API key thật và mạng khi chạy | youtube_collector.py |
| Lưu video, nhiều mốc thống kê, review | Có SQLite | core.py |
| Tính viral score và confidence | Có thuật toán minh bạch, heuristic | scoring.py |
| UI dashboard tiếng Việt | Streamlit 6 màn hình, chia tab theo công việc | dashboard.py, ui_helpers.py |
| Cài đặt kết nối trong phần mềm | YouTube key; URL/model Ollama; đường dẫn ADB; hướng dẫn chính thức và kiểm tra kết nối | settings_page.py, app_settings.py |
| Facebook Reels | **Nhập CSV được phép**, chưa có quét toàn Facebook | import_reels.py |
| Kiểm tra trùng TikTok | Nút tìm kiếm và **ghi thủ công** kết quả; chưa có so khớp toàn nền tảng | dashboard.py, core.py |
| AI tạo ý tưởng | Tùy chọn Ollama cục bộ, chỉ đọc metadata | ai_ideas.py |
| Phân tích follower | Nhập CSV TikTok từ dữ liệu kênh do người dùng quản lý | ui_helpers.py |
| Android | Nhận diện thiết bị, chuyển MP4 + caption qua ADB, mở TikTok | android_publisher.py |
| Đăng TikTok tự động | **CHƯA CÓ**; người dùng tự nhấn Đăng trên điện thoại | — |
| Máy Redmi Note 13 thực tế | Chưa có bằng chứng thử nghiệm trực tiếp thiết bị chủ dự án | cần test vật lý |
| CI | GitHub Actions kiểm thử + compile | .github/workflows/tests.yml |
| Test hiện có | Bộ unittest và kiểm thử giao diện tương ứng; xem kết quả thực tế của PR/CI hiện hành | tests/, DEVELOPMENT_ROADMAP.md |
| Đánh giá UI trực quan trên Windows | Chưa xác nhận bằng thử nghiệm màn hình thực tế | cần smoke test |

**Chú ý:** Có thể tên điện thoại người dùng viết là “real mi note 13”; phần mềm không mặc định tên model, đọc model thực tế bằng ADB. Không cam kết tương thích cho đến khi cắm và test.

## 3. Kiến trúc thật đang sử dụng

~~~text
YouTube API ----------> youtube_collector.py -----+
                                                   |
Facebook CSV ---------> import_reels.py -----------+--> core.py / SQLite
                                                   |       videos, snapshots
                                                   v
                                              scoring.py
                                                   |
                                              ui_helpers.py
                                                   |
                                              dashboard.py
                                                   |-- Radar + editorial review
                                                   |-- Facebook CSV import
                                                   |-- TikTok follower analytics CSV
                                                   |-- Android USB handoff
                                                   |
                          ai_ideas.py <-------------+--> Ollama (optional)
                          android_publisher.py <----+--> ADB -> Android / TikTok app
~~~

**Nguyên tắc:** Đây là ứng dụng cục bộ đơn giản, **không có backend web riêng**, Celery, Redis, Docker, Kubernetes, vector DB hay microservices. Không thêm những công nghệ đó chỉ vì sở thích kỹ thuật. Dùng SQLite trước; chỉ cân nhắc nâng cấp khi có số liệu chứng minh nhu cầu.

**Luồng điển hình:** Windows Task Scheduler gọi run_scan.bat → YouTube API trả metadata/statistics → lưu videos/snapshots → Dashboard đọc SQLite và chấm điểm → người dùng duyệt → AI đề xuất ý tưởng gốc tùy chọn → người dùng có MP4 hợp lệ → ADB đẩy MP4 lên Android → người dùng tự đăng TikTok → nhập CSV thống kê để đo follower.

## 4. Bản đồ mã nguồn: mở file nào khi cần sửa cái gì

| File | Trách nhiệm duy nhất / nơi chỉnh sửa |
|---|---|
| **dashboard.py** | Điều hướng 6 màn hình, các tab Radar/Facebook/Content Queue/TikTok/Android và lời gọi trang Cài đặt. |
| **settings_page.py** | Form cấu hình YouTube/Ollama/ADB, trạng thái và nút kiểm tra; hướng dẫn lấy key/cài dịch vụ bằng liên kết chính thức. |
| **app_settings.py** | Đọc/lưu cấu hình cục bộ, xác minh đầu vào, kiểm tra YouTube/Ollama theo yêu cầu; không ghi key vào thông báo lỗi. |
| **ui_helpers.py** | Các hàm thuần lọc, chuyển dữ liệu hiển thị, tổng hợp KPI, kiểm tra URL và báo cáo hiệu suất. |
| **core.py** | Kết nối SQLite, tạo bảng, chuẩn hóa thời gian, upsert video, lưu snapshot, cập nhật kiểm duyệt. |
| **youtube_collector.py** | Danh sách từ khóa, gọi API YouTube, khám phá video, cập nhật thống kê, dọn dữ liệu cũ. |
| **import_reels.py** | Xác minh cấu trúc và nhập CSV Facebook được phép sử dụng. |
| **scoring.py** | Tính điểm viral, confidence, delta view, gia tốc, so sánh kênh. |
| **ai_ideas.py** | Prompt và lệnh gọi Ollama để đề xuất kịch bản TikTok gốc, chỉ dựa metadata. |
| **android_publisher.py** | ADB, nhận diện điện thoại, xác minh quyền, đẩy MP4/caption, mở ứng dụng TikTok, ghi log transfer. |
| **.streamlit/config.toml** | Bảng màu Streamlit, giới hạn upload. |
| **.env.example** | Tên biến cấu hình mẫu, **không** có khóa thật. |
| **requirements.txt** | 4 phụ thuộc Python trực tiếp. Không thêm package chỉ để dùng một tiện ích có thể viết bằng stdlib. |
| **START_VIRAL_HUNTER.bat**, **bootstrap_windows.ps1** | Điểm vào một nút; chuẩn bị Python/phụ thuộc/ADB, tạo .env nếu thiếu và chạy Streamlit. |
| **setup_windows.bat** | Launcher tương thích, chuyển tiếp đến START_VIRAL_HUNTER.bat. |
| **run_scan.bat** | Chạy thu thập cả khám phá/cập nhật, ghi lỗi vào scan.log. |
| **run_dashboard.bat** | Launcher tương thích, chuyển tiếp đến điểm vào một nút. |
| **check_android.bat** | Kiểm tra thiết bị Android kết nối qua ADB. |
| **.gitignore** | Chặn bí mật, database, video, log, file cá nhân, build artifacts khỏi Git. |
| **.github/workflows/tests.yml** | CI Python 3.11/3.13: dependencies, unittest, compileall; kiểm tra cú pháp PowerShell bằng pwsh trên Ubuntu. |
| **tests/test_mvp.py** | Đơn vị: ISO-8601 duration, nhập FB, tăng trưởng + quyền. |
| **tests/test_android_publisher.py** | Đơn vị: trạng thái ADB, quyền dùng media, chuyển bằng ADB mock. |
| **tests/test_ui_helpers.py** | Đơn vị: lọc không dấu, bảng hiển thị, URL an toàn, chỉ số follower, CSV lỗi. |
| **tests/test_app_settings.py** | Lưu cấu hình, bảo toàn trường cũ, kiểm tra kết nối có mock, không lộ key trong thông báo. |
| **tests/test_dashboard.py** | Streamlit AppTest: điều hướng, lưu/xóa key, áp dụng Ollama và thao tác Radar → Content Queue. |
| **README.md** | Hướng dẫn cơ bản đã có; file này là **bản bàn giao chi tiết**. |

**Quy tắc vị trí code:** sửa thuật toán ở scoring.py; không chép công thức sang dashboard.py. Sửa kiểm tra CSV TikTok ở ui_helpers.py; không viết lại trong dashboard.py. Sửa cơ sở dữ liệu ở core.py; không tạo sqlite connection ở từng trang. Sửa ADB ở android_publisher.py; không gọi subprocess ADB thẳng từ Streamlit.

## 5. Database và mô hình dữ liệu

**Công nghệ:** SQLite, mặc định nằm ở **viral_hunter.db** tại thư mục dự án; có thể đổi qua **DB_PATH** trong .env. Hàm connect() bật foreign_keys và busy_timeout; initialize() tạo bảng/index theo kiểu IF NOT EXISTS.

### 5.1 Bảng videos

- **id** INTEGER PRIMARY KEY — khóa nội bộ.
- **platform** TEXT — chỉ nhận youtube hoặc facebook.
- **external_id** TEXT — ID tại nền tảng nguồn; unique cùng platform.
- **url**, **title** — link gốc và tên video.
- **channel_id**, **channel_title** — ID và tên người đăng.
- **published_at** — thời điểm công bố chuẩn UTC ISO-8601.
- **duration_seconds** — độ dài nếu API có.
- **format_label** — nhãn định dạng (ví dụ short_candidate_unverified, reel_manual).
- **discovered_at** — thời điểm hệ thống lần đầu lưu.
- **rights_status** — trạng thái quyền (xem mục 9).
- **rights_evidence** — bằng chứng/quyền sử dụng; dữ liệu có thể nhạy cảm, chỉ lưu cục bộ.
- **tiktok_status**, **tiktok_match_url** — tình trạng đối chiếu.
- **follow_fit** INTEGER 1..5 — đánh giá tiềm năng làm series kéo follow.
- **topic**, **notes** — chủ đề/ghi chú biên tập.
- **UNIQUE(platform, external_id)** — chống nhập lặp cùng video.

### 5.2 Bảng snapshots

- **id** INTEGER PRIMARY KEY.
- **video_id** INTEGER FK → videos.id; ON DELETE CASCADE.
- **observed_at** — thời điểm lấy mẫu (UTC ISO-8601).
- **views** INTEGER >=0.
- **likes**, **comments**, **shares** — INTEGER, nullable.
- **UNIQUE(video_id, observed_at)** — cùng mốc quan sát sẽ ghi đè mẫu tương ứng.

**Index:** snapshots(video_id, observed_at); videos(published_at).

**Các hàm core:** utc_now(), normalize_time(), connect(), initialize(), upsert_video(), add_snapshot(), update_review(). Thời gian thiếu timezone được hiểu theo UTC+7; khi lưu chuẩn hóa UTC.

**Đặc biệt:** quyền sử dụng và đánh dấu TikTok là dữ liệu do con người kiểm chứng; **không tự suy ra quyền hợp lệ từ số lượt xem**. Đã lưu trạng thái duyệt không đồng nghĩa giấy phép thực tế bao phủ mọi tài sản của video.

**Khi thay đổi schema:** tuyệt đối không xóa database người dùng. Viết migration tối thiểu, tương thích dữ liệu cũ; backup trước khi migration; bổ sung test tạo database cũ rồi nâng cấp. Không thêm cột trùng nghĩa hay bảng mới nếu dùng được bảng hiện tại.

## 6. Thu thập YouTube — chi tiết

**File:** youtube_collector.py.

- **QUERIES:** 8 chuỗi tiếng Việt về hài hước, thú cưng, chuyện lạ, mẹo vặt, ẩm thực, thử thách, khám phá, cảm động. Đổi chủ đề ở đúng danh sách này, không viết thêm collector.
- **discover():** mỗi lượt tìm dùng YouTube search.list, lọc regionCode=VN, relevanceLanguage=vi, publishedAfter trong 72 giờ, videoDuration=short, maxResults=50; luân phiên order=date/viewCount theo chu kỳ 3 giờ.
- **fetch_videos():** gọi videos.list theo các nhóm tối đa 50 ID để lấy snippet, statistics, duration. Chỉ giữ ứng viên 1–180 giây; **không khẳng định tất cả là Shorts thực sự**.
- **refresh_statistics():** thử videos:batchGetStats, nếu không hỗ trợ thì fallback videos.list. Theo dõi tối đa 500 video YouTube mới trong 7 ngày gần đây mỗi lượt.
- **run():** mode both | discover | refresh, max_terms tối đa 8; lưu thống kê theo các snapshot.
- **main():** đọc YOUTUBE_API_KEY, gọi run(), dọn snapshot YouTube quá 30 ngày và record quá thời hạn dự án đang thiết lập. Luôn xem lại chính sách dữ liệu của YouTube khi vận hành.

**Lệnh CLI mẫu:**

~~~powershell
.venv\Scripts\python.exe youtube_collector.py --mode both --max-terms 8
.venv\Scripts\python.exe youtube_collector.py --mode refresh --max-terms 0
~~~

**Quan trọng:** Không tải video nguồn, không dùng cookie của tài khoản người khác, không dùng công cụ scrape để né giới hạn API. regionCode=VN chỉ là tham số truy vấn, **không chứng minh** khán giả video chủ yếu ở Việt Nam.

**Lỗi thường gặp:** key thiếu/sai, API chưa bật, giới hạn quota, không có video phù hợp, mạng ngắt. Xem **scan.log**. API và quota có thể thay đổi; kiểm tra tài liệu YouTube chính thức trước khi tối ưu collector.

## 7. Facebook Reels — nhập CSV được cấp quyền

**File:** import_reels.py, UI tại **reels_page()**.

CSV UTF-8 (tương thích UTF-8 BOM) có các cột:

~~~csv
id,url,title,creator,published_at,views,likes,comments,shares,observed_at,topic
example_001,https://www.facebook.com/reel/123456789,Video mau,Trang mau,2026-12-23T08:00:00+07:00,12000,210,15,30,2026-12-23T12:00:00+07:00,humor
~~~

- **Bắt buộc:** id, url, title, creator, published_at, views.
- URL phải dùng https thuộc facebook.com (bao gồm subdomain) hoặc fb.watch.
- Nên có **observed_at** thật để nhiều lần nhập cùng id tạo được chuỗi tăng trưởng. Nếu bỏ trống, hệ thống dùng thời gian nhập.
- Lượt xem tương tác là dữ liệu do nguồn hợp lệ cung cấp; không tự khẳng định cùng định nghĩa với YouTube.
- Hàm import_rows(db, records) trả (số mẫu thành công, danh sách lỗi từng dòng). Không dừng toàn bộ import vì một hàng lỗi.

**Không có API quét Reels công khai toàn nền tảng trong MVP**; đừng tự tuyên bố đã có.

## 8. Điểm viral: công thức thật trong scoring.py

**compute_cards(db, max_age_h=168, now=None)** trả các card đã sắp xếp theo score × confidence rồi theo score.

Trọng số (tổng = 1):

| Tín hiệu | Trọng số | Diễn giải |
|---|---:|---|
| Velocity | 0.28 | view/giờ; log1p, chuẩn hóa qua ngưỡng 20.000 view/giờ |
| Acceleration | 0.16 | thay đổi tốc độ qua 3 lần quan sát, mặc định trung tính 0.5 |
| Channel lift | 0.15 | so với trung vị tối thiểu 3 video khác cùng kênh và cùng nền tảng, mặc định 0.5 |
| Engagement | 0.14 | (likes + 3 × comments) / views, chuẩn hóa theo 0.08; không có dữ liệu → 0.5 |
| Freshness | 0.12 | exp(-tuổi video theo giờ / 72) |
| Follow fit | 0.15 | đánh giá thủ công 1..5, chuẩn hóa (follow_fit-1)/4 |

~~~text
score = 100 * (
  0.28*velocity + 0.16*acceleration + 0.15*lift
  + 0.14*engagement + 0.12*freshness + 0.15*follow_fit
)
~~~

**Tốc độ đo thực:** nếu có >=2 snapshot cách nhau >=0,5 giờ, view/giờ = max(0, views_mới - views_cũ)/số giờ. Nếu chưa đủ mẫu, dùng tổng view/tuổi video làm **ước tính kể từ khi đăng**, không gọi là tăng trưởng đo được. Gia tốc cần >=3 snapshot với khoảng cách phù hợp.

**Confidence:** khởi điểm 0.30, cộng 0.24 nếu đã đo delta, +0.14 khi có 3 mẫu đủ điều kiện, +0.12 khi có baseline kênh, +0.12 khi có likes/comments, +0.08 khi có thời lượng; tối đa 1.0.

**Đừng đổi trọng số tùy ý.** Nếu muốn hiệu chỉnh, phải trình bày lý do, ảnh hưởng đến dữ liệu cũ và thêm test. Điểm này là heuristic nội bộ, không phải thuật toán TikTok chính thức. Không nên xếp hạng hai nền tảng như thể số view tương đương nhau.

## 9. Kiểm duyệt quyền, trùng TikTok và an toàn pháp lý

**Quyền sử dụng (rights_status):**

| Giá trị lưu | Ý nghĩa |
|---|---|
| unknown | Chưa xác minh |
| requested | Đã xin phép, chưa có xác nhận đầy đủ |
| licensed | Có giấy phép sử dụng đã kiểm tra |
| owned | Nội dung do chủ dự án sở hữu |
| denied | Không được phép |
| idea_only | Chỉ nghiên cứu ý tưởng, tự sản xuất bản độc lập |

**Tình trạng đối chiếu TikTok (tiktok_status):**

| Giá trị | Ý nghĩa |
|---|---|
| not_checked | Chưa kiểm tra |
| no_match_found | Trong phạm vi tra cứu chưa tìm thấy — **không** đồng nghĩa chưa ai đăng |
| possible_match | Có dấu hiệu giống |
| match_found | Đã phát hiện bản tương tự/trùng |

core.update_review() chỉ chấp nhận enum hợp lệ, follow_fit trong 1..5 và yêu cầu **rights_evidence không trống** cho owned/ licensed. Android.validate_publish_rights() chỉ cho **owned** hoặc **licensed**; licensed đòi evidence. Cần tiếp tục kiểm tra nhạc và quyền của bên thứ ba, không vì database ghi approved mà tự động coi mọi quyền đã hợp lệ.

**Bất biến:** không mở chức năng tải lại video nguồn hoặc đăng hàng loạt khi chưa có cơ sở pháp lý/chính sách; không dùng mẹo lật video, xóa watermark, chỉnh tốc độ để “né phát hiện”.

## 10. Giao diện UI/UX — hướng dẫn từng màn hình

**Công nghệ:** Streamlit, sáu trang trong sidebar: Radar xu hướng, Nhập Facebook Reels, Content Queue, Phân tích TikTok, Đăng qua Android và Cài đặt. Các màn hình dài được chia tab; không có frontend React hoặc REST backend riêng.

### 10.1 Radar xu hướng — radar_page(db)

- Hero giới thiệu mục tiêu; bộ lọc **từ khóa không dấu**, thời gian đăng 24/72/168 giờ, nền tảng, điểm tối thiểu 0/45/65/80, độ tin cậy, tình trạng quyền.
- 4 KPI: số video phù hợp, số video >=65 điểm, số video có đo tăng trưởng, số video cần xác minh quyền.
- Bảng dữ liệu xếp hạng từ candidate_rows(); có chọn một hàng, hiển thị số view, điểm, mẫu đo, URL nguồn.
- Chi tiết video: mở YouTube/Facebook qua URL đã kiểm tra, mở tìm kiếm tiêu đề TikTok; nếu Ollama có sẵn có nút tạo **ý tưởng mới**.
- Form kiểm duyệt: rights_status, rights_evidence, follow_fit, tiktok_status, tiktok_match_url, topic, notes; nhấn lưu gọi core.update_review() rồi st.rerun().
- Tải CSV xếp hạng đang hiển thị, không bịa hoặc thêm dữ liệu.
- Các tab: **Bảng xếp hạng**, **Chi tiết & kiểm duyệt**, **Ý tưởng mới**, **Hướng dẫn**. Chọn video ở Bảng xếp hạng trước; các tab chi tiết và ý tưởng dùng cùng video đang chọn.

### 10.2 Nhập Facebook — reels_page(db)

Tab **Nhập CSV** chứa uploader và kết quả nhập; tab **Hướng dẫn & CSV mẫu** chứa hướng dẫn và mẫu tải về. Báo số hàng thành công và tối đa 12 lỗi ví dụ. Facebook hiện không cần key vì chỉ nhập CSV, không tự quét nền tảng.

### 10.3 Hiệu quả TikTok — performance_page()

Nhập CSV thật của kênh do người dùng quản lý, mẫu:
~~~csv
video_url,topic,views,new_follows,profile_visits
https://www.tiktok.com/@example/video/123,thu_cung,10000,42,230
~~~

ui_helpers.performance_report() kiểm tra đủ cột và giá trị số không âm. Tính:
~~~text
follows_per_1000_views = 1000 * new_follows / views
~~~
Với views=0, kết quả hiển thị 0 để tránh chia 0; không diễn giải là tỷ lệ thật. Báo theo từng video, gộp theo topic và tổng KPI; có biểu đồ. CSV hiện chỉ tồn tại trong phiên làm việc Streamlit, không lưu vào SQLite.

Các tab: **Nhập CSV & hướng dẫn**, **Theo chủ đề**, **Từng video**. Chưa tích hợp API tài khoản TikTok; không yêu cầu token TikTok.

### 10.4 Xuất qua Android — android_page()

Ba tab: **Kết nối**, **Chuyển video**, **Sau khi chuyển**. Nút kiểm tra điện thoại nằm ở tab Kết nối; tab Chuyển video chứa lựa chọn queue, MP4, caption và quyền. ADB chỉ được gọi khi người dùng yêu cầu kiểm tra/chuyển/mở TikTok. Tab cuối giải thích bước tự đăng và ghi nhận URL. Không tự nhấn Post; đường dẫn ADB tùy chọn nằm tại **Cài đặt → Android / ADB**.

### 10.5 Content Queue — queue_page(db)

Ba tab: **Danh sách**, **Chi tiết & tiến độ**, **Thêm ý tưởng**. Chọn mục trong Danh sách để sửa ở tab Chi tiết & tiến độ; khi chưa có mục vẫn tạo được ý tưởng độc lập ở tab Thêm ý tưởng. Chi tiết schema và chuyển trạng thái tại mục 24.

### 10.6 Cài đặt — render_settings_page()

- **YouTube API:** nhập key qua ô ẩn ký tự, lưu/thay key, xóa key trên máy, kiểm tra key đã lưu bằng yêu cầu API thật khi người dùng bấm nút. Có hướng dẫn từng bước lấy key Google Cloud và liên kết chính thức. Lưu key chưa chứng minh kết nối thành công.
- **AI Ollama:** lưu URL `/api/generate` và tên model; kiểm tra `/api/tags` để xác nhận máy chủ và model. Ollama local không cần API key; không tự tải model hay tạo nội dung khi kiểm tra.
- **Android / ADB:** lưu đường dẫn đầy đủ tới adb.exe, hoặc để trống để tự tìm. Có hướng dẫn kết nối USB; không cần API key.
- **Facebook & TikTok:** giải thích luồng CSV/thủ công hiện có; không tạo ô token cho API chưa tích hợp. Chưa tích hợp nhà cung cấp AI cloud.

`app_settings.save_settings()` chỉ thay những trường được yêu cầu, bảo toàn `DB_PATH` và các trường riêng khác; ghi tệp tạm rồi thay `.env` và cập nhật cấu hình đang chạy khi lưu thành công. `.env` bị Git bỏ qua nhưng **không được mã hóa**. Key đã lưu không được điền lại vào input; bỏ trống giữ key cũ, nút xóa chỉ xóa trên máy, không thu hồi tại Google. Thông báo lỗi kết nối không xuất key, URL truy vấn hoặc nguyên văn phản hồi dịch vụ. Không cần chỉnh `.env` thủ công để cấu hình các kết nối này.

### 10.7 File UI liên quan

- **dashboard.py:** điều phối Streamlit; hero(), safe_source_button(), năm hàm trang, sidebar và lời gọi trang Cài đặt.
- **settings_page.py**, **app_settings.py:** giao diện/hướng dẫn và logic cài đặt kết nối.
- **ui_helpers.py:** normalized_search(), filter_candidates(), candidate_rows(), summary_counts(), validated_link(), performance_report().
- **.streamlit/config.toml:** nền sáng, primaryColor #0C8177, background #F7FAFC, maxUploadSize=200 (MB).

**Quy tắc thiết kế:** ưu tiên Streamlit native widget; CSS hiện tại là tĩnh, không chèn title/note/URL không tin cậy vào HTML. Không thêm CSS tùy biến vô tội vạ. Giữ tiếng Việt dễ đọc, thông báo trạng thái rõ ràng, thao tác chính nổi bật, các nút phải thực hiện hành động thực.

## 11. Chuyển MP4 sang Android — KHÔNG phải đăng tự động

**File:** android_publisher.py. Điện thoại đã từng được mô tả là Redmi Note 13; phần mềm dùng model thực tế trả từ ADB.

### Quy trình hiện tại

1. ADB tìm thiết bị qua **adb devices -l**; nếu có nhiều máy phải chỉ định serial.
2. Đọc tên thiết bị bằng **getprop ro.product.model**.
3. validate_publish_rights() xác nhận owned hoặc licensed; licensed bắt buộc evidence.
4. stage_video(): chỉ cho MP4 có tồn tại, không rỗng, không quá **1 GB**, caption <=4.000 ký tự.
5. Tạo tên tệp dạng **VH_YYYYMMDD_HHMMSS_HASH8.mp4**, chuyển qua adb push vào **/sdcard/Movies/ViralHunter/**.
6. Ghi tệp caption UTF-8 riêng cạnh video, hậu tố **_caption.txt**.
7. Thử thông báo Android Media Scanner theo best-effort (tùy ROM).
8. Ghi lịch sử chuyển vào **local_data/android_handoffs.jsonl** với state **transferred_to_phone_NOT_published**; KHÔNG phải xác nhận đã đăng.
9. open_tiktok_on_phone() tìm package TikTok phổ biến và chỉ **mở ứng dụng**, không nhập caption/nhấn Đăng.

**Rất quan trọng:** Streamlit cấu hình giới hạn upload 200 MB; CLI stage_video chấp nhận tối đa 1 GB. Đây là hai giới hạn khác nhau, không phải cùng một ngưỡng. Không tăng upload tùy ý nếu chưa thử RAM và độ ổn định.

**CLI:**
~~~powershell
.venv\Scripts\python.exe android_publisher.py status
.venv\Scripts\python.exe android_publisher.py stage "C:\Videos\video-cua-toi.mp4" --rights owned --caption "Video moi #giaitri"
.venv\Scripts\python.exe android_publisher.py open-tiktok
~~~

**Nếu được cấp phép:**
~~~powershell
.venv\Scripts\python.exe android_publisher.py stage "C:\Videos\video-duoc-cap-phep.mp4" --rights licensed --evidence "tham-chieu-giay-phep" --caption "Noi dung moi"
~~~

**Giới hạn thực tế:** ADB giúp chuyển file và mở app; **không có** bước đăng TikTok bằng API, macro click, Accessibility Service, Appium hoặc UIAutomator. Không tuyên bố đã đăng nếu chỉ stage thành công.

**Bảo mật Android:** chỉ cho máy tính tin cậy quyền USB debugging; nên tắt sau khi không dùng. Không root, không unlock bootloader, không né cơ chế bảo vệ TikTok.

## 12. Cài từ đầu trên Windows

### 12.1 Chuẩn bị

- Windows 10/11 64-bit (x64/ARM64), Internet lần cài đầu và thư mục giải nén có quyền ghi.
- Điểm vào một nút tự chuẩn bị Python/phụ thuộc/Android Platform Tools; không cần cài chúng thủ công.
- Có thể tải ZIP GitHub; Git cho Windows chỉ cần nếu dùng lệnh clone/pull.
- YouTube Data API v3 key do chính bạn tạo, nhập ở **Cài đặt → YouTube API**; hướng dẫn bật API/lấy key nằm trong phần mềm.
- Nếu cần AI cục bộ: Ollama + model Qwen3 4B; đây là **tùy chọn**.

### 12.2 Lấy dự án về

~~~powershell
git clone https://github.com/hoangnam-vb/viral-hunter.git
cd viral-hunter
git status
~~~

Nhánh chuẩn là **main**. Đừng chép API key vào README hay gửi key cho AI. GitHub hiện là repository **công khai**, mọi file commit có thể được đọc bởi người khác.

### 12.3 Cài môi trường và cấu hình kết nối

1. Giải nén dự án, nhấp đúp **START_VIRAL_HUNTER.bat**, giữ cửa sổ console mở. Chi tiết bootstrap ở mục 26.
2. Trong sidebar chọn **Cài đặt → YouTube API**, làm theo hướng dẫn Google Cloud, nhập key rồi **Lưu key YouTube → Kiểm tra YouTube**.
3. Nếu dùng AI, mở tab **AI Ollama**, lưu URL/model sau khi cài Ollama và tải model (mục 13).
4. Nếu dùng ADB từ vị trí khác, mở tab **Android / ADB** và lưu đường dẫn; thông thường để trống.

Không chỉnh tệp thủ công cho các thiết lập này. `.env.example` có key rỗng và giá trị mặc định; launcher tạo `.env` khi chưa có, không ghi đè key cũ. `.env` nằm trên máy, không mã hóa và không được commit. **Đã lưu** khác với **kiểm tra kết nối thành công**.

### 12.4 Chạy thu thập và giao diện

- Sau khi lưu/kiểm tra YouTube key trong Cài đặt, chạy **run_scan.bat** lần đầu; xem **scan.log** để biết kết quả và lỗi.
- Chạy lại sau >=30 phút để có 2 mốc đủ điều kiện tối thiểu; khuyến nghị chu kỳ 3 giờ.
- Chạy **run_dashboard.bat** và mở **http://127.0.0.1:8501** trên chính máy.
- Nếu chưa có kết quả Radar: kiểm tra thời gian lọc, điểm lọc, **Cài đặt → YouTube API** và scan.log.

### 12.5 Tự động theo lịch

Windows **Task Scheduler** → Create Task → Trigger lặp mỗi 3 giờ → Action chạy đường dẫn tuyệt đối tới run_scan.bat → trường “Start in” là thư mục dự án → không khởi chạy phiên mới khi phiên cũ còn chạy. Máy phải bật và có Internet.

**Quota:** 8 lượt × 8 search query = kế hoạch 64 search calls/ngày; không được xem đây là quota được bảo đảm vĩnh viễn. Kiểm tra định mức và endpoint thực tế ở Google Cloud trước khi mở rộng.

### 12.6 Kiểm tra điện thoại Android

- Launcher đã chuẩn bị Android Platform Tools từ nguồn chính thức: https://developer.android.com/tools/releases/platform-tools. Đổi đường dẫn ở **Cài đặt → Android / ADB** nếu cần.
- Bật Developer options và USB debugging trên điện thoại, kết nối bằng cáp hỗ trợ dữ liệu, chấp nhận khóa RSA của máy tính được tin cậy.
- Chạy **check_android.bat**. Nếu thấy trạng thái unauthorized, kiểm tra màn hình điện thoại.
- Nếu dùng nhiều thiết bị, CLI cho phép **--serial**.
- Trong Dashboard mở mục Android → chọn MP4 bạn có quyền → caption → xác nhận quyền → chuyển video → trên TikTok điện thoại chọn Upload và tự nhấn Đăng.

## 13. AI cục bộ: Ollama

**File:** ai_ideas.py. Hàm **suggest_original_idea(video)** gửi tiêu đề, chủ đề và tên kênh nguồn đến Ollama ở địa chỉ cấu hình. Prompt yêu cầu 1 ý tưởng **nguyên bản** bằng tiếng Việt, hook 2 giây, outline 30 giây, CTA follow series và checklist cảnh quay hợp pháp.

**Không có AI đọc hình ảnh/video nguồn**, không có tải file nguồn, không có kiểm tra bản quyền tự động. Khi Ollama tắt, chỉ tính năng gợi ý ý tưởng bị lỗi; Radar và DB vẫn phải hoạt động.

~~~powershell
ollama pull qwen3:4b
ollama serve
~~~

Nếu Ollama đã chạy dạng dịch vụ, không mở thêm tiến trình serve. Đổi model/URL tại **Cài đặt → AI Ollama**, lưu rồi bấm **Kiểm tra Ollama đã lưu**. Ollama local không cần API key; kiểm tra chỉ đọc danh sách model, không tải model hoặc tạo nội dung. Hướng dẫn chính thức: https://docs.ollama.com/windows và https://docs.ollama.com/api/authentication.

## 14. Quy trình GitHub để phát triển an toàn

**Mỗi nhiệm vụ** phải bắt đầu bằng việc đọc main hiện hành và tài liệu bàn giao này. Không phát triển dựa vào một bản ZIP hoặc code được AI nhớ từ lần trước.

~~~powershell
git checkout main
git pull --ff-only origin main
git status
git switch -c feat/ten-thay-doi-ngan
~~~

Thực hiện sửa nhỏ nhất → thêm/sửa test → kiểm tra diffs:

~~~powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe -m compileall -q .
git diff --check
git diff
git status
~~~

Chỉ stage những tệp liên quan, không **git add .** một cách mù quáng khi có dữ liệu cá nhân. Kiểm tra kỹ file .env, database, media, log không bị tracked.

~~~powershell
git add dashboard.py ui_helpers.py tests/test_ui_helpers.py
git commit -m "fix(ui): mo ta thay doi"
git push -u origin feat/ten-thay-doi-ngan
~~~

Tạo Pull Request → xem diff → CI xanh → review rủi ro → merge vào main. Nếu chủ dự án yêu cầu gộp, có thể gộp khi kiểm thử đạt; nếu chưa xác minh môi trường thực tế, phải nói rõ phần nào chưa test. Không force push main. Không đổi visibility repo hoặc xóa lịch sử không có yêu cầu rõ ràng.

**GitHub Actions hiện có:** trigger push và pull_request; Python 3.11/3.13; pip install requirements; unittest discover; compileall; kiểm tra cú pháp PowerShell bằng pwsh trên Ubuntu. Với sửa UI, CI xanh **không thay thế** thử nghiệm trình duyệt Streamlit và thiết bị Android thật.

## 15. Kiểm thử cần duy trì

**Các nhóm test cần duy trì (số lượng/kết quả xem PR và CI hiện hành):**

- tests/test_mvp.py: parse duration YouTube; Facebook import; snapshots/tăng trưởng/quyền.
- tests/test_android_publisher.py: parse trạng thái ADB; gate quyền; đẩy file với ADB mock (không dùng máy thật).
- tests/test_ui_helpers.py: tìm không dấu và lọc; bảng/số lượng; URL an toàn; báo cáo follower và chia 0; lỗi CSV.
- tests/test_content_queue.py: chuyển trạng thái, URL TikTok, quyền và bảo toàn ý tưởng khi nguồn bị xóa.
- tests/test_one_click.py: nguồn tải/cấu hình bootstrap và launcher tương thích; không thực sự cài Windows.
- tests/test_app_settings.py: lưu/thay/xóa cấu hình, giữ nguyên trường không liên quan, lỗi ghi tệp, mock kết nối YouTube/Ollama và thông báo không lộ key.
- tests/test_dashboard.py: thao tác thực trên form bằng Streamlit AppTest với database/cấu hình tạm; không gọi dịch vụ hoặc điện thoại thật.

**Bất biến tối thiểu phải kiểm thử khi chỉnh code:**

1. Không có key → trình thu thập báo lỗi rõ ràng; không lộ giá trị key.
2. Một lần lấy mẫu → không gọi đó là velocity đo được.
3. Dữ liệu thiếu likes/comments → điểm không crash.
4. Video 2 lần đo cách nhau đủ lâu → có velocity theo delta.
5. Quyền unknown/denied/idea_only → **không** được chuyển video để đăng lại.
6. Licensed không có bằng chứng → lỗi.
7. Đã chuyển qua ADB → trạng thái **NOT_published**.
8. URL javascript: hoặc host giả → không hiển thị nút link nguy hiểm.
9. Facebook/TikTok CSV sai định dạng → thông báo lỗi cụ thể, không phá DB.
10. Dữ liệu cũ vẫn đọc được sau khi thay schema.
11. Trên máy Windows và điện thoại thực tế: thử một MP4 tự sở hữu dung lượng nhỏ, xác nhận file tới đúng thư mục, không mặc nhiên nhấn đăng.
12. Không thêm dependency hoặc module mới nếu chức năng sửa đã có giải pháp ngắn, rõ bằng stdlib/code sẵn.

**Definition of Done:** code chạy qua test + diff tối giản + không lộ bí mật + README/tài liệu cập nhật khi hành vi thay đổi + chức năng mới được mô tả đúng mức độ hoàn thiện.

## 16. Các điểm cần biết trước khi sửa (kỹ thuật và rủi ro)

- **Nguồn dữ liệu:** YouTube đã có API collector, Facebook chỉ CSV, TikTok chỉ so sánh thủ công; một video “chưa tìm thấy” không chứng minh mới hoàn toàn.
- **Giới hạn phân loại:** duration 1–180 giây là **ứng viên Shorts**, không xác nhận Short format chính thức.
- **Cách tính view khác nhau** giữa YouTube, Facebook, TikTok.
- **Giới hạn upload:** Streamlit hiện maxUploadSize=200 MB; backend Android cho tệp tối đa 1 GB. Không gọi đây là bug vô điều kiện; nếu muốn nhất quán phải kiểm tra RAM/hệ thống.
- **Đọc video vào RAM:** ở android_publisher.stage_video() hiện có lệnh đọc cả file rồi mới lấy 1 MiB đầu để băm. Đây là điểm tối ưu kỹ thuật hợp lý trong tương lai (đọc đúng 1 MiB qua file handle); không cần nhân cơ hội này viết lại toàn bộ publisher.
- **Mã nguồn Streamlit chưa có test UI end-to-end**; unittest kiểm tra helper nhưng không xác nhận responsive, tình trạng nút và tương thích màn hình thật.
- **Khóa API và quota** phụ thuộc Google Cloud; không tự thay API endpoint hoặc thông số từ dự đoán.
- **Dữ liệu công khai YouTube** có yêu cầu về retention/refresh; phải rà lại chính sách chính thức nếu đổi cách lưu.
- **SQLite** phù hợp MVP một máy, không dùng cho nhiều tiến trình ghi đồng thời nặng nếu chưa xử lý locking/migration.
- **Không có cơ chế tự đo follower từ TikTok API**; hiện nhập thủ công CSV.
- **Lịch sử chuyển Android** lưu local_data/android_handoffs.jsonl; chưa có trạng thái đã đăng được xác minh bằng API.
- **Chưa kiểm tra phần mềm trực tiếp trên điện thoại chủ dự án**; không ghi “đã kiểm thử Redmi Note 13” nếu chưa thử.

## 17. Bảng “muốn sửa X thì làm ở đâu” — tránh code thừa

| Mục đích | Sửa trước ở đâu | Test tương ứng |
|---|---|---|
| Thêm/đổi nhóm chủ đề săn video | QUERIES trong youtube_collector.py | test collector nếu đổi logic |
| Giảm quota API | discover(), fetch_videos(), refresh_statistics() | API mocks/đếm lời gọi |
| Đổi điểm viral/trọng số | scoring.compute_cards() | tests/test_mvp.py và test scoring mới |
| Thêm bộ lọc Radar | ui_helpers.filter_candidates() + một widget trong radar_page() | tests/test_ui_helpers.py |
| Đổi màu/giao diện | .streamlit/config.toml, CSS tĩnh trong dashboard.py | chạy Streamlit trên Windows |
| Sửa cấu hình/key/hướng dẫn kết nối | settings_page.py và app_settings.py | tests/test_app_settings.py và kiểm thử form |
| Hiện thêm cột bảng | ui_helpers.candidate_rows() + column_config của radar_page() | tests/test_ui_helpers.py |
| Thêm trường kiểm duyệt | core.py và form radar_page() | migration + test core |
| Thêm loại dữ liệu Facebook | import_reels.py | tests/test_mvp.py |
| Sửa CSV follow TikTok | ui_helpers.performance_report() | tests/test_ui_helpers.py |
| Đổi prompt viết kịch bản gốc | ai_ideas.suggest_original_idea() | test prompt/response mock nếu đổi interface |
| Đổi thư mục lưu video trên Android | REMOTE_ROOT trong android_publisher.py | tests/test_android_publisher.py |
| Sửa lỗi nhận diện thiết bị | parse_devices(), connected_device(), find_adb() | mock ADB, test máy thật |
| Sửa log video đã chuyển | stage_video() | test log, đảm bảo NOT_published |
| Sửa lệnh cài Windows | START_VIRAL_HUNTER.bat, bootstrap_windows.ps1 | tests/test_one_click.py, Windows smoke test |
| Sửa GitHub CI | .github/workflows/tests.yml | một PR chạy xanh |
| Thêm tài liệu/đổi hành vi | PROJECT_HANDOFF.md và README.md khi cần | kiểm tra link và lệnh |

## 18. Nguyên tắc thiết kế code “dễ chỉnh sửa nhất” (tiêu chuẩn bắt buộc)

**A. Đơn giản trước tiên:** một luồng rõ, một nguồn sự thật. Tránh nhiều phiên bản hàm cùng làm một việc (ví dụ score_video_v2, score_video_new, score_video_final). Thay phiên bản cũ có kiểm thử rồi xóa code không dùng.

**B. Ít file đúng chức năng:** chỉ tách module mới khi module có trách nhiệm độc lập, có ít nhất một caller thực tế hoặc cần kiểm thử riêng. Không tạo hàng loạt files utils.py, helpers2.py, manager.py, service.py vô nghĩa.

**C. Đủ tham số để cấu hình, không hardcode bí mật:** khóa/API URL đang dùng được người dùng nhập tại Cài đặt; app_settings.py lưu cục bộ vào .env. Không tạo ô key cho dịch vụ chưa tích hợp. Giá trị sản phẩm đặc thù có thể đặt thành hằng số trong module liên quan; không biến mọi giá trị thành config nếu chỉ dùng một chỗ.

**D. Code thay đổi nhỏ:** sửa hành vi tại module sở hữu; tránh đụng 10 file nếu một hàm là đủ. PR nên tập trung vào một vấn đề; commit mô tả đúng nội dung.

**E. Tên rõ nghĩa và nhánh ít:** không lạm dụng viết một dòng quá ngắn khi làm giảm khả năng bảo trì; không tạo abstraction để né vài dòng code dễ hiểu. Comment ghi rationale/rủi ro thay vì mô tả điều code đã nói.

**F. Test đúng mức:** có một regression test cho lỗi đã sửa; không mock toàn bộ ứng dụng chỉ để đạt chỉ số coverage. Không thêm test lặp cùng kịch bản.

**G. Giữ tương thích:** giữ format CSV, schema và chữ ký hàm trừ khi có migration; không mất dữ liệu người dùng.

**H. Gỡ bỏ thay vì chồng chất:** khi thay thuật toán/luồng cũ, tìm và xóa phần không dùng, loại import và config thừa. Kiểm tra bằng grep/search và test.

**I. Yêu cầu chưa rõ:** nếu có thể tiếp tục bằng phương án ít rủi ro, nêu giả định và làm phần độc lập; không triển khai công cụ “auto-post” trái phạm vi chỉ vì mong muốn tăng tốc.

**J. Bảo mật và tính trung thực:** không công khai cookie, token, credential, serial/log riêng tư. Không tuyên bố một nút đã thành công khi chỉ hoàn thành bước trung gian.

### Checklist chống code thừa trước khi tạo PR

- [ ] Có thể hoàn thành bằng sửa hàm đang có không?
- [ ] Mọi file/module/dependency thêm mới đều có người gọi và mục đích cụ thể?
- [ ] Có đoạn logic lặp, code chết, import thừa, comment lặp, toggle vô dụng không?
- [ ] Có bất kỳ nút giả, số liệu giả xuất hiện như dữ liệu thật, tính năng “để sau” chưa hoạt động không?
- [ ] Chỉ các tệp liên quan được sửa? Git diff có quá rộng so với yêu cầu không?
- [ ] Bản quyền, trạng thái Android NOT_published, bảo mật key, đường dẫn localhost vẫn giữ đúng?
- [ ] Test tương ứng đã chạy, CI xanh và những phần chưa thử được khai báo rõ?
- [ ] Tài liệu được cập nhật nếu giao diện/API/quy trình thay đổi?

## 19. Sự cố phổ biến và cách xử lý đúng lớp

| Triệu chứng | Kiểm tra | Nơi sửa nếu là lỗi code |
|---|---|---|
| Dashboard không mở | .venv, requirements, cổng localhost:8501, run_dashboard.bat | dashboard.py hoặc lệnh batch |
| “Missing YOUTUBE_API_KEY” | Cài đặt → YouTube API → lưu key thật và bấm kiểm tra | app_settings.py / cấu hình cục bộ |
| YouTube không ra video | scan.log, quota, bộ lọc 72 giờ, API key, mạng | youtube_collector.py |
| Điểm mọi video thấp/tin cậy thấp | mới có 1 snapshot, baseline thiếu, thời gian | scoring.py |
| CSV Facebook không nhập | thiếu cột, sai https host, ngày ISO-8601, view âm | import_reels.py |
| CSV TikTok không hiển thị | 5 cột bắt buộc, số không âm, CSV encoding | ui_helpers.py |
| AI ý tưởng báo lỗi | Cài đặt → AI Ollama → kiểm tra server/model; Ollama đã mở và model đã tải chưa | ai_ideas.py / app_settings.py |
| Android unauthorized | mở khóa màn hình, nhấn Allow USB debugging | không phải lỗi code |
| ADB không tồn tại | platform-tools của launcher; Cài đặt → Android / ADB để đổi đường dẫn | android_publisher.find_adb() |
| Có nhiều điện thoại | ngắt máy khác hoặc dùng --serial | connected_device() |
| File không hiện trên TikTok | chờ Media Scanner, mở Files > Movies/ViralHunter | test thiết bị thật |
| Chuyển xong chưa thấy TikTok đăng | đây là hành vi đúng: chỉ transfer, phải đăng thủ công | không tự sửa thành auto-post |
| Video >200 MB bị từ chối trên UI | Streamlit maxUploadSize; CLI có ngưỡng 1 GB | .streamlit/config.toml |
| Merge lỗi | nhánh đã thay đổi, PR conflict, CI fail | đọc log, xử lý conflict nhỏ nhất |

## 20. Những việc ưu tiên tiếp theo — không được tự động làm nếu chưa giao việc

1. Smoke test thực tế Windows + Android Redmi Note 13; xác nhận file, media gallery, quyền USB, ứng dụng TikTok.
2. Kiểm tra collector bằng API key thật trong quota, đối chiếu số liệu và trường hợp API fallback.
3. Bổ sung các test còn thiếu dựa vào **bug thật**, ví dụ parse CSV lỗi hoặc ADB nhiều thiết bị.
4. Theo dõi chuyển đổi follower từ dữ liệu thật; sau đó mới quyết định điều chỉnh score.
5. Khi dữ liệu lớn, đo thời gian query trước khi thêm cache, paging, DB migration.
6. Nếu chủ dự án muốn tự động đăng bằng Android: lập một bản thiết kế riêng về giới hạn kỹ thuật/chính sách/độ tin cậy; không âm thầm đổi hệ thống từ thủ công sang automation.

**Không cần thiết ở giai đoạn hiện tại:** Docker Compose, microservices, cloud database, task queue service, vector database, crawler đăng nhập TikTok/Facebook, trình duyệt headless hàng loạt, proxy rotation, hệ thống download video nguồn, scheduler mới ngoài Task Scheduler.

## 21. Mẫu yêu cầu chuyển giao cho ChatGPT / Claude (copy nguyên đoạn)

~~~text
Bạn là kỹ sư chính của dự án Viral Hunter AI.

Repository nguồn sự thật: https://github.com/hoangnam-vb/viral-hunter
Nhánh: main
Tài liệu bàn giao phải đọc: PROJECT_HANDOFF.md ở thư mục gốc.

NHIỆM VỤ HIỆN TẠI: [MÔ TẢ YÊU CẦU MỚI TẠI ĐÂY]

YÊU CẦU BẮT BUỘC:
1. Đọc bản main mới nhất, PROJECT_HANDOFF.md, README.md và các file liên quan trước khi code.
2. Không viết code thừa ở bất kỳ đâu; không thêm module, thư viện, hàm, lớp, framework khi không cần; sửa đúng điểm thay đổi và tái sử dụng mã hiện có.
3. Không làm hỏng luồng quét YouTube, nhập Facebook CSV, tính viral score, kiểm duyệt quyền, CSV TikTok, truyền video qua Android.
4. TikTok phải đăng trong ứng dụng Android của chủ dự án; hệ thống hiện chỉ chuyển file, không tự nhấn Đăng. Đừng tự tuyên bố có tự động đăng.
5. Không bao giờ đưa .env, API key, cookie, mật khẩu, database, tệp media, log riêng tư lên repository public.
6. Không tải/đăng lại video YouTube/Facebook không có quyền sử dụng.
7. Khi thay chức năng, cập nhật test cần thiết và tài liệu đúng phạm vi; chạy unittest và compileall; nêu rõ phần nào chưa thể kiểm tra.
8. Tạo nhánh riêng, làm PR rõ ràng, xem diff và CI; chỉ gộp main sau khi đã đủ điều kiện và theo quyền được người dùng giao.
9. Trả lời: các file thay đổi, lý do, test, link PR/commit, hướng dẫn chạy trên Windows/Android. Không hứa kết quả chưa xác minh.

Trước khi sửa, hãy tóm tắt hiểu biết về cấu trúc hiện hành và kế hoạch thay đổi tối giản.
~~~

**Nếu dùng tài khoản AI không kết nối GitHub:** tải PROJECT_HANDOFF.md và các file mã nguồn mới nhất trong repository, rồi đính kèm vào cuộc trò chuyện. Chỉ tài liệu này **không chứa toàn bộ source code** và không thay thế việc đọc phiên bản mới nhất.

## 22. Cách giữ tài liệu sống sau mỗi lần thay đổi

Khi có thay đổi thật sự ảnh hưởng kiến trúc, tính năng, cấu trúc tệp, cấu hình, schema hoặc giới hạn nền tảng:

1. Đọc code đã merge, đối chiếu **mục 2 (đã/chưa)**, **mục 4 (file map)** và **mục 17 (chỗ sửa)**.
2. Cập nhật thông tin bị thay đổi, không copy thêm các đoạn cũ thành mục “phiên bản 2” chồng chéo.
3. Ghi ngắn gọn thay đổi và link commit/PR (nếu cần) trong PR, không thêm nhật ký dài dòng vào tài liệu bàn giao.
4. Giữ rõ các cam kết **không làm** và các bước **chưa thử nghiệm**.
5. Không gửi API key, serial cá nhân, nội dung ghi chú riêng hoặc dữ liệu người dùng vào tài liệu này.

---

## 23. Ghi chú cuối cho người tiếp quản

**Ưu tiên người sử dụng:** tăng follower TikTok bằng nội dung có khả năng thành series, không phải kiếm view bằng đăng lại video chưa có quyền.

**Ưu tiên kỹ thuật:** ổn định, code ngắn gọn đúng chỗ, dễ thay đổi trên máy Windows, bảo vệ dữ liệu và tuân thủ quyền nội dung.

**Nguồn sự thật phải luôn kiểm tra lại:** GitHub main + test + tài liệu nền tảng chính thức + thiết bị Android thật. Một AI không được tự suy đoán khả năng chưa có rồi gọi là “đã hoàn thiện”.

**Khẩu quyết phát triển:** *Sửa đúng chỗ — đủ chức năng — không code thừa — test được — bàn giao rõ ràng.*


## 24. Cập nhật Content Queue (24/12/2026)

Tính năng Content Queue được chủ dự án yêu cầu triển khai theo hướng **không code thừa**. Mã chính được bổ sung trong `core.py` và `dashboard.py`; không thêm thư viện, nền tảng, backend hay service mới. Kiểm thử ở `tests/test_content_queue.py`.

### 24.1 Luồng sử dụng

1. Ở **Radar**, chọn video nguồn chỉ để nghiên cứu, nhập **tiêu đề ý tưởng độc lập** rồi bấm lưu vào Content Queue. Chống tạo trùng từ cùng một video nguồn. Hoặc tạo ý tưởng không có video nguồn ở màn hình **Content Queue**.
2. Tại Content Queue, sửa tiêu đề, series/topic, caption. Trạng thái: `idea` (ý tưởng) → `production` (đang làm) → `ready` (sẵn sàng). Có thể đổi trạng thái này thủ công theo tiến độ thật.
3. Trang **Đăng qua Android** cho chọn mục `ready` hoặc `transferred`, chọn MP4 gốc/đã cấp quyền và xác nhận quyền. Chỉ sau khi hàm `stage_video(...)` thành công mới gọi `record_android_transfer(...)` để chuyển trạng thái thành `transferred`. Chuyển file **không có nghĩa đã đăng TikTok**.
4. Người dùng đăng trong ứng dụng TikTok trên điện thoại, quay lại Content Queue chọn `posted`, điền URL TikTok HTTPS hợp lệ và lưu. Đây là **người dùng tự xác nhận**, chưa có API kiểm chứng xuất bản thực tế.
5. Chỉ số follower vẫn là màn hình nhập CSV riêng; chưa có kết nối tự động video trong hàng đợi với số liệu TikTok. Theo dõi tăng trưởng là giai đoạn sau.

### 24.2 Database và hàm

- Bảng `content_queue`: `id`, `source_video_id` (tham chiếu `videos` tùy chọn, unique, `ON DELETE SET NULL`), `title`, `topic`, `caption`, `status`, `tiktok_url`, `remote_video`, `created_at`, `updated_at`.
- `initialize(db)` tạo bảng nếu chưa có, không xóa hoặc sửa bảng cũ. Khi nguồn YouTube hết thời hạn lưu giữ và bị xóa, ý tưởng độc lập vẫn tồn tại, `source_video_id` chuyển thành null.
- `create_queue_item(db, title, topic, source_video_id)`: tạo mục mới, chống rỗng và trùng nguồn.
- `list_queue_items(db)`: danh sách cùng thông tin nguồn nếu còn tồn tại.
- `update_queue_item(db, item_id, ...)`: chỉnh nội dung/trạng thái; `posted` bắt buộc link TikTok HTTPS hợp lệ; không được tự chuyển sang `transferred`.
- `record_android_transfer(db, item_id, remote_video)`: chỉ cho mục `ready`/`transferred` và đường dẫn Android hợp lệ; KHÔNG thay đổi trạng thái `posted`.

### 24.3 Bất biến an toàn

- Không lấy video YouTube/Facebook khi không có quyền. Queue chỉ quản lý **ý tưởng mới**; giấy phép chuyển file được xác nhận riêng tại bước Android.
- Không tự động bấm Đăng trên điện thoại, không tuyên bố đã xuất bản sau khi chuyển USB.
- Không thêm bảng mới, tầng dịch vụ, framework hoặc thư viện chỉ để chuẩn bị cho tính năng tương lai; sửa tối thiểu trên mã hiện có.
- Trước mỗi thay đổi, kiểm tra nhánh `main`, giữ tương thích với database hiện có và chạy: `python -m unittest discover -s tests -v` và `python -m compileall -q .`.

## 25. Lịch phát triển chính thức và hướng dẫn phiên tiếp theo

- **Đọc ngay:** [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) — lịch dự kiến 24/12/2026–21/03/2027, từng giai đoạn S0–S8, công việc, nhánh, phụ thuộc, tiêu chí nghiệm thu, kiểm thử, rủi ro, mẫu bàn giao cho ChatGPT/Claude và nhật ký thực hiện.
- **Thứ tự đọc bắt buộc của AI tiếp quản:** PROJECT_HANDOFF.md → DEVELOPMENT_ROADMAP.md → README.md → mã nguồn/test đang ở main.
- **Ưu tiên tiếp theo tại thời điểm cập nhật:** S1 Theo dõi tăng trưởng V1 (liên kết Content Queue với số liệu TikTok theo từng lần đo); kế hoạch chưa có nghĩa giai đoạn này đã bắt đầu.
- **Không tự động triển khai theo ngày:** lịch là ước tính, chỉ bắt đầu khi chủ dự án giao việc; kiểm tra tiến độ ghi trong ROADMAP trước khi code.
- **Cuối mỗi giai đoạn:** cập nhật trạng thái/ngày thực tế, PR, SHA, kết quả CI, thử nghiệm Windows/Android (nếu có), việc chưa xong. Giữ đúng quy tắc KHÔNG CODE THỪA.


## 26. Một nút khởi động và tự cài đặt (24/12/2026)

**Điểm vào chính trên Windows:** `START_VIRAL_HUNTER.bat`. Người dùng tải ZIP GitHub, giải nén, nhấp đúp **một tệp này**; không phải tự cài Python, pip hay Android Platform Tools. Các launcher cũ `setup_windows.bat`, `run_dashboard.bat` vẫn hoạt động nhưng chuyển tiếp về cùng điểm vào. Không thêm backend, GUI installer, tài khoản quản trị hay gói phụ thuộc mới.

**Triển khai:** `bootstrap_windows.ps1` sử dụng Python đã có trong `.venv` hoặc tự tải Python 3.13.17 từ python.org (bản x64/ARM64 được cố định SHA-256 và kiểm tra chữ ký số), cài vào thư mục `.runtime/python`; tạo `.venv`, cài `requirements.txt` nếu có thay đổi; tải ADB từ Google vào `platform-tools/` nếu thiếu; tạo `.env` khi chưa tồn tại, khởi tạo SQLite và chạy Streamlit trên `127.0.0.1`. Dữ liệu riêng, khoá API và các thư mục cài local đều được gitignore. Nếu lỗi tải mạng hay hash/chữ ký, dừng an toàn và cho phép người dùng chạy lại; không im lặng bỏ qua.

**Thiết lập API key:** mở màn hình **Cài đặt → YouTube API**, nhập key qua ô ẩn ký tự, lưu rồi kiểm tra kết nối; hướng dẫn lấy key nằm cùng màn hình. Cấu hình Ollama/ADB nằm ở các tab kế bên, chi tiết tại mục 10.6. Thiếu key vẫn mở ứng dụng nhưng chưa quét được YouTube. Tác vụ quét tự động theo giờ vẫn cần cấu hình Task Scheduler (chưa tự lập lịch).

**Không tự cài Ollama:** local AI model là tùy chọn và lớn, nên không tải không hỏi. Quy trình nhấn Đăng TikTok vẫn bằng điện thoại Android; USB debugging phải do người dùng tự cấp quyền. **Không được hứa cài đặt hoàn toàn offline, không tương tác, hay đã thử máy Windows/Android thực nếu chưa test thực.**

**Kiểm thử mới:** `tests/test_one_click.py` xác minh nguồn download, SHA-256, kiểm tra an toàn và bảo toàn launcher cũ; GitHub Actions dùng pwsh kiểm tra cú pháp PowerShell mà không thực sự tải hoặc cài Python/ADB. Đây là nâng cấp trải nghiệm cài đặt độc lập với lộ trình S1 Theo dõi tăng trưởng V1, không được đánh dấu S1 hoàn thành.

**Cập nhật 24/12/2026 — cài đặt và tab:** yêu cầu bổ sung được triển khai tại `app_settings.py`, `settings_page.py` và các tab của `dashboard.py`; sửa hướng dẫn hiện có để không còn yêu cầu người dùng nhập key bằng cách sửa tệp. Không thêm dependency/schema và không triển khai S1. Kết quả test/PR/CI ghi trong nhật ký ROADMAP; cài đặt Windows và điện thoại Android thật vẫn chưa được xác minh.


## 2026-12-24 — Một BAT duy nhất

- Chỉ giữ `START_VIRAL_HUNTER.bat` ở thư mục gốc; bỏ bốn BAT cũ. Các hướng dẫn lịch sử nhắc đến BAT cũ đã được thay thế bởi quy trình này.
- Quét YouTube: Cài đặt → YouTube API → Quét YouTube ngay; kiểm tra Android trong Dashboard. Lịch Task Scheduler cũ cần đổi sang `START_VIRAL_HUNTER.bat --scan` (sau lần khởi động đầu tiên).
- Không thêm thư viện hoặc thay đổi database. Phạm vi độc lập với S1. Nghiệm thu: một BAT, mở Dashboard, quét và kiểm tra Android từ giao diện. Kiểm thử Windows thực tế còn chờ; PR/CI cần xác minh trước merge.


## 2026-12-24 — UI thương mại (đợt 1)

- Cải thiện theme, sidebar, KPI, nút, tab, bảng và khoảng cách trên màn hình nhỏ; thêm lối tắt đến cài đặt quét từ Radar.
- Không thêm dependency, không đổi database, không đổi launcher hoặc logic nghiệp vụ. Không triển khai giai đoạn khác.
- Nghiệm thu: kiểm tra trực quan sáu trang, desktop/mobile, điều hướng, trạng thái key, quét và Android. Chưa kiểm thử trực quan hoặc xác minh CI; cần thực hiện trước khi đánh dấu hoàn tất.

## Chẩn đoán hệ thống V1 · 24/12/2026

Mục tiêu là giúp người dùng xác định thành phần lỗi, kiểm tra lại và chuyển bằng chứng kỹ thuật
đã lọc cho người hỗ trợ. Nhánh `feat/system-diagnostics`, nền `8df4145`, mã tính năng `2ccde62`.
Đã đẩy nhánh và mở [PR #9](https://github.com/hoangnam-vb/viral-hunter/pull/9). [CI tại 90fcde4](https://github.com/hoangnam-vb/viral-hunter/actions/runs/51627509608) đạt Python 3.11, 3.13 và kiểm tra cú pháp PowerShell. Chưa merge. Hướng dẫn dưới đây thay thế tham chiếu lịch sử tới scan.log và các BAT cũ.

### Tệp và luồng dữ liệu

- Mới có `diagnostics.py` (ghi sự kiện, phân loại, kiểm tra), `diagnostics_page.py` (sáu tab,
  lọc và xuất) và `tests/test_diagnostics.py` (12 test).
- Sửa `START_VIRAL_HUNTER.bat` và `bootstrap_windows.ps1`. Chế độ quét theo lịch vẫn dùng
  --scan. PowerShell ghi giai đoạn lỗi, loại ngoại lệ và mã thoát nếu có vào startup.log.
  Mã thoát 37 báo BAT rằng PowerShell đã ghi log. Nếu không, BAT thử ghi launcher.log.
- Sửa `dashboard.py`, `settings_page.py`, `app_settings.py`, `youtube_collector.py`,
  `android_publisher.py`, `import_reels.py`. Bắt lỗi tại ranh giới Dashboard, CLI và các
  nhánh đã xử lý ngoại lệ. Truy vết SQLite và Scoring qua loại ngoại lệ hoặc khung gọi.
  Lỗi từng dòng CSV được gom bằng cách ghi lỗi đầu tiên mỗi lượt nhập. Không lưu nội dung CSV.
- Sửa `.gitignore`, `README.md`, `DEVELOPMENT_ROADMAP.md` và `PROJECT_HANDOFF.md`.
  Không có BAT mới hoặc dependency mới. Dùng packaging đã đi kèm Streamlit để đọc requirements.
- `local_data/logs/system.log` dùng JSON từng dòng, khóa tệp cấp hệ điều hành. PowerShell dùng mutex.
  Giới hạn khoảng 5 MiB mỗi tệp và ba bản lưu mỗi loại. Không thu thập stdout/stderr thô,
  biến cục bộ, mã nguồn, serial, URL đầy đủ hoặc nội dung phản hồi tùy ý. Chỉ giữ reason
  đã biết và ID yêu cầu dạng hex phù hợp. Vì vậy một số trường sẽ không có dữ liệu.

### Sử dụng và giới hạn

Chạy START_VIRAL_HUNTER.bat → Chẩn đoán hệ thống → Kiểm tra toàn bộ hệ thống. API dùng
videoCategories và /api/tags khi nhấn nút. Kiểm tra mạng dùng www.googleapis.com, kết quả chỉ
đại diện cho đích này. SQLite chỉ đọc ba bảng, không xác minh toàn vẹn mọi hàng. Cảnh báo
dung lượng dưới 1 GiB. Kiểm tra lại sau khi đổi .env. Phiên bản phát hành chưa được khai báo.
Chọn sự kiện trong Nhật ký rồi xem Chi tiết. Báo cáo hỗ trợ kỹ thuật → Chuẩn bị báo cáo →
TXT, JSON, CSV hoặc AI.txt. Sao chép bằng biểu tượng trên khối mã.

Lọc, đếm số lần xuất hiện và xuất trong 500 sự kiện mới nhất. KPI 24 giờ dựa trên log còn giữ,
không tính dự phòng BAT thiếu giờ UTC. ID tác vụ theo lượt chạy, chưa nối xuyên tiến trình.
Log không bảo đảm ghi được khi mất điện, treo hệ điều hành hoặc hết quyền ghi.
Không suy ra kết quả đăng video từ tình trạng ADB. Không thử đăng, tự sửa cấu hình hay gửi log.

### Bằng chứng và bước tiếp

Linux Python 3.12.14, trước sửa 38/38, sau sửa 50/50 với
`python -m unittest discover -s tests -v`. Đã chạy compileall, git diff --check và parser PowerShell.
AppTest xác minh điều hướng, sáu tab, chạy toàn bộ với mock và bốn nút tải. Test khác gồm lỗi
HTTP, mạng, JSON, model, thiết bị, khóa SQLite, quyền ghi, lọc, che dữ liệu, xoay vòng,
đọc sau khi tiến trình kết thúc và ba tiến trình ghi song song. PowerShell trên Linux chạy -Scan
khi thiếu Python, ghi MissingPython và trả 37. Chưa kiểm thử trên Windows, Android vật lý,
API thật, Ollama thật, thao tác clipboard hoặc hiển thị trực quan trên các kích thước màn hình.

Kiểm tra Actions tại commit mới nhất và xác minh các giới hạn trên trước nghiệm thu. Không merge khi chưa có phép.

### Trung tâm lỗi · 24/12/2026 · PR #9

Mục riêng trên sidebar dùng lại diagnostics_page.py và diagnostics.py. Đọc lần lượt các log
còn giữ, phân trang 50 sự kiện theo thời điểm và ID. Số lần xuất hiện tính theo bộ lọc,
phân biệt reason, endpoint và vị trí lỗi. Không giới hạn ở 500 sự kiện của tab nhật ký.
dashboard.py, app_settings.py và youtube_collector.py bổ sung ngữ cảnh HTTP đã chọn lọc.
Không phát lại yêu cầu nghiệp vụ. tests/test_diagnostics.py bổ sung ba test cho phân trang,
giao diện và timeout của collector. Tổng cộng 53 test cục bộ. Chưa xác minh API thật.

## Quét YouTube · 24/12/2026

Trên nền d22b895 đã tái hiện UnicodeEncodeError khi stdout là CP1252 và collector in từ khóa
tiếng Việt. youtube_collector.py giữ nguyên từ khóa gửi đi, in tiến độ ASCII và dùng search.list
với part=snippet, chỉ lấy ID video. settings_page.py chạy Python UTF-8 và truyền ID tác vụ
để diagnostics.py lọc đúng sự kiện của tiến trình con. Không hiển thị stderr thô.
Đã kiểm thử mock trong tests/test_mvp.py và tests/test_diagnostics.py, 56/56 đạt cục bộ.
Chưa xác nhận nguyên nhân trên máy người dùng hoặc thử key thật.
