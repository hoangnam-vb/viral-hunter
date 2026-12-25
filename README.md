# Viral Hunter AI trên Windows

Viral Hunter AI giúp bạn tìm chủ đề đang thu hút người xem, chuẩn bị video và quản lý lịch đăng trên Facebook Reels và TikTok. **Radar dùng để tìm ý tưởng.** Phần mềm chỉ đăng tệp MP4 bạn đã chuẩn bị và có quyền sử dụng. Phần mềm không tải video nguồn về để đăng lại.

![Sơ đồ quy trình tìm xu hướng, duyệt video, lên lịch, đăng và xác minh trên Facebook Reels và TikTok](docs/quy-trinh-dang-video.png)

## Bắt đầu trên Windows

1. Tải [mã nguồn dạng ZIP](https://github.com/hoangnam-vb/viral-hunter/archive/refs/heads/main.zip) và giải nén vào thư mục có quyền ghi, ví dụ `Documents\ViralHunter`. Không chạy trực tiếp trong tệp ZIP.
2. Nhấp đúp vào **`START_VIRAL_HUNTER.bat`**. Giữ cửa sổ này mở trong lúc sử dụng. Trình duyệt sẽ mở [bảng điều khiển](http://127.0.0.1:8501).
3. Để tìm video YouTube, mở **Cài đặt → YouTube API**, nhập khóa, chọn **Lưu key YouTube**, **Kiểm tra YouTube** rồi **Quét YouTube ngay**. Bạn vẫn có thể quản lý nội dung khi chưa có khóa.
4. Để đăng theo lịch, xem [Agent đăng video](#agent-đăng-video). Nếu muốn tự đăng từ điện thoại, xem [Đăng thủ công qua Android](#đăng-thủ-công-qua-android).

### Lần chạy đầu tiên

Cần Windows 10 hoặc 11 loại 64 bit (x64 hoặc ARM64) và kết nối Internet. Tệp `bootstrap_windows.ps1` thực hiện các bước sau.

- Dùng lại môi trường `.venv` nếu có. Khi cần cài Python, trình khởi động tải bộ cài Python 3.13.17 chính thức, kiểm tra mã SHA-256 và chữ ký Authenticode rồi cài cho ứng dụng mà không cần quyền quản trị.
- Tạo `.venv` nếu thiếu. Trình khởi động chỉ cài lại các thư viện khi nội dung `requirements.txt` thay đổi.
- Tải bộ công cụ Android SDK Platform Tools (ADB) từ Google nếu máy chưa có.
- Tạo `.env` từ `.env.example` nếu cần, giữ nguyên khóa đã lưu, khởi tạo cơ sở dữ liệu SQLite rồi chạy tác vụ đăng video và giao diện Streamlit.

Các lần sau, trình khởi động bỏ qua bước đã hoàn tất. Nếu tải xuống hoặc kiểm tra chữ ký, chứng chỉ hay mã tệp thất bại, hãy xử lý lỗi trong cửa sổ thông báo rồi chạy lại cùng tệp BAT. Ollama và các mô hình AI có dung lượng lớn nên bạn tự cài khi cần.

## Các màn hình chính

| Màn hình | Bạn có thể làm gì? |
|---|---|
| **Radar xu hướng** | Xem bảng xếp hạng, kiểm duyệt video và tạo ý tưởng mới. |
| **Nhập Facebook Reels** | Xem kho video đã quét, bổ sung dữ liệu Facebook và tải CSV mẫu. |
| **Content Queue** (hàng đợi nội dung) | Thêm ý tưởng, sửa nội dung, theo dõi tiến độ và phân kênh. |
| **Agent đăng video** | Bật, tạm dừng và theo dõi lịch tự động của từng kênh. |
| **Lịch sử đăng** | Xem bài đã xác minh theo nền tảng và tên kênh. |
| **Phân tích TikTok** | Nhập số liệu trực tiếp hoặc qua CSV, xem kết quả theo chủ đề và từng video. |
| **Đăng qua Android** | Kiểm tra kết nối, chuyển MP4 và xem hướng dẫn đăng thủ công. |
| **Cài đặt** | Thiết lập các kết nối và xem hướng dẫn từng dịch vụ. |
| **Chẩn đoán hệ thống** | Kiểm tra dịch vụ, đọc nhật ký và tạo báo cáo hỗ trợ. |
| **Trung tâm lỗi** | Tìm sự cố theo mã tác vụ, thời gian hoặc từ khóa. |

Các màn hình đọc chung dữ liệu từ SQLite. Bạn không cần xuất rồi nhập lại danh sách sau mỗi lần quét.

## Cài đặt kết nối

| Thẻ trong Cài đặt | Cách sử dụng |
|---|---|
| **YouTube API** | Lưu, thay hoặc xóa khóa trên máy. Chọn kiểm tra để thử kết nối bằng khóa đã lưu. |
| **AI Ollama** | Nhập địa chỉ máy chủ và tên mô hình. Kiểm tra máy chủ và danh sách mô hình đã cài. Ollama chạy trên máy cá nhân không cần khóa API. |
| **Android / ADB** | Nhập đường dẫn đầy đủ đến `adb.exe` hoặc để trống cho ứng dụng tự tìm. |
| **Facebook & TikTok** | Xem hướng dẫn bổ sung số liệu và cách đăng. Thiết lập lịch tại **Agent đăng video**. |

### Tạo khóa YouTube

1. Đăng nhập [Google Cloud Console](https://console.cloud.google.com/) rồi tạo hoặc chọn một dự án.
2. Mở **APIs & Services → Library**, tìm **YouTube Data API v3** và nhấn **Enable** để bật dịch vụ.
3. Mở [Credentials](https://console.cloud.google.com/apis/credentials), chọn **Create credentials → API key** để tạo khóa.
4. Sửa khóa trong **API restrictions**, chọn **Restrict key → YouTube Data API v3** rồi lưu.
5. Trong ứng dụng, vào **Cài đặt → YouTube API**. Dán khóa vào ô bảo mật, nhấn **Lưu key YouTube** rồi **Kiểm tra YouTube**. Thao tác lưu chưa kiểm tra kết nối.

Ứng dụng chỉ đọc thông tin công khai nên bạn không cần nhập mật khẩu Google hoặc mã bí mật OAuth. Giới hạn theo trang giới thiệu HTTP không phù hợp với ứng dụng Python trên máy tính. Nếu có IP công cộng cố định, bạn có thể giới hạn theo IP. Xem [hướng dẫn xác thực YouTube](https://developers.google.com/youtube/data/guides/authentication) và [cách giới hạn khóa Google](https://docs.cloud.google.com/api-keys/docs/add-restrictions-api-keys).

Ứng dụng áp dụng thiết lập mới ngay khi lưu và giữ nguyên `DB_PATH` cùng các trường không liên quan. Khóa cũ không hiện trong ô nhập. Để trống ô này nếu muốn giữ khóa. **Xóa key đã lưu** chỉ xóa bản trên máy. Để thu hồi khóa, hãy vào Google Cloud. Khi kiểm tra kết nối, thông báo lỗi không hiển thị khóa hoặc đường dẫn yêu cầu gốc.

### Hẹn giờ quét YouTube trên Windows

Lịch quét tìm video mới hoạt động độc lập với lịch đăng video.

1. Mở **Task Scheduler → Create Task** để tạo tác vụ.
2. Trong **Triggers → New → Daily**, chọn lặp lại mỗi 3 giờ trong 1 ngày.
3. Trong **Actions → Start a program**, chọn đường dẫn đầy đủ đến `START_VIRAL_HUNTER.bat`. Nhập `--scan` vào **Add arguments** và thư mục dự án vào **Start in**.
4. Trong **Settings**, chọn **Do not start a new instance** để tránh chạy chồng. Dùng tài khoản có quyền ghi tệp. Máy phải bật và có Internet.

Với 8 lần quét mỗi ngày và 8 lượt tìm kiếm mỗi lần, dự kiến có 64 lượt gọi `search.list` mỗi ngày. Tài liệu dự án tháng 12/2026 ghi hạn mức mặc định là 100 lượt tìm kiếm mỗi ngày. Quét thêm, thử lại và các ứng dụng dùng chung dự án có thể làm tăng mức sử dụng. Kiểm tra hạn mức thực tế trong Google Cloud.

### Cài AI trên máy bằng Ollama

Cài [Ollama cho Windows](https://ollama.com/download/windows), chạy `ollama pull qwen3:4b` và khởi động Ollama. Trong **Cài đặt → AI Ollama**, giữ `http://localhost:11434/api/generate` và `qwen3:4b` hoặc nhập máy chủ và mô hình của bạn. Nhấn **Lưu Ollama** rồi **Kiểm tra Ollama đã lưu**. Bước kiểm tra chỉ đọc danh sách mô hình, không tải mô hình hoặc tạo nội dung.

Vào **Radar xu hướng → Ý tưởng mới** để đề xuất kịch bản tự quay. AI chỉ nhận tiêu đề, chủ đề và tên người sáng tạo, không xem video nguồn. Xem [cài đặt trên Windows](https://docs.ollama.com/windows) và [xác thực API cục bộ](https://docs.ollama.com/api/authentication).

## Nguồn dữ liệu và cách chấm điểm

- **YouTube:** Phần mềm dùng `search.list` với `regionCode=VN`, `relevanceLanguage=vi`, `videoDuration=short` và giới hạn ngày đăng gần đây. Mỗi khoảng 3 giờ, thứ tự tìm kiếm luân phiên giữa mới nhất và nhiều lượt xem nhất. `videos.list` kiểm tra thời lượng tối đa 180 giây. API không cung cấp dấu hiệu chắc chắn để phân loại mọi video này là Shorts.
- **Facebook Reels:** Chỉ nhập dữ liệu có quyền truy cập. Tải mẫu `reels_example.csv` trong ứng dụng. Giữ nguyên `id` của video và ghi thời điểm đo `observed_at` cho từng lần cập nhật. Có thể dùng thời gian ISO-8601 kèm múi giờ. Nếu thiếu múi giờ, ứng dụng dùng UTC+7.
- **TikTok:** Mở liên kết tìm kiếm theo tiêu đề để đối chiếu và ghi kết quả trong phần kiểm duyệt. Không tìm thấy kết quả chưa đủ để kết luận video chưa từng xuất hiện trên TikTok.

Radar hỗ trợ tìm tiếng Việt không dấu và lọc theo nền tảng, thời gian đăng, điểm, độ tin cậy và quyền sử dụng. Chọn một dòng trong **Bảng xếp hạng** để kiểm duyệt hoặc tạo ý tưởng. Bảng cập nhật sau khi lưu. Bạn có thể xuất riêng kết quả đã lọc ra CSV.

### Điểm xu hướng từ 0 đến 100

| Yếu tố | Trọng số | Cách tính |
|---|---:|---|
| Tốc độ tăng lượt xem | 28% | So sánh ít nhất hai lần đo cách nhau từ 30 phút. Nếu thiếu dữ liệu, ước tính từ lúc đăng. |
| Mức tăng tốc | 16% | Dùng ba lần đo để xem tốc độ có tăng không. |
| Mức vượt trung bình của kênh | 15% | So với ít nhất ba video khác của cùng kênh khi các video đó đã đăng từ 12 đến 168 giờ. |
| Tương tác | 14% | Lấy số lượt thích cộng ba lần số bình luận, chia cho lượt xem. |
| Độ mới | 12% | Giảm theo hàm mũ với mốc 72 giờ. |
| Khả năng phát triển thành chuỗi và thu hút người theo dõi | 15% | Người kiểm duyệt đánh giá từ 1 đến 5. |

Nếu thiếu dữ liệu về mức tăng tốc, mức vượt trung bình hoặc tương tác, hệ thống dùng giá trị trung tính cho yếu tố đó. Càng ít lịch sử đo, độ tin cậy càng thấp. Radar xếp hạng theo điểm nhân với độ tin cậy.

Đây là công thức thử nghiệm của dự án. TikTok không công bố công thức này và điểm cao không bảo đảm video lên xu hướng. Facebook và YouTube Shorts tính lượt xem khác nhau, nên ưu tiên so sánh video trong cùng nền tảng.

Khi chạy, bộ thu thập YouTube xóa dữ liệu nguồn quá 30 ngày cùng các lần đo tương ứng. Hãy kiểm tra chính sách tổng hợp và lưu dữ liệu YouTube trước khi vận hành chính thức.

## Quyền sử dụng video

| Giá trị `rights_status` | Ý nghĩa |
|---|---|
| `unknown` | Chưa xác minh quyền sử dụng |
| `requested` | Đã xin phép, đang chờ trả lời |
| `licensed` | Đã được cấp phép |
| `owned` | Tự sở hữu |
| `denied` | Không được phép sử dụng |
| `idea_only` | Chỉ tham khảo ý tưởng để tự sản xuất |

Lưu bằng chứng sở hữu, văn bản cho phép hoặc điều khoản giấy phép. Kiểm tra cả quyền âm nhạc, hình ảnh cá nhân và nội dung của bên thứ ba. Chỉnh sửa bản sao không tạo ra quyền sử dụng. Chính sách API YouTube yêu cầu có chấp thuận rõ ràng trước khi tải hoặc lưu nội dung nghe nhìn.

## Quản lý hàng đợi nội dung

1. Trong **Radar xu hướng → Bảng xếp hạng**, chọn video rồi mở **Ý tưởng mới**. Đặt tên cho ý tưởng của bạn và lưu vào **Content Queue**. Mỗi video nguồn chỉ liên kết với một mục. Bạn cũng có thể chọn **Content Queue → Thêm ý tưởng** để tạo mục độc lập.
2. Trong **Danh sách**, chọn một mục rồi mở **Chi tiết & tiến độ** để sửa tiêu đề, chủ đề và chú thích. Chuyển từ **Ý tưởng** (`idea`) sang **Đang sản xuất** (`production`), sau đó chọn **Sẵn sàng** (`ready`) khi đã có MP4 hợp lệ.
3. Phân kênh và chuyển qua USB nếu muốn tự đăng. Sau khi chuyển TikTok thành công, hệ thống lưu đường dẫn và trạng thái `transferred`. Hãy xác minh bài đăng trước khi ghi nhận `posted`.
4. Lọc theo trạng thái để xem tiến độ. Với bài TikTok đã có liên kết, nhập số liệu tại **Phân tích TikTok → TikTok đã đăng**. Ứng dụng lưu tổng mới nhất theo đường dẫn bài. Nếu tải CSV, báo cáo tạm thời dùng số liệu trong tệp.

Khi dữ liệu tham khảo YouTube hết hạn, ý tưởng bạn viết vẫn còn trong hàng đợi nhưng liên kết tới nguồn có thể mất. Liên kết nguồn không thay thế giấy phép sử dụng.

## Đăng thủ công qua Android

Bạn có thể dùng Redmi Note 13 hoặc thiết bị Android tương thích. Quy trình này dành cho người tự nhấn **Đăng**. Chế độ tự động có hướng dẫn riêng trong mục **Agent đăng video**.

1. Trình khởi động tải [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools) vào `platform-tools/`. Nếu dùng bản khác, nhập đường dẫn đầy đủ đến `adb.exe` trong **Cài đặt → Android / ADB**.
2. Trên Redmi Note 13, mở **Cài đặt → Giới thiệu điện thoại → Thông tin chi tiết và thông số**. Chạm nhiều lần vào phiên bản hệ điều hành hoặc MIUI để bật tùy chọn nhà phát triển. Vào **Cài đặt bổ sung → Tùy chọn nhà phát triển** và bật **Gỡ lỗi USB**. Tên mục có thể khác tùy bản HyperOS hoặc MIUI.
3. Dùng cáp USB truyền dữ liệu, mở khóa điện thoại và cho phép gỡ lỗi USB với máy tính tin cậy. Không cần mở khóa bộ nạp khởi động, cấp quyền quản trị hệ thống hoặc tắt bảo mật.
4. Mở **Đăng qua Android → Kết nối → Kiểm tra kết nối Android**. Đối chiếu mẫu máy và số sê-ri. Nếu thấy `unauthorized`, xác nhận trên điện thoại. Nếu không thấy thiết bị, thử cáp hoặc cổng USB khác.
5. Trong **Chuyển video**, chọn mục đã phân kênh, chọn MP4 của bạn, nhập chú thích, xác nhận quyền và nhấn **Chuyển video sang Android**. Video có giấy phép cần thông tin tham chiếu.
6. Mở TikTok, nhấn `+`, chọn **Tải lên**, tìm video trong `Internal storage/Movies/ViralHunter`, kiểm tra nội dung và nhấn **Đăng**. Chú thích nằm trong tệp UTF-8 có đuôi `_caption.txt` bên cạnh video. Giữ mã nhận diện trong chú thích để phần mềm đối chiếu. Một số máy cần thời gian để hiển thị video mới.
7. Xem thẻ **Sau khi chuyển**. Nhật ký `local_data/android_handoffs.jsonl` ghi `transferred_to_phone_NOT_published` khi chuyển xong. Trạng thái này chỉ xác nhận điện thoại đã nhận tệp. Kiểm tra bài đăng và lưu liên kết thật nếu cần.

### Thao tác bằng dòng lệnh

```powershell
python android_publisher.py status
python android_publisher.py stage "C:\Videos\my_original.mp4" --rights owned --caption "Video mới của tôi #giaitri"
python android_publisher.py open-tiktok
```

Chỉ chuyển MP4 bạn tự sở hữu (`owned`) hoặc có giấy phép (`licensed`). Việc chuyển qua USB hay mở TikTok không bảo đảm video được đề xuất. Chỉ cấp quyền gỡ lỗi cho máy tính tin cậy và tắt khi không dùng. Giao diện TikTok và cách Android cập nhật thư viện có thể thay đổi. **Chưa kiểm thử đăng trên điện thoại thật.**

## Chẩn đoán hệ thống V1 · 24/12/2026

Chạy **START_VIRAL_HUNTER.bat** rồi mở **🩺 Chẩn đoán hệ thống**. Chọn **Kiểm tra toàn bộ hệ thống**
hoặc chỉ thử một dịch vụ trong **Kết nối API**. Kiểm tra YouTube dùng hạn mức. Ollama chỉ liệt kê
mô hình. Android chỉ liệt kê trạng thái thiết bị. Kho video đã quét đọc trực tiếp từ SQLite khi mở từng màn hình. Chọn video để thêm vào hàng đợi. CSV chỉ dùng cho dữ liệu bổ sung.
Kiểm tra lại sau khi sửa lỗi hoặc đổi cấu hình. Màu xanh thể hiện kết quả lần kiểm tra đã ghi nhận.

Lọc **Nhật ký hệ thống**, chọn sự kiện rồi mở **Chẩn đoán lỗi chi tiết**. Trong **Báo cáo hỗ trợ kỹ thuật**,
chọn **Chuẩn bị báo cáo** để tải TXT, JSON, CSV hoặc AI.txt. Biểu tượng sao chép trên khối mã
sao chép nội dung. Đọc lại báo cáo trước khi chia sẻ. Ứng dụng không tự gửi nhật ký.

Nhật ký tại `local_data/logs/` gồm system.log, startup.log và launcher.log dự phòng, mỗi loại khoảng
5 MiB/tệp và tối đa ba bản xoay vòng. Nếu không thể ghi, có thể chỉ thấy lỗi trên cửa sổ khởi động.
Xem mục Chẩn đoán hệ thống V1 trong [tài liệu bàn giao](PROJECT_HANDOFF.md) để biết thay đổi, kiểm thử và giới hạn.

### 🚨 Trung tâm lỗi

Trong thanh bên, mở **Trung tâm lỗi** để tìm lỗi và cảnh báo trên toàn bộ nhật ký còn lưu,
50 sự kiện mỗi trang. Chọn **Chỉ API**, YouTube hoặc Ollama, lọc theo ngày, mức độ và từ khóa.
Chọn **Xem chi tiết sự cố** để đọc hướng dẫn, xem chuỗi lời gọi và tải JSON đã lọc.
Nút kiểm tra YouTube dùng hạn mức. Kiểm tra kết nối thành công chưa xác nhận thao tác quét
hoặc tạo ý tưởng thành công. Dùng **Tải lại nhật ký** để cập nhật danh sách.

Nếu **Quét YouTube ngay** thất bại, sao chép mã tác vụ dưới thông báo rồi tìm mã đó
trong **Trung tâm lỗi**. Chỉ chia sẻ mã lỗi, HTTP, lý do và địa chỉ dịch vụ đã loại bỏ thông tin xác thực. Không chia sẻ khóa API.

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

## Bảo mật và lưu cấu hình

- `.env.example` chỉ chứa giá trị mẫu. Trình khởi động tạo `.env` nếu chưa có. **Tệp `.env` không mã hóa dữ liệu.** Giữ tệp này trên máy cá nhân.
- Không đưa `.env`, khóa API, mật khẩu, mã truy cập, video cá nhân, cơ sở dữ liệu SQLite, nhật ký quét hoặc lịch sử chuyển Android lên GitHub. Ứng dụng dùng khóa YouTube của bạn khi chạy.
- Trước khi gửi thay đổi, kiểm tra `git status`, `git diff --cached` và danh sách tệp. `.gitignore` không bảo vệ tệp Git đã theo dõi từ trước.

## Phạm vi hỗ trợ

Ứng dụng không quét toàn bộ Facebook Reels hay TikTok, không tự lấy video nguồn, không tự đồng bộ toàn bộ số liệu tài khoản TikTok và không bảo đảm hiệu quả bài đăng. Kiểm tra trùng dựa trên tệp và hàng đợi có giới hạn khi video được chỉnh sửa hoặc mã hóa lại.

TikTok trên Android hoạt động qua điện thoại. Nếu sau này dùng API đăng trực tiếp của TikTok, cần kiểm tra quyền truy cập, quy trình xét duyệt và giới hạn hiển thị riêng tư đối với ứng dụng chưa qua xét duyệt.

## Tài liệu phát triển và kiểm thử

Trước khi sửa mã, người phát triển và trợ lý AI cần đọc [Lộ trình phát triển](DEVELOPMENT_ROADMAP.md) và [Tài liệu bàn giao](PROJECT_HANDOFF.md). Các ngày trong kế hoạch là dự kiến. Giai đoạn S1 trong kế hoạch tập trung vào theo dõi tăng trưởng. Chỉ viết mã cần thiết cho yêu cầu đã xác nhận.

| Tệp | Chức năng |
|---|---|
| `core.py` | Khởi tạo SQLite, quản lý nội dung và lịch sử đăng. Hàm `initialize()` có thể chạy nhiều lần mà vẫn giữ các dòng hiện có trong `content_queue`. |
| `dashboard.py`, `ui_helpers.py` | Hiển thị giao diện, lọc video, kiểm tra liên kết và số liệu TikTok. |
| `settings_page.py`, `app_settings.py` | Hướng dẫn thiết lập, kiểm tra dữ liệu nhập, lưu cấu hình và thử kết nối. |
| `.streamlit/config.toml` | Thiết lập màu sắc và giao diện, không chứa thông tin đăng nhập. |
| `agent_page.py`, `posting_agent.py` | Quản lý kênh, chọn tệp, lên lịch và theo dõi kết quả đăng. |
| `android_publisher.py`, `tiktok_phone.py` | Chuyển video và tương tác với ứng dụng TikTok trên Android. |

Chạy bộ kiểm thử trong thư mục dự án bằng lệnh sau.

```powershell
python -m unittest discover -s tests -v
```

Xem kết quả kiểm thử tự động của từng yêu cầu gộp mã trên GitHub. Các kiểm thử logic và mô phỏng chưa xác nhận tính tương thích của bộ cài Windows hay khả năng đăng trên thiết bị thật.

## Tài liệu chính thức

- [API dữ liệu YouTube](https://developers.google.com/youtube/data)
- [Hạn mức YouTube](https://developers.google.com/youtube/data/determine_quota_cost)
- [Chính sách dành cho nhà phát triển YouTube](https://developers.google.com/youtube/terms/developer-policies/)
- [API đăng nội dung TikTok](https://developers.tiktok.com/docs/en/content-posting-api-overview)
- [API Trang Facebook](https://developers.facebook.com/docs/graph-api/reference/page)
- [Thư viện nội dung Meta](https://developers.facebook.com/documentation/meta-content-library)
