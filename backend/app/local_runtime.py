import argparse
import asyncio
import json
import platform
from contextlib import suppress
from ipaddress import ip_address
from pathlib import Path
from tempfile import TemporaryFile
from urllib.parse import urlsplit

import uvicorn
from fastapi import HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.datastructures import Headers

from app.application import create_app
from app.core.config import PROJECT_ROOT, get_settings
from app.core.database import Database


def loopback(host: str | None) -> bool:
    if host == "localhost":
        return True
    try:
        return bool(host and ip_address(host).is_loopback)
    except ValueError:
        return False


class LocalHost:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            try:
                host = urlsplit("//" + Headers(scope=scope).get("host", "")).hostname
            except ValueError:
                host = None
            if not loopback(host):
                await PlainTextResponse("Local host required", status_code=400)(
                    scope, receive, send
                )
                return
        await self.app(scope, receive, send)


def install_ui(application, dist: Path, prefix: str) -> None:
    index = dist / "index.html"
    if not index.is_file() or not (dist / "assets").is_dir():
        raise ValueError("Frontend build missing")
    application.mount(
        "/assets", StaticFiles(directory=dist / "assets"), name="ui-assets"
    )

    @application.get("/", include_in_schema=False)
    @application.get("/{path:path}", include_in_schema=False)
    def frontend(path: str = ""):
        if path == "agentguard.svg":
            return FileResponse(dist / "agentguard.svg")
        relative = "/" + path
        if any(relative == p or relative.startswith(p + "/") for p in (prefix, "/api")):
            raise HTTPException(404)
        if "." in Path(path).name:
            raise HTTPException(404)
        return FileResponse(index, headers={"Cache-Control": "no-cache"})


def runtime_config(settings) -> dict:
    database = Database(settings)
    try:
        return {
            "host": settings.host,
            "port": settings.port,
            "frontend_host": settings.frontend_host,
            "frontend_port": settings.frontend_port,
            "prefix": settings.api_prefix,
            "version": settings.app_version,
            "python": platform.python_version(),
            "database": str(database.path),
            "chroma": str(settings.agentguard_chroma_dir),
            "reports": str(settings.agentguard_report_output_dir),
            "logs": str(settings.log_dir),
            "checkpoint": str(settings.checkpoint_db_path),
            "workspace": str(settings.agentguard_remediation_workspace_dir),
        }
    finally:
        database.close_database()


async def serve(settings, marker: Path, mode: str, dist: Path | None) -> None:
    if not loopback(settings.host):
        raise ValueError("Managed servers require loopback")
    app = create_app(settings, root_identity=mode != "production")
    app.add_middleware(LocalHost)
    if mode == "production":
        install_ui(app, dist or PROJECT_ROOT / "frontend" / "dist", settings.api_prefix)
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host=settings.host,
            port=settings.port,
            log_level=settings.log_level.lower(),
            access_log=False,
            proxy_headers=False,
        )
    )

    async def stop_on_request():
        while not marker.is_file():
            await asyncio.sleep(0.2)
        server.should_exit = True

    watch = asyncio.create_task(stop_on_request())
    try:
        await server.serve()
        if not server.started:
            raise RuntimeError("Local server did not start")
    finally:
        watch.cancel()
        with suppress(asyncio.CancelledError):
            await watch


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("config", "prepare", "serve"))
    parser.add_argument("--stop-file", type=Path)
    parser.add_argument("--dist", type=Path)
    parser.add_argument(
        "--mode", choices=("development", "production"), default="production"
    )
    args = parser.parse_args()
    try:
        settings = get_settings()
        config = runtime_config(settings)
        if args.action == "config":
            print(json.dumps(config, ensure_ascii=True))
        elif args.action == "prepare":
            folders = [Path(config[key]).parent for key in ("database", "checkpoint")]
            folders.extend(
                Path(config[key]) for key in ("chroma", "reports", "logs", "workspace")
            )
            for folder in folders:
                folder.mkdir(parents=True, exist_ok=True)
                with TemporaryFile(dir=folder):
                    pass
        elif args.stop_file is not None:
            asyncio.run(serve(settings, args.stop_file, args.mode, args.dist))
        else:
            parser.error("serve requires --stop-file")
    except ValidationError as error:
        fields = ", ".join(
            ".".join(map(str, item["loc"]))
            for item in error.errors(include_input=False, include_context=False)
        )
        parser.exit(1, f"Invalid configuration fields: {fields}\n")
    except Exception as error:
        parser.exit(1, f"AgentGuard {args.action} failed ({type(error).__name__})\n")


if __name__ == "__main__":
    main()
