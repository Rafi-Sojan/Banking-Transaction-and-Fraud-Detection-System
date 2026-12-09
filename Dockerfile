FROM python:3.12-slim AS cpp-builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential cmake \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
COPY cpp/CmakeLists.txt ./cpp/CMakeLists.txt
COPY cpp/include ./cpp/include
COPY cpp/src ./cpp/src
RUN cmake -S cpp -B /tmp/fraud-build \
      -DBUILD_TESTING=OFF \
      -DCMAKE_BUILD_TYPE=Release \
    && cmake --build /tmp/fraud-build --target fraud_engine --parallel

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend:/app \
    FRAUD_ENGINE_PATH=/app/cpp/build/fraud_engine \
    ML_ENABLED=false \
    HOME=/tmp

RUN apt-get update \
    && apt-get install -y --no-install-recommends libstdc++6 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY backend/app ./backend/app
COPY ml/src ./ml/src
COPY --from=cpp-builder /tmp/fraud-build/fraud_engine ./cpp/build/fraud_engine

USER 10001:10001

EXPOSE 10000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-10000}\""]
