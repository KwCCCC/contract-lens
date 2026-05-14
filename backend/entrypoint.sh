#!/bin/sh
set -e

# /data 볼륨은 컨테이너 런타임에만 마운트된다 (Railway preDeployCommand 컨텍스트엔
# 마운트 안 됨). 그래서 마이그레이션을 startup 에서 돌린다.
alembic upgrade head

# 커밋된 seed/prebaked_reports.json + samples.yaml 을 DB 에 idempotent upsert.
# 적재 실패해도 라이브 분석은 정상이라 startup 을 막지 않는다.
python -m app.prebake.load_prebaked || echo "WARN prebaked report 적재 실패 — 라이브 분석은 정상"

exec uvicorn app.main:app --workers 1 --host 0.0.0.0 --port "$PORT"
