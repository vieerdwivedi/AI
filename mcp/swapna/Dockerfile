# Build from this folder:  docker build -t swapna-mcp .
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py swapna_server.py sw_core.py sw_symbols.py sw_engine.py sw_interpret.py ./
COPY data ./data
ENV SWAPNA_MCP_HOST=0.0.0.0 SWAPNA_MCP_PORT=8010 SWAPNA_JOURNAL=/data/journal.json
VOLUME ["/data"]
EXPOSE 8010
CMD ["python", "main.py", "--http"]
