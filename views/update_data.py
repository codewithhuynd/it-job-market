import pandas as pd
import streamlit as st

from src.collect.upload import prepare_upload, read_upload, template_csv
from src.pipeline import fetch_api, fetch_scrape, process_and_store
from src.ui import get_connection, get_repo, require_login

require_login(admin=True)
repo = get_repo()
conn = get_connection()

st.title("Cập nhật dữ liệu")
st.caption(f"Hiện có {repo.counts()['jobs']:,} tin trong cơ sở dữ liệu".replace(",", "."))


def scrape_detail(report):
    if "so_link_moi" not in report:
        return ""
    parts = [f"đọc {report['so_link_sitemap']} link trong sitemap, {report['so_link_moi']} link chưa có"]
    for key, label in [("loi_tai_trang", "lỗi tải trang"), ("khong_co_jobposting", "trang không có dữ liệu tin"),
                       ("robots_chan", "bị robots.txt chặn"), ("het_han", "tin đã hết hạn")]:
        if report.get(key):
            parts.append(f"{report[key]} {label}")
    return " – " + ", ".join(parts)


def show_reports(reports):
    for report in reports:
        if "loi" in report:
            st.error(f"{report['nguon']}: lỗi – {report['loi']}")
            continue
        text = (f"{report['nguon']}: {report['so_tin_moi']} tin mới, {report['so_tin_da_co']} tin đã có"
                + scrape_detail(report))
        if report["so_tin_moi"] > 0:
            st.success(text)
        else:
            st.warning(text)
            if report.get("so_link_moi", 1) == 0:
                st.caption("Không có link tin mới: tất cả tin trong sitemap đã có trong CSDL.")
            elif report.get("loi_tai_trang"):
                st.caption("Trang web từ chối yêu cầu (thường do chặn bot hoặc chặn IP máy chủ). "
                           f"Ví dụ lỗi: {report.get('loi_mau', '')}")
            elif report.get("khong_co_jobposting"):
                st.caption("Trang tải được nhưng không có dữ liệu JSON-LD JobPosting "
                           "(có thể là trang chặn bot hoặc trang web đã đổi cấu trúc).")
            elif report.get("so_dong_ban_dau", 0) > 0:
                st.caption("Các tin lấy về bị loại khi làm sạch hoặc trùng tin đã có – xem chi tiết bên dưới.")
    with st.expander("Chi tiết làm sạch"):
        st.dataframe(pd.DataFrame(reports), width="stretch")


tab_api, tab_scrape, tab_upload, tab_history = st.tabs(
    ["API Jobicy/Remotive", "Scrape ITviec/TopDev", "Tải file lên", "Lịch sử cập nhật"])

with tab_api:
    st.write("Lấy tin việc làm IT **remote quốc tế** mới nhất từ API công khai của Jobicy và Remotive.")
    calls_today = conn.execute(
        "SELECT COUNT(*) FROM etl_runs WHERE source = 'remotive' AND date(run_at) = date('now', 'localtime')"
    ).fetchone()[0]
    st.info(f"Remotive chỉ cho gọi tối đa 4 lần/ngày. Hôm nay đã gọi {calls_today}/4 lần.")
    tag = st.text_input("Từ khóa (để trống = tất cả)", placeholder="python, data, java...")
    if st.button("Lấy tin từ API", type="primary", icon=":material/cloud_download:", disabled=calls_today >= 4):
        with st.spinner("Đang gọi API..."):
            show_reports(fetch_api(tag=tag.strip()))

with tab_scrape:
    st.write("Lấy tin **mới** đăng trên ITviec và TopDev: đọc sitemap, mở từng trang tin và lấy dữ liệu "
             "JSON-LD. Có kiểm tra robots.txt và nghỉ 2 giây giữa mỗi trang, nên khá chậm.")
    limit = st.number_input("Số link tin tối đa mỗi trang", min_value=5, max_value=500, value=30, step=5)
    st.caption(f"Chỉ tính link tin chưa có trong CSDL. Ước tính tối đa khoảng {round(limit * 2 * 2.5 / 60)} phút "
               "(thường nhanh hơn vì trang web không có nhiều tin mới đến vậy).")
    if st.button("Bắt đầu scrape", type="primary", icon=":material/travel_explore:"):
        bars = {}

        def on_progress(name, done, total):
            if name not in bars:
                bars[name] = st.progress(0.0)
            if total == 0:
                bars[name].progress(1.0, text=f"{name}: không có link tin mới")
            else:
                bars[name].progress(done / total, text=f"{name}: {done}/{total} trang")

        with st.spinner("Đang đọc sitemap và scrape, vui lòng không đóng trang..."):
            st.session_state["scrape_reports"] = fetch_scrape(limit=int(limit), on_progress=on_progress)
    if "scrape_reports" in st.session_state:
        show_reports(st.session_state["scrape_reports"])

with tab_upload:
    st.write("Tải lên file CSV hoặc Excel chứa tin tuyển dụng. Bắt buộc có cột **title**; "
             "các cột khác (company, location_raw, salary_raw, description...) có thì càng tốt.")
    st.download_button("Tải file mẫu (CSV)", template_csv(), icon=":material/download:", file_name="mau_tin_tuyen_dung.csv",
                       mime="text/csv")
    file = st.file_uploader("Chọn file", type=["csv", "xlsx"])
    if file is not None:
        try:
            df = prepare_upload(read_upload(file, file.name))
        except Exception as e:
            st.error(f"Không đọc được file: {e}")
        else:
            st.write(f"File có **{len(df)}** dòng. Xem trước 5 dòng đầu:")
            st.dataframe(df.head(), width="stretch")
            it_only = st.checkbox("Chỉ giữ tin ngành CNTT", value=True)
            if st.button("Nạp vào cơ sở dữ liệu", type="primary", icon=":material/upload:"):
                try:
                    report = process_and_store(conn, df, "upload", note=f"file {file.name}", it_only=it_only)
                    show_reports([report])
                except Exception as e:
                    st.error(f"Lỗi khi nạp dữ liệu: {e}")

with tab_history:
    runs = repo.list_runs()
    st.dataframe(
        runs.rename(columns={"source": "Nguồn", "run_at": "Thời gian", "n_fetched": "Số dòng lấy về",
                             "n_kept": "Sau làm sạch", "n_new": "Tin mới", "n_duplicate": "Đã có",
                             "status": "Trạng thái", "note": "Ghi chú"}),
        width="stretch", hide_index=True,
    )