import io

import pandas as pd
import pytest

from src.collect.upload import prepare_upload, read_upload, template_csv
from src.db.connection import get_conn, init_db
from src.pipeline import process_and_store


def test_missing_title_column_raises():
    with pytest.raises(ValueError):
        prepare_upload(pd.DataFrame({"company": ["ABC"]}))


def test_prepare_upload_adds_id_and_source():
    df = pd.DataFrame({" Title ": ["Java Dev", "Java Dev"], "Company": ["A", "B"], "cot_la": [1, 2]})
    result = prepare_upload(df)
    assert result["source"].tolist() == ["upload", "upload"]
    assert "cot_la" not in result.columns                          
    assert result["external_id"].str.startswith("upload:").all()
    assert result["external_id"].nunique() == 2                    
    assert prepare_upload(df)["external_id"].tolist() == result["external_id"].tolist()


def test_template_can_be_read_back():
    df = read_upload(io.BytesIO(template_csv()), "mau.csv")
    assert df.loc[0, "company"] == "Công ty ABC"


def test_upload_goes_through_pipeline():
    conn = get_conn(":memory:")
    init_db(conn)
    df = prepare_upload(read_upload(io.BytesIO(template_csv()), "mau.csv"))
    first = process_and_store(conn, df, "upload")
    second = process_and_store(conn, df, "upload")
    assert first["so_tin_moi"] == 1
    assert second["so_tin_moi"] == 0                             
    row = conn.execute("SELECT city, salary_min, source FROM jobs").fetchone()
    assert row["city"] == "Hà Nội" and row["salary_min"] == 15 and row["source"] == "upload"
    conn.close()