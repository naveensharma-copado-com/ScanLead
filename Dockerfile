FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8000
EXPOSE 8000
# Set MYLLM_API_KEY at deploy time to require "Authorization: Bearer <key>".
CMD ["python", "mcp_server.py", "--http"]
