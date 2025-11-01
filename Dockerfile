FROM python:3.11-slim

RUN pip install poetry

WORKDIR /fastapi_app

COPY pyproject.toml poetry.lock* /fastapi_app/

RUN poetry config virtualenvs.create false && poetry install --no-root

COPY . /fastapi_app

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
