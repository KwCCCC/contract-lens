#!/bin/sh
set -e

# /data 볼륨은 컨테이너 런타임에만 마운트된다 (Railway preDeployCommand 컨텍스트엔
# 마운트 안 됨). 그래서 마이그레이션을 startup 에서 돌린다.
alembic upgrade head

exec uvicorn app.main:app --workers 1 --host 0.0.0.0 --port "$PORT"
