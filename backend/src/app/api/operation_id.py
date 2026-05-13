from __future__ import annotations

from fastapi import FastAPI
from fastapi.routing import APIRoute


def generate_operation_id(route: APIRoute) -> str:
    tag = route.tags[0] if route.tags else _first_path_segment(route.path)
    action = route.endpoint.__name__
    return f"{tag}_{action}"


def _first_path_segment(path: str) -> str:
    for seg in path.split("/"):
        if seg and not (seg.startswith("{") and seg.endswith("}")):
            return seg
    return "root"


def install_operation_id(app: FastAPI) -> None:
    for route in app.routes:
        if isinstance(route, APIRoute):
            route.operation_id = generate_operation_id(route)
