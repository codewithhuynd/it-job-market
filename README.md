# Phân tích thị trường việc làm CNTT

Đồ án cuối kỳ môn **Lập trình Python (COMP1804)**.

Ứng dụng web (Streamlit) thu thập tin tuyển dụng ngành CNTT từ nhiều nguồn (bộ dữ liệu có sẵn, API,
scraping), làm sạch và lưu vào SQLite, sau đó thống kê vị trí, kỹ năng, mức lương, địa điểm và cấp bậc
cho thị trường **Việt Nam** và **Remote quốc tế**.


## Thành viên

| Thành viên | MSSV | Phụ trách |
|---|---|---|
| Nguyễn Đức Huy | | Thu thập và làm sạch dữ liệu, scraping, trang Cập nhật dữ liệu |
| Trần Quang Huy | | Cơ sở dữ liệu, đăng nhập, trang Quản lý |
| Lê Đình Hòa | | Thống kê, biểu đồ, báo cáo HTML |
| Nguyễn Lê Ngọc Duy | | Giao diện, kiểm thử, deploy |

## Chức năng

Đăng nhập bằng tài khoản, phân quyền **admin** và **user**. Thanh bên có bộ chọn thị trường
(Việt Nam / Remote quốc tế / Tất cả) áp dụng cho các trang Khám phá.

**Khám phá** (mọi người dùng)

- **Tổng quan**: số tin, số công ty, lương trung vị; biểu đồ theo vị trí, thành phố, cấp bậc; xuất báo cáo HTML
- **Tìm việc**: lọc theo từ khóa, kỹ năng, thành phố, cấp bậc, mức lương, nguồn dữ liệu; tải kết quả CSV / Excel
- **Kỹ năng**: kỹ năng được yêu cầu nhiều nhất, kỹ năng theo từng vị trí, lương theo kỹ năng

**Quản trị** (chỉ admin)

- **Quản lý dữ liệu**: thêm, sửa, xóa tin tuyển dụng (từng tin hoặc nhiều tin), quản lý kỹ năng và tài khoản
- **Cập nhật dữ liệu**:
  - lấy tin từ API Jobicy / Remotive (Remotive giới hạn 4 lần/ngày)
  - scrape tin mới từ ITviec / TopDev, có thanh tiến trình
  - tải lên file CSV / Excel theo mẫu
  - xem lịch sử các lần cập nhật

## Công nghệ

Python 3.10+, Streamlit, pandas, NumPy, Plotly, SQLite, requests, BeautifulSoup, bcrypt, Jinja2,
openpyxl, huggingface_hub, pytest

## Cài đặt và chạy

```bash
# 1. Tạo và bật môi trường ảo
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

# 2. Cài thư viện
pip install -r requirements.txt

# 3. Chạy ứng dụng (mở http://localhost:8501)
python -m streamlit run app.py
```

Lần chạy đầu, ứng dụng tự tạo `data/jobs.db` từ các file trong `data/raw/`. Khi có file dữ liệu gốc mới
hơn cơ sở dữ liệu, ứng dụng tự nạp lại.

**Tài khoản mặc định:** `admin` / `admin123` (quản trị) · `user` / `user123` (người dùng).
Có thể đổi mật khẩu mặc định bằng biến môi trường `ADMIN_PASSWORD`, `USER_PASSWORD` trước khi tạo CSDL.

### Nạp dữ liệu bằng dòng lệnh

```bash
python -m src.pipeline --reset               # xóa CSDL cũ, nạp lại toàn bộ từ data/raw
python -m src.pipeline --api --tag python    # lấy thêm tin từ API Jobicy + Remotive
python -m src.pipeline --scrape --limit 100  # scrape tin mới từ ITviec + TopDev
python -m src.pipeline --download-vietjobs   # tải lại bản đầy đủ VietJobs từ HuggingFace
```

### Kiểm thử

```bash
python -m pytest -q
```

## Dữ liệu

