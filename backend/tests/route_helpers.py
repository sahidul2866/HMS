"""Enumerate effective routes, including FastAPI's lazy included routers."""
from fastapi.routing import APIRoute


def api_routes(app):
    pending=list(app.routes)
    while pending:
        route=pending.pop(0)
        if isinstance(route,APIRoute):
            yield route
        elif hasattr(route,'effective_candidates'):
            pending[0:0]=route.effective_candidates()
        elif isinstance(getattr(route,'original_route',None),APIRoute):
            yield route
