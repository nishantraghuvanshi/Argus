FROM python:3.11-slim

WORKDIR /app

# Install uv
RUN pip install --no-cache-dir uv

# Install dependencies as a separate cached layer
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

# Copy application source
COPY . .

RUN chmod +x startup.sh

EXPOSE 8000

CMD ["./startup.sh"]
