import httpx
from datetime import datetime
from src.models import Case
from src.database import async_session
import pandas as pd
from sqlalchemy.dialects.postgresql import insert
import io


BASE_URL = "https://data.gov.ua/api/3/action"

async def get_resource_by_id(item_id: str):
    url = f"{BASE_URL}/package_show?id={item_id}"

    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()
        resources = data.get("result", {}).get("resources", [])

    def get_date(res):
        date_str = res.get("archiver", {}).get("updated") or res.get("created")
        try:
            return datetime.fromisoformat(date_str)
        except Exception:
            return datetime.min

    newest_date = datetime.min
    newest_id = None

    for res in resources:
        current_date = get_date(res)

        if current_date > newest_date:
            newest_date = current_date
            newest_id = res.get("id")

    return newest_id  


async def add_cases_by_res_id(item_id: str, batch_size: int, max_rows: int):
    url_api = f"{BASE_URL}/resource_show?id={item_id}"

    async with httpx.AsyncClient() as client:
        response = await client.get(url_api)
        response.raise_for_status()
        data = response.json()

    csv_url = data.get("result", {}).get("url") or data.get("result", {}).get("archiver", {}).get("url_redirected_to")
    if not csv_url:
        return {"error": "No CSV URL"}

    async with httpx.AsyncClient() as client:
        r = await client.get(csv_url)
        r.raise_for_status()
        csv_bytes = io.BytesIO(r.content)

    chunksize = batch_size
    total_inserted = 0
    async with async_session() as session:
        for chunk in pd.read_csv(csv_bytes, sep="\t", encoding="utf-8", chunksize=chunksize):
            if max_rows:
                chunk = chunk.head(max_rows - total_inserted)
                if chunk.empty:
                    break

            batch = []

            def clean_value(val):
                if val is None:
                    return None
                if isinstance(val, float) and pd.isna(val):
                    return None
                if isinstance(val, str) and val.strip() == "":
                    return None
                return val
            
            def parse_date(value):
                value = clean_value(value)
                if value is None:
                    return None
                try:
                    return datetime.strptime(value.strip(), "%d.%m.%Y").date()
                except ValueError:
                    return None

            for _, row in chunk.iterrows():
                case_data = {
                    "court_name": clean_value(row.get("court_name")),
                    "case_number": clean_value(row.get("case_number")),
                    "case_proc": clean_value(row.get("case_proc")),
                    "registration_date": parse_date(row.get("registration_date")),
                    "judge": clean_value(row.get("judge")),
                    "judges": clean_value(row.get("judges")),
                    "participants": clean_value(row.get("participants")),
                    "stage_date": parse_date(row.get("stage_date")),
                    "stage_name": clean_value(row.get("stage_name")),
                    "cause_result": clean_value(row.get("cause_result")),
                    "cause_dep": clean_value(row.get("cause_dep")),
                    "type": clean_value(row.get("type")),
                    "description": clean_value(row.get("description")),
                }
                case = Case(**case_data)
                case.row_hash = case.compute_hash()
                batch.append({**case_data, "row_hash": case.row_hash})

            if batch:
                stmt = insert(Case).values(batch).on_conflict_do_nothing(index_elements=["row_hash"])
                await session.execute(stmt)
                total_inserted += len(batch)

            if max_rows and total_inserted >= max_rows:
                break

        await session.commit()

    return {"status": "done", "inserted": total_inserted}