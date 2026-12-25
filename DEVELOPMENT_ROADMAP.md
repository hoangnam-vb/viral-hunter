# VIRAL HUNTER AI — LỊCH PHÁT TRIỂN VÀ KẾ HOẠCH BÀN GIAO

> **Phạm vi tài liệu.** Các mốc bên dưới phản ánh phiên bản tại thời điểm lập kế hoạch và bàn giao. Từ bản [8c3f98a](https://github.com/hoangnam-vb/viral-hunter/commit/8c3f98a), phần mềm đã có kho video dùng chung, phân kênh, lịch sử riêng từng kênh và chế độ đăng theo lịch. Xem [hướng dẫn hiện hành](README.md) để phân biệt đăng thủ công và tự động. Luồng TikTok tự động chưa được kiểm thử trên điện thoại thật.


**Ngày lập kế hoạch:** 24/12/2026 (giờ Việt Nam, UTC+7)  
**Repository chính:** https://github.com/hoangnam-vb/viral-hunter  
**Nhánh phát hành:** main  
**Mốc mã nguồn xác minh khi lập:** 0e5c858b287811811659974359e1c7671c7fa3d4  
**Tài liệu kỹ thuật bắt buộc đọc cùng:** PROJECT_HANDOFF.md  
**Mục tiêu kinh doanh duy nhất:** nuôi kênh TikTok và tăng follower thật bằng nội dung gốc / tư liệu được phép sử dụng.

> Đây là LỊCH DỰ KIẾN VÀ DANH SÁCH GIAI ĐOẠN, không phải lệnh tự động triển khai hay cam kết giao hàng. Mỗi giai đoạn chỉ bắt đầu khi chủ dự án giao việc và đủ dữ liệu/thiết bị cần thiết. Nếu bị chặn, cập nhật trạng thái + lý do rồi dời mốc; không âm thầm nhảy sang giai đoạn khác.

## 0. ĐỌC PHẦN NÀY TRƯỚC KHI LẬP TRÌNH

### Nguồn sự thật và thứ tự đọc

1. Mở repository GitHub, kiểm tra nhánh main và commit mới nhất: https://github.com/hoangnam-vb/viral-hunter.
2. Đọc PROJECT_HANDOFF.md để hiểu kiến trúc thật, database, điều kiện bản quyền, Android và các giới hạn đang có.
3. Đọc DEVELOPMENT_ROADMAP.md này để biết mục đang làm, mục kế tiếp, điều kiện nghiệm thu và lịch dự kiến.
4. Xem mã nguồn + các bài kiểm thử liên quan, không suy đoán dựa vào mô tả cũ.
5. Chỉ lập trình giai đoạn được chủ dự án giao. Gộp vào main khi CI đạt, an toàn dữ liệu và bằng chứng nghiệm thu đáp ứng.

**QUY TẮC TỐI CAO: KHÔNG CODE THỪA Ở BẤT KỲ CHỖ NÀO.** Tái sử dụng code hiện có; không thêm class, hàm, file, dependency, backend, scheduler, vector DB, microservice, crawler hoặc abstraction nếu chưa chứng minh cần thiết. Mọi nút UI phải có tác dụng thực; xóa import/biến/nhánh không sử dụng. Giữ phần thay đổi nhỏ, dễ đọc, dễ sửa và dễ kiểm thử. Không tạo chức năng tương lai trong giai đoạn hiện tại.

### Tình trạng thật của phần mềm tại lúc lập kế hoạch

- Đã có: quét YouTube thông qua API chính thức; nhập Facebook Reels qua CSV; SQLite videos/snapshots; Viral Score; Radar UI Streamlit; đối chiếu TikTok bằng tìm kiếm và ghi nhận thủ công; Content Queue (ý tưởng → sản xuất → sẵn sàng → chuyển Android → người dùng xác nhận đã đăng); AI gợi ý nội dung gốc từ metadata qua Ollama; chuyển MP4 hợp lệ sang Android qua ADB; nhập TikTok Analytics CSV ở màn hình riêng; hướng dẫn bàn giao.
- Chưa có: liên kết từng video Content Queue với thống kê follower theo các lần đo; Phân tích tăng trưởng đầy đủ; AI chấm điểm tiềm năng thu hút người theo dõi được kiểm nghiệm; pipeline tự thu thập mọi Facebook/TikTok; xác minh TikTok đã xuất bản qua API; tự động bấm Đăng TikTok.
- Mốc đã kiểm tra trước đó: 16 bài unittest và CI vượt qua ở bản Content Queue. Không được nói đã thử trực tiếp trên máy Windows hoặc điện thoại người dùng nếu chưa có bằng chứng.
- Cập nhật ngoài S1 ngày 24/12/2026: một nút khởi động; sau đó bổ sung màn hình Cài đặt cho kết nối hiện có và chia tab các màn hình dài. Xem nhật ký dưới đây để phân biệt thay đổi mã với kết quả kiểm thử/merge.
- Điện thoại: người dùng muốn đăng TikTok trực tiếp bằng điện thoại Android của mình (đã mô tả là Real Mi/Redmi Note 13); máy tính chỉ chuẩn bị/chuyển file. Phải nhận diện model bằng ADB, không giả định chắc chắn.
- Repository là PUBLIC: TUYỆT ĐỐI không commit API key, token, .env, database cá nhân, video có bản quyền, caption riêng tư, log cá nhân hay thông tin nhạy cảm.

## 1. LỊCH TỔNG THỂ (CÁC MỐC DỰ KIẾN)

Các tuần tính từ thứ Hai đến Chủ Nhật theo giờ Việt Nam. Các mốc được đề xuất để lập kế hoạch; không phải việc đã được đặt lịch tự chạy.

| Mã | Giai đoạn | Thời gian dự kiến | Phụ thuộc | Trạng thái tại 24/12/2026 |
|---|---|---|---|---|
| S0 | Đối chiếu hiện trạng và chuẩn bị dữ liệu/thiết bị | 24–27/12/2026 | main + Windows + Android khi có | CHƯA BẮT ĐẦU |
| S1 | Theo dõi tăng trưởng V1 | 28/12/2026–10/01/2027 | Content Queue (đã có) | CHƯA BẮT ĐẦU |
| S2 | Phân tích tăng trưởng | 11–17/01/2027 | S1 nghiệm thu | CHƯA BẮT ĐẦU |
| S3 | Radar phát hiện xu hướng | 18–31/01/2027 | S0 + Radar hiện tại | CHƯA BẮT ĐẦU |
| S4 | AI chấm điểm tiềm năng thu hút người theo dõi | 01–07/02/2027 | S1, S2; dữ liệu đủ tin cậy | CHƯA BẮT ĐẦU |
| S5 | Công cụ sáng tạo nội dung bằng AI | 08–21/02/2027 | Content Queue + Ollama tùy chọn | CHƯA BẮT ĐẦU |
| S6 | Trợ lý đăng video trên Android V2 | 22–28/02/2027 | Content Queue, có máy Android để test cuối | CHƯA BẮT ĐẦU |
| S7 | Tối ưu tăng trưởng | 01–14/03/2027 | S1–S6; dữ liệu đã đăng thật | CHƯA BẮT ĐẦU |
| S8 | Kiểm thử tích hợp, dọn code và ổn định phát hành | 15–21/03/2027 | S1–S7 đã nghiệm thu | CHƯA BẮT ĐẦU |

**Quy tắc điều chỉnh lịch:** nếu đến hạn nhưng chưa có dữ liệu kênh hoặc chưa có thiết bị Android thực, giai đoạn tương ứng phải ghi BLOCKED. Không bịa kết quả hoặc bỏ điều kiện nghiệm thu để chạy theo ngày. Giai đoạn sau có thể lập thiết kế nhưng không nên gộp tính năng phụ thuộc dữ liệu chưa có.

## 2. TIÊU CHUẨN CHUNG CHO TỪNG GIAI ĐOẠN

Một giai đoạn đạt (DONE) khi và chỉ khi:
- Đúng phạm vi được chủ dự án giao, không gộp tính năng ngoài kế hoạch.
- Có tiêu chí nghiệm thu theo dữ liệu thật hoặc bộ dữ liệu kiểm thử hợp lệ; không lấy hình minh họa làm bằng chứng chạy thật.
- SQLite cũ/CSV cũ tương thích hoặc có cơ chế nâng cấp an toàn đã được kiểm thử.
- Có unittest cho lỗi quan trọng và chạy toàn bộ test: python -m unittest discover -s tests -v.
- Kiểm tra cú pháp: python -m compileall -q .; GitHub Actions của commit cuối cùng PASS.
- Kiểm tra secret/public repo và quyền nguồn media; không được tự ý tải/repost video không được phép.
- Tạo branch + PR ghi rõ phạm vi, test, thay đổi DB, giới hạn chưa kiểm tra; chủ động xem diff rồi mới merge main.
- Cập nhật DEVELOPMENT_ROADMAP.md (trạng thái, thực tế, commit, test, phần chưa làm) và PROJECT_HANDOFF.md nếu có thay đổi kỹ thuật; README khi cách dùng đổi.
- Thiết bị cần test vật lý thì ghi CHƯA XÁC MINH THIẾT BỊ cho đến khi người dùng xác nhận, ngay cả khi unit test xanh.

Các trạng thái được phép ghi vào bảng kế hoạch: CHƯA BẮT ĐẦU / ĐANG LÀM / BLOCKED / ĐÃ GỘP CHỜ NGHIỆM THU / DONE. Không dùng DONE nếu chưa có bằng chứng tối thiểu.

## 3. KẾ HOẠCH CHI TIẾT TỪNG GIAI ĐOẠN

### S0 — Đối chiếu hiện trạng, kiểm tra máy và dữ liệu
**Dự kiến:** 24–27/12/2026. **Ưu tiên:** P0. **Nhánh:** không cần viết code nếu không phát hiện lỗi.

Đầu việc:
1. Lấy mã nguồn main và kiểm tra README, PROJECT_HANDOFF.md, test, GitHub Actions; ghi SHA hiện tại.
2. Chạy cài đặt trên Windows, kiểm tra dashboard mở được và SQLite cũ được nhận dạng.
3. Kiểm tra YouTube API key hoạt động nếu người dùng có key; không đưa key lên GitHub.
4. Kiểm tra ADB với điện thoại thật nếu có; xác nhận chỉ chuyển file, không tự đăng.
5. Xác định nguồn TikTok Analytics người dùng thật sự xuất được: có hay không số follower được quy cho từng video. Nếu thiếu, ghi nhận giới hạn trước S1.

**Đầu ra:** biên bản smoke test (máy, phiên bản, kết quả, lỗi, URL commit) ghi trong phần Nhật ký ở cuối file; không tạo thêm tool chỉ để ghi biên bản.

**Nghiệm thu:** biết thành phần nào đã xác minh thực tế và thành phần nào chưa, không nhầm demo/logic test với thử nghiệm phần cứng.

### S1 — Theo dõi tăng trưởng V1 (làm ĐẦU TIÊN khi tiếp tục phát triển)
**Dự kiến:** 28/12/2026–10/01/2027. **Ưu tiên:** P0. **Nhánh gợi ý:** feat/growth-tracker-v1.

**Vấn đề:** Content Queue hiện lưu video đã đăng nhưng phần CSV TikTok không gắn kết từng video với hàng đợi và không lưu lịch sử các lần đo. Không biết video nào tạo follower.

**Phạm vi bắt buộc:**
1. Sử dụng bảng content_queue đang có; không thay thế hay làm mất dữ liệu.
2. Thêm MỘT bảng SQLite tối thiểu tiktok_metrics để lưu queue_item_id, observed_at, views, follower count nếu có, profile_visits nếu có, và thông tin nguồn/cách hiểu số liệu khi cần. Chỉ sử dụng thêm trường thật sự cần.
3. Chỉ cho nhập thống kê cho hàng đợi đã đánh dấu posted, đã có TikTok URL hợp lệ; bảo vệ quan hệ FK.
4. Cung cấp form nhập thủ công và nhập CSV có cấu trúc rõ, thông báo lỗi từng hàng; không lặp bản ghi khi tải lại cùng dữ liệu.
5. CẦN PHÂN BIỆT số liệu tích lũy (cumulative) và số liệu theo khoảng thời gian (period). Không cộng các snapshot tích lũy của cùng một video thành tổng mới. Khuyến nghị V1 chỉ nhận snapshot tích lũy đã xác định nguồn; hỗ trợ nguồn khác khi có yêu cầu thật.
6. Nếu TikTok không cung cấp followers từ một video cụ thể, lưu NULL/thiếu dữ liệu — tuyệt đối không ước tính từ tổng follower toàn kênh và không tự thay bằng 0.
7. Hiển thị bảng theo video: link, chủ đề, ngày đăng, view gần nhất, followers trực tiếp (nếu có), follow/1.000 view (chỉ tính khi đủ đầu vào), thời điểm ghi nhận và trạng thái thiếu dữ liệu.
8. Đảm bảo link từ Content Queue đến Theo dõi tăng trưởng và quay lại, không cần màn hình mới nếu có thể đặt nội dung vào phần Phân tích TikTok đang có.

**Tệp dự kiến sửa:** core.py, dashboard.py, ui_helpers.py, tests/; README.md + PROJECT_HANDOFF.md khi giao diện/DB đổi. Không thêm thư viện.

**Kiểm thử bắt buộc:** DB cũ vẫn đọc được; migration idempotent; đúng khóa ngoại; 2 snapshot không cộng dồn; import trùng không nhân đôi; số âm/URL sai bị từ chối; thiếu follower thì KPI không hiển thị số giả; tính follower/1000 đúng với dữ liệu hợp lệ.

**Nghiệm thu:** chọn một video posted trong Content Queue, nhập dữ liệu 2 lần, nhìn thấy lần ghi mới nhất và KPI đúng; dữ liệu cũ vẫn nguyên.

**Không làm:** machine learning, bot lấy analytics TikTok vượt quyền, thay Viral Score, tự đăng TikTok.

### S2 — Phân tích tăng trưởng
**Dự kiến:** 11–17/01/2027. **Ưu tiên:** P0. **Nhánh:** feat/growth-analytics.

**Phạm vi:** nhóm số liệu theo topic và series đã ghi, xem 7/30 ngày, xếp hạng video theo follow/1.000 view, điểm truy cập hồ sơ nếu có, xuất báo cáo CSV. Tổng có trọng số = tổng follow hợp lệ / tổng view tương ứng × 1.000, KHÔNG lấy trung bình số học các tỷ lệ video. Một video thiếu follower không được tính là 0.

**Chú ý 7/30 ngày:** không gọi lifetime view là view phát sinh trong 7/30 ngày. Chỉ tính delta trong cửa sổ khi có snapshot phù hợp; nếu chỉ có tổng tích lũy thì ghi rõ “số liệu mới nhất của các video đăng trong kỳ” hoặc “chưa đủ mốc đo”.

**Tệp:** ui_helpers.py, dashboard.py, tests/. Chỉ chỉnh core.py nếu đã chứng minh cần truy vấn mới.

**Nghiệm thu:** dữ liệu thử có đủ trường hợp số thiếu, zero-view, nhiều lần đo, nhiều nhóm; mọi số tổng và khoảng thời gian giải thích được bằng query/logic.

### S3 — Radar phát hiện xu hướng
**Dự kiến:** 18–31/01/2027. **Ưu tiên:** P1. **Nhánh:** feat/smart-trend-radar.

**Phạm vi:** cải thiện tìm kiếm/cập nhật video YouTube bằng API hiện tại; lọc trùng cùng ID, gần trùng tiêu đề trong phạm vi dữ liệu hợp lệ; ưu tiên video có 2–3 lần đo thực; theo dõi nguồn/kênh và các cảnh báo rõ ràng. Có thể giữ danh sách nguồn/keyword bằng cấu hình đơn giản hiện tại; không tạo dịch vụ mới.

**Chú ý:** không coi video ngắn 180 giây là chắc chắn YouTube Short; không so sánh tuyệt đối view giữa Facebook và YouTube khi định nghĩa khác nhau; không hứa xác minh trùng toàn TikTok; tôn trọng quota và thời hạn giữ dữ liệu API.

**Tệp:** youtube_collector.py, scoring.py, dashboard.py, tests/; tối đa hóa tái sử dụng hàm hiện tại.

**Nghiệm thu:** không nhân đôi video; điểm và độ tin cậy rõ nguồn; dưới dữ liệu mô phỏng, danh sách top vẫn giải thích được; test quota/retry/độ tươi phù hợp.

### S4 — AI chấm điểm tiềm năng thu hút người theo dõi
**Dự kiến:** 01–07/02/2027. **Ưu tiên:** P1. **Nhánh:** feat/follow-score.

**Phạm vi:** thêm chỉ số xếp hạng tiềm năng tăng follower riêng với Viral Score. Đầu vào dựa trên hiệu suất thật của kênh (nếu được ghi nhận), độ phù hợp chủ đề, khả năng phát triển series và độ tin cậy. Bản đầu nên là heuristic có trọng số minh bạch; chỉ huấn luyện mô hình thống kê khi có đủ dữ liệu và so sánh tốt hơn baseline.

**Điều kiện chặn:** nếu số video có số follower quy thuộc hợp lệ còn ít hoặc thiên lệch quá lớn, hiển thị “điểm định hướng, chưa được hiệu chỉnh”, không phát biểu như dự báo chính xác. Không cam kết có thể kiếm được bao nhiêu follower.

**Tệp:** scoring.py và ui_helpers.py nếu cần, dashboard.py, tests/.

**Nghiệm thu:** Viral Score cũ vẫn hoạt động; Follow Score không phụ thuộc dữ liệu giả; thử nghiệm trên phần dữ liệu lịch sử không dùng để chỉnh trọng số; thiếu dữ liệu vẫn xử lý đúng.

### S5 — Công cụ sáng tạo nội dung bằng AI
**Dự kiến:** 08–21/02/2027. **Ưu tiên:** P1. **Nhánh:** feat/content-studio.

**Phạm vi:** nâng cấp ai_ideas.py (đang có Ollama) để tạo hook, kịch bản ngắn 15–60 giây, caption, CTA theo series và ý tưởng gốc; chọn đúng MỘT phương án rồi lưu vào Content Queue; sửa lại trước khi lưu. Tạo nội dung từ metadata/xu hướng chung, KHÔNG tự xem/tải lại clip người khác hoặc chép nguyên lời thoại.

**Thiết kế:** tận dụng prompt/hàm hiện tại; tách tối thiểu phần format/validation nếu thực sự cần. Không thêm chatbot framework, agent, vector DB, pipeline video AI.

**Tệp:** ai_ideas.py, dashboard.py, có thể core.py (nếu phải lưu thêm trường), tests/.

**Nghiệm thu:** output có thể chỉnh/sao chép; quá trình lưu không sinh nhiều bản ghi; lỗi Ollama không làm hỏng Content Queue; không có quyền media thì chỉ dùng ý tưởng chung.

### S6 — Trợ lý đăng video trên Android V2
**Dự kiến:** 22–28/02/2027. **Ưu tiên:** P1. **Nhánh:** feat/android-publishing-v2.

**Phạm vi:** từ Content Queue chọn mục ready, kiểm tra video MP4 có quyền; xác nhận thiết bị ADB, chuyển video + caption, thông báo đường dẫn và lỗi; chỉ cập nhật transferred sau thao tác thực sự thành công. Phải tránh các lần chuyển trùng không cần thiết nếu cùng nội dung/thiết bị, nhưng không được xóa file của người dùng ngoài ý muốn.

**Giới hạn:** người dùng vẫn phải bấm Đăng trong ứng dụng TikTok Android; sau đó tự nhập link TikTok để xác nhận posted. Không xây auto-click, không đổi sang web posting.

**Tệp:** android_publisher.py, dashboard.py, core.py chỉ nếu cần, tests/.

**Nghiệm thu:** test logic ADB mock + test thực với điện thoại khi người dùng có mặt; thiết bị unauthorized/offline, nhiều điện thoại, ngắt USB, file trùng, file lỗi đều có thông báo đúng. Không tuyên bố đã đăng nếu chỉ mới chuyển file.

### S7 — Tối ưu tăng trưởng
**Dự kiến:** 01–14/03/2027. **Ưu tiên:** P2. **Nhánh:** feat/growth-optimization.

**Phạm vi:** báo cáo vận hành theo tuần từ dữ liệu đã có, tối đa 3 chủ đề nên ưu tiên, 3 ý tưởng thử nghiệm tiếp theo và video cần kiểm tra lại. Liên kết trực tiếp sang Content Queue; hiển thị cơ sở dữ liệu và độ tin cậy đằng sau từng gợi ý.

**Điều kiện chặn:** nếu dữ liệu thiếu, đề xuất thu thập dữ liệu thay vì bịa “chủ đề thắng”. Chỉ viết logic thống kê/rule đơn giản trước; không tự thêm ML/recommendation service.

**Tệp:** dashboard.py, ui_helpers.py, tests/; scoring.py chỉ nếu thay đổi có chứng minh.

**Nghiệm thu:** mỗi gợi ý có thể kiểm tra nguồn số; không có dữ liệu thì không ra bảng xếp hạng giả; thao tác thêm một ý tưởng phù hợp vào queue hoạt động.

### S8 — Kiểm tra tích hợp và ổn định
**Dự kiến:** 15–21/03/2027. **Ưu tiên:** P0 cho chất lượng. **Nhánh:** fix/release-hardening nếu có lỗi, không tạo nhánh nếu không sửa.

**Phạm vi:** chạy full test + CI; smoke test Windows; thử SQLite có dữ liệu cũ và dữ liệu mới; nhập CSV sai/thiếu; thử ADB trên Android thực; kiểm tra chỉ số và label UI, secret scan, tài liệu cài đặt mới. Dọn code chết và import thừa nếu phát hiện; không refactor toàn bộ cho đẹp mắt.

**Nghiệm thu:** mọi luồng cốt lõi chạy đạt, không mất dữ liệu, lỗi được ghi rõ, tài liệu hiện trạng và roadmap khớp main. Những phần chưa thể kiểm chứng được ghi minh bạch là chưa kiểm chứng.

## 4. QUY TẮC ƯU TIÊN VÀ PHỤ THUỘC

- Bước phát triển TIẾP THEO: **S1 — Theo dõi tăng trưởng V1**, không viết đồng thời S4/S5/S7.
- S2 cần số liệu S1; S4 cần số liệu S1/S2 để đánh giá; S7 cần dữ liệu thực và các luồng đã triển khai.
- S3 có thể thiết kế riêng nhưng không gây chậm S1, S2.
- S6 phụ thuộc việc tiếp cận điện thoại Android để nghiệm thu cuối.
- Bản phát hành chỉ được gắn nhãn hoàn thiện khi có bằng chứng; CI xanh chưa chứng minh trải nghiệm trên điện thoại thực.

## 5. QUY TẮC GIT/GITHUB, MÃ NGUỒN, CƠ SỞ DỮ LIỆU, BẢO MẬT

### Quy trình mỗi PR
1. Cập nhật main, xem mã nguồn và đường đi của dữ liệu.
2. Tạo 1 branch/1 giai đoạn. Tên nhánh ở mục chi tiết chỉ là gợi ý.
3. Viết code nhỏ nhất giải quyết yêu cầu; nếu phải thêm dependency hoặc bảng DB, ghi lý do vào PR.
4. Viết test trước hoặc cùng lúc sửa; xác minh hành vi cũ không hỏng.
5. Chạy: python -m unittest discover -s tests -v; python -m compileall -q ..
6. Đọc diff; kiểm tra dữ liệu nhạy cảm, URL, nguồn media, dữ liệu người dùng.
7. Mở PR; chỉ gộp vào main khi CI của SHA mới nhất PASS và mergeable; không force-push main.
8. Cập nhật ghi chú lịch/thực tế và tài liệu bàn giao trong chính PR.
9. Sau merge xác nhận commit main, tệp và trạng thái thật rồi mới báo hoàn thành.

### Lưu ý về cơ sở dữ liệu
- Không xóa/làm lại database đang có; migration phải idempotent và có test DB cũ.
- Lưu timestamp có timezone rõ; tránh đếm lặp snapshot.
- NULL = không có dữ liệu; 0 = đã đo và bằng không. Không tự biến NULL thành 0 trong KPI.
- Chỉ tổng hợp các quan sát cùng định nghĩa đo; dữ liệu nền tảng khác nhau cần được gắn nhãn.

### Đặc biệt với Android và bản quyền
- Không tự động đăng/click TikTok; không coi transferred = posted.
- Không tải/repost nguồn YouTube, Facebook khi không có quyền; không “né trùng” bằng lật video, xóa watermark, đổi tốc độ.
- Không commit .env, token, điện thoại serial, dữ liệu riêng của kênh, file media hoặc log cá nhân lên repo public.

## 6. MẪU NHẬT KÝ THỰC HIỆN (CẬP NHẬT MỖI LẦN LÀM)

Thêm một dòng thực tế sau mỗi phiên/PR vào bảng bên dưới. Không tự sửa ngày thực hiện thành ngày dự kiến.

| Ngày thực tế | Giai đoạn | Trạng thái | PR/commit | Kiểm thử / bằng chứng | Việc còn lại hoặc chặn |
|---|---|---|---|---|---|
| 24/12/2026 | Lập kế hoạch phát triển | TÀI LIỆU ĐƯỢC LẬP | Sẽ ghi commit tài liệu khi gộp | Đối chiếu main + PROJECT_HANDOFF.md | Chưa triển khai S0/S1 trong phiên lập kế hoạch này |
| 24/12/2026 | Cài đặt API và chia tab (ngoài S1) | ĐÃ GỘP CHỜ NGHIỆM THU | [PR #5](https://github.com/hoangnam-vb/viral-hunter/pull/5), commit `720b81cd67ca4dc203511bb17c48730a18df67f0` | 38 tests đạt, gồm 4 Streamlit AppTest; compileall/diff check đạt; [CI Python 3.11/3.13 và PowerShell syntax đạt](https://github.com/hoangnam-vb/viral-hunter/actions/runs/51563123394). | Chưa kiểm thử bằng key/Ollama/Windows/Android thật của người dùng; S1 chưa bắt đầu |

Sau khi bắt đầu một giai đoạn, cập nhật cả cột **Trạng thái** ở bảng LỊCH TỔNG THỂ. Sau khi merge, ghi PR + commit thực tế. Nếu S1 hoàn thành muộn, cập nhật mốc các giai đoạn phụ thuộc một cách minh bạch.

## 7. MẪU LỆNH CHUYỂN QUA CHATGPT KHÁC / CLAUDE (SAO CHÉP ĐỂ DÙNG NGAY)

Bạn là kỹ sư tiếp quản Viral Hunter AI. Kho mã nguồn: https://github.com/hoangnam-vb/viral-hunter (nhánh main). Hãy đọc theo thứ tự: PROJECT_HANDOFF.md, DEVELOPMENT_ROADMAP.md, README.md, mã nguồn/test của giai đoạn tiếp theo. Mục tiêu kinh doanh là tăng follower TikTok qua quy trình phát hiện xu hướng → nội dung gốc → Content Queue → chuyển Android → người dùng tự đăng → đo kết quả. BẮT BUỘC KHÔNG CODE THỪA: sửa ít nhất, không thêm dependency, module, abstraction hay tính năng chưa cần, không làm mất dữ liệu cũ, không phá đăng Android. Hãy đọc bảng trạng thái trong DEVELOPMENT_ROADMAP.md để xác định giai đoạn tiếp theo; hiện tại S1 Theo dõi tăng trưởng V1 là ưu tiên. Chỉ bắt đầu giai đoạn tôi giao, triển khai branch và PR, chạy unit test/CI, kiểm tra secret và bản quyền, gộp main khi đạt, sau đó cập nhật hai tài liệu và ghi bằng chứng nghiệm thu. Không tuyên bố đã làm nếu chưa kiểm tra.

## 8. CÁCH DUY TRÌ TÀI LIỆU Ở MỌI PHIÊN SAU

- Dùng GitHub main làm nguồn sự thật thay vì bộ nhớ của một tài khoản AI; tài khoản Claude cần được cấp quyền đọc repository, hoặc tải ZIP nếu không thể kết nối.
- Đầu phiên: xác minh main SHA và bảng trạng thái; không giả định rằng các giai đoạn đã được hoàn thành chỉ vì đã qua ngày dự kiến.
- Cuối phiên có thay đổi: ghi đúng việc đã làm, test thật, PR, commit, lỗi còn lại; không viết lại lịch sử theo suy đoán.
- Nếu có quyết định đổi tính năng, đổi số tuần hoặc đổi thứ tự: sửa file roadmap và giải thích lý do tại Nhật ký; không tự ý thực hiện giai đoạn chưa được giao.
- Khi PROJECT_HANDOFF.md khác mã nguồn, ưu tiên kiểm tra mã nguồn, test và cập nhật tài liệu; không che giấu chênh lệch.

**Kết luận vận hành:** Bắt đầu bằng S1 Theo dõi tăng trưởng V1; mọi nâng cấp sau phải giúp chứng minh video/ý tưởng nào thực sự tăng follower. Hạn chế tối đa mã nguồn không cần thiết.


## Nhật ký bổ sung: khởi động một nút (24/12/2026)

- Yêu cầu phát sinh ngoài phạm vi S1: thêm `START_VIRAL_HUNTER.bat` và bootstrap Windows tự cài Python/phụ thuộc/ADB, dùng lại môi trường có sẵn và mở Streamlit.
- Không thay đổi thứ tự hoặc trạng thái giai đoạn S0/S1. **S1 Theo dõi tăng trưởng V1 vẫn chưa triển khai** tại thời điểm ghi mục này.
- Điều kiện kết thúc phần khởi động: CI Linux unit tests + PowerShell syntax check đạt; cần smoke test thực trên máy của người dùng trước khi xác nhận một lần nhấp chạy ổn định với USB/Android.
- Giữ nguyên quy tắc **KHÔNG CODE THỪA**, không cài Ollama/mô hình lớn âm thầm và không tự cấp quyền cho điện thoại.

## Nhật ký bổ sung: cài đặt trong phần mềm và chia tab (24/12/2026)

- Yêu cầu riêng của chủ dự án: nhập các API key/cấu hình kết nối ngay trong phần mềm, có hướng dẫn chi tiết và chia tab các màn hình dài.
- `Cài đặt` gồm YouTube API, AI Ollama, Android / ADB, Facebook & TikTok. YouTube có lưu/thay/xóa key và kiểm tra kết nối; Ollama có URL/model và kiểm tra model; ADB có đường dẫn tùy chọn. Facebook/TikTok hiện dùng CSV/thao tác thủ công, không thêm token cho API chưa tích hợp.
- `app_settings.py` lưu vào `.env` cục bộ, bảo toàn `DB_PATH`/trường khác và áp dụng cấu hình đang chạy. Key không điền sẵn vào UI, thông báo kết nối không lộ key; `.env` bị bỏ qua bởi Git nhưng không mã hóa. `settings_page.py` giữ hướng dẫn và liên kết chính thức.
- Sáu màn hình của dashboard được chia tab theo công việc; không thêm dependency, schema hay dịch vụ mới. Các luồng Content Queue và chuyển Android vẫn giữ ý nghĩa `transferred` khác `posted`.
- PR #5 đã gộp vào main sau khi CI của SHA cuối đạt; bằng chứng kiểm thử và commit nằm trong bảng nhật ký. Chưa xác nhận cài đặt thực tế Windows, API key của người dùng, Ollama của người dùng hoặc điện thoại Android thật. **S1 Theo dõi tăng trưởng V1 vẫn CHƯA BẮT ĐẦU**.


## 2026-12-24 — Một BAT duy nhất

- Chỉ giữ `START_VIRAL_HUNTER.bat` ở thư mục gốc; bỏ bốn BAT cũ. Các hướng dẫn lịch sử nhắc đến BAT cũ đã được thay thế bởi quy trình này.
- Quét YouTube: Cài đặt → YouTube API → Quét YouTube ngay; kiểm tra Android trong Dashboard. Lịch Task Scheduler cũ cần đổi sang `START_VIRAL_HUNTER.bat --scan` (sau lần khởi động đầu tiên).
- Không thêm thư viện hoặc thay đổi database. Phạm vi độc lập với S1. Nghiệm thu: một BAT, mở Dashboard, quét và kiểm tra Android từ giao diện. Kiểm thử Windows thực tế còn chờ; PR/CI cần xác minh trước merge.

## Chẩn đoán hệ thống V1 · 24/12/2026 · Chờ nghiệm thu

Nhánh `feat/system-diagnostics`, mã triển khai `2ccde62` trên main `8df4145`. Tập trung kiểm tra
dịch vụ, môi trường và sự cố từ launcher tới Dashboard. Sáu tab, log cục bộ có xoay vòng và
báo cáo hỗ trợ đã có trong nhánh cục bộ. Không thay đổi schema hoặc triển khai Theo dõi tăng trưởng.

50/50 test đạt trên Linux Python 3.12, gồm 38 test gốc. [PR #9](https://github.com/hoangnam-vb/viral-hunter/pull/9) đã mở. CI đạt trên 90fcde4. Tiếp theo cần chạy Windows và thiết bị Android
thật, kiểm tra hiển thị desktop/mobile và chỉ merge khi được phép. Xem README.md để sử dụng và
mục cuối PROJECT_HANDOFF.md để đối chiếu tệp, kiến trúc và các giới hạn.

Bổ sung ngày 24/12/2026 trong PR #9. Trung tâm lỗi tìm trên các bản log còn lưu,
lọc riêng sự cố API và tải chi tiết JSON. Đã kiểm thử cục bộ 53/53, cần xác minh trên máy thật.

24/12/2026 · Sửa lỗi in tiến độ quét YouTube trên đầu ra CP1252, liên kết lỗi quét với
mã tác vụ. 56 test đạt cục bộ. Cần kiểm tra lại trên Windows với cấu hình người dùng.
