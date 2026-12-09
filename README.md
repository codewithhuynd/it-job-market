# Phân tích thị trường việc làm CNTT

Đồ án cuối kỳ môn **Lập trình Python (COMP1804)**.

Ứng dụng thu thập tin tuyển dụng ngành CNTT, làm sạch dữ liệu, lưu vào cơ sở dữ liệu SQLite và
hiển thị thống kê về vị trí tuyển dụng, kỹ năng, mức lương, địa điểm trên web (Streamlit).

**Link demo:** 

## Thành viên

| Thành viên | MSSV | Phụ trách |
|---|---|---|
| Nguyễn Đức Huy | | Thu thập và làm sạch dữ liệu |
| Trần Quang Huy | | Cơ sở dữ liệu, đăng nhập |
| Lê Đình Hòa | | Phân tích, biểu đồ |
| Nguyễn Lê Ngọc Duy | | Giao diện, kiểm thử, deploy |

## Chức năng

- Đăng nhập, phân quyền **admin** và **user**
- **Dashboard**: số tin, số công ty, lương trung vị, biểu đồ theo vị trí, thành phố, cấp bậc; xuất báo cáo HTML
- **Tìm kiếm**: lọc theo từ khóa, kỹ năng, thành phố, cấp bậc, mức lương; tải kết quả CSV / Excel
- **Kỹ năng**: kỹ năng được yêu cầu nhiều nhất, kỹ năng theo từng vị trí, lương theo kỹ năng
- **Quản lý tin** (admin): thêm, sửa, xóa tin tuyển dụng, quản lý kỹ năng và tài khoản
- **Cập nhật dữ liệu** (admin): lấy tin mới từ API, nhập file CSV, xem lịch sử thu thập

## Công nghệ

Python 3.10+, Streamlit, pandas, NumPy, Plotly, SQLite, requests, BeautifulSoup, bcrypt, Jinja2, pytest

## Cài đặt và chạy

```bash
# 1. Tạo và bật môi trường ảo
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

# 2. Cài thư viện
pip install -r requirements.txt

# 3. Tạo cơ sở dữ liệu và nạp dữ liệu
python -m src.pipeline --reset

# 4. Chạy ứng dụng (mở http://localhost:8501)
python -m streamlit run app.py
```

Chạy kiểm thử: `python -m pytest -q`

**Tài khoản demo:** `admin` / `admin123` (quản trị) · `user` / `user123` (người dùng)

## Dữ liệu

| Nguồn | Mô tả | Số tin dùng |
|---|---|---|
| [IT-Job-Posting](https://github.com/SonPhatTranDeveloper/IT-Job-Posting) | Tin IT từ LinkedIn, ITviec, TopCV | 2.463 |
| [job-scraper](https://github.com/La1do/job-scraper) | Tin từ CareerViet, ITviec, TopCV (10/2026), có lương | 289 (sau khi lọc tin CNTT) |
| [VietJobs](https://github.com/VinNLP/VietJobs) | Tin TopCV 2025, giấy phép MIT | tải thêm bằng `python -m src.pipeline --download-vietjobs` |
| [Jobicy](https://github.com/Jobicy/remote-jobs-api), [Remotive](https://github.com/remotive-com/remote-jobs-api) | API việc làm remote, không cần key | lấy trong app (trang Cập nhật dữ liệu) |

Dữ liệu gốc để trong `data/raw/`. Các bước xử lý: bỏ tin không phải CNTT, bỏ tin trùng, đổi lương về
**triệu VND/tháng**, chuẩn hóa thành phố và cấp bậc, tách kỹ năng bằng regex. Kết quả từng bước lưu ở
`data/processed/quality_report.json`.

## Cơ sở dữ liệu

SQLite, gồm 6 bảng (chi tiết trong `src/db/schema.sql`):

| Bảng | Nội dung |
|---|---|
| `jobs` | Tin tuyển dụng |
| `companies` | Công ty |
| `skills` | Danh mục kỹ năng |
| `job_skills` | Tin nào yêu cầu kỹ năng nào (quan hệ nhiều - nhiều) |
| `users` | Tài khoản, mật khẩu đã mã hóa bcrypt |
| `etl_runs` | Lịch sử mỗi lần thu thập dữ liệu |

Sơ đồ ERD: `docs/erd.png`

## Cấu trúc thư mục

```text
app.py              Chạy ứng dụng
views/              Các trang giao diện
src/collect/        Đọc dữ liệu, gọi API, scraping
src/processing/     Làm sạch dữ liệu, tách kỹ năng
src/db/             Cơ sở dữ liệu (schema, kết nối, thêm/sửa/xóa/tìm kiếm)
src/analysis/       Thống kê
src/pipeline.py     Chạy toàn bộ quá trình nạp dữ liệu
tests/              Kiểm thử (pytest)
data/raw/           Dữ liệu gốc
```

## Deploy

Ứng dụng deploy trên Streamlit Community Cloud. Mật khẩu tài khoản đặt trong phần **Secrets**
(xem mẫu ở `.streamlit/secrets.toml.example`).

## Ghi chú

- Lương chỉ có ở khoảng 10% số tin, nên thống kê lương chỉ mang tính tham khảo.
- Dữ liệu thêm / sửa trên bản deploy có thể mất khi Streamlit Cloud khởi động lại.
- Công cụ hỗ trợ đã sử dụng: (ghi theo quy định của giảng viên)