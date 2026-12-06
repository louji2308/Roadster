FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ROADSTER_MODE=SYNTHETIC

WORKDIR /app
COPY requirements/all.txt ./requirements/all.txt
COPY pyproject.toml README.md ./
COPY roadster ./roadster
COPY contracts ./contracts
COPY policy ./policy
RUN pip install --no-cache-dir -e .[dev]

EXPOSE 8000
CMD ["uvicorn", "roadster.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