| Nguồn | Cách lấy | Ghi chú |
|---|---|---|
| [IT-Job-Posting](https://github.com/SonPhatTranDeveloper/IT-Job-Posting) | File CSV | Tin IT từ LinkedIn, ITviec, TopCV (~2.460 tin sau làm sạch) |
| [job-scraper](https://github.com/La1do/job-scraper) | File CSV | Tin CareerViet, ITviec, TopCV, có lương (~290 tin CNTT) |
| [VietJobs](https://huggingface.co/datasets/dinhieufam/VietJobs) | HuggingFace | Tin TopCV 2025, giấy phép MIT (~1.950 tin) |
| [Jobicy](https://github.com/Jobicy/remote-jobs-api), [Remotive](https://github.com/remotive-com/remote-jobs-api) | API, không cần key | Việc làm remote quốc tế |
| [ITviec](https://itviec.com), [TopDev](https://topdev.vn) | Scraping | Đọc sitemap, lấy dữ liệu JSON-LD `JobPosting` |

Mỗi lần gọi API hoặc scrape, kết quả thô được lưu thành file JSON có dấu thời gian trong
`data/raw/api/` và `data/raw/scrape/`, nên CSDL luôn có thể dựng lại từ đầu.

Khi scrape, chương trình kiểm tra `robots.txt`, chờ giữa các lần tải trang (mặc định 2 giây) và bỏ qua
link đã có trong CSDL hoặc đã tải trước đó.

**Các bước làm sạch** (`src/processing/`):

1. Bỏ tin thiếu tiêu đề, tin không phải CNTT, tin trùng (trong cùng nguồn và giữa các nguồn)
2. Đổi lương về **triệu VND/tháng** (1 USD = 26.000 VND), loại giá trị bất thường
3. Chuẩn hóa thành phố (Hà Nội, TP.HCM, Đà Nẵng, Remote, tỉnh khác) và cấp bậc (Intern → Manager)
4. Tách kỹ năng từ tiêu đề và mô tả bằng regex

Thống kê từng bước được ghi vào `data/processed/quality_report.json`.

## Cơ sở dữ liệu

SQLite, 6 bảng (chi tiết trong [src/db/schema.sql](src/db/schema.sql)):

| Bảng | Nội dung |
|---|---|
| `jobs` | Tin tuyển dụng |
| `companies` | Công ty |
| `skills` | Danh mục kỹ năng |
| `job_skills` | Tin nào yêu cầu kỹ năng nào (quan hệ nhiều - nhiều) |
| `users` | Tài khoản, mật khẩu mã hóa bằng bcrypt |
| `etl_runs` | Lịch sử mỗi lần nạp / thu thập dữ liệu |

## Cấu trúc thư mục

```text
app.py                  Điểm vào ứng dụng, điều hướng và phân quyền trang
views/                  Các trang: login, dashboard, search, skills, manage, update_data
src/collect/            Đọc bộ dữ liệu, gọi API, scraping, đọc file tải lên
src/processing/         Làm sạch dữ liệu, tách kỹ năng
src/db/                 Schema, kết nối, JobRepository (thêm/sửa/xóa/tìm kiếm)
src/analysis/stats.py   Các hàm thống kê
src/auth.py             Đăng nhập, quản lý tài khoản
src/report.py           Xuất báo cáo HTML (template trong templates/)
src/ui.py               Hàm dùng chung cho giao diện
src/pipeline.py         Chạy toàn bộ quá trình nạp dữ liệu
tests/                  Kiểm thử (pytest)
data/raw/               Dữ liệu gốc (CSV, JSON từ API và scrape)
data/processed/         Dữ liệu sau làm sạch, báo cáo chất lượng 
```

## Deploy

Ứng dụng chạy trên Streamlit Community Cloud. Đặt mật khẩu tài khoản mặc định trong phần **Secrets**:

```toml
ADMIN_PASSWORD = "..."
USER_PASSWORD = "..."
```

