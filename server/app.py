"""Loopback-only owner UI and a separately mountable node ingress."""

import asyncio
import json
import re
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

import updater

from . import contracts as dto
from . import store as db
from .releases import Releases


def create_app(directory: Path, *, worker_only=False, updates=False, join=None, lan=False):
    store = db.Store(Path(directory) / "bros.sqlite3")
    releases = Releases(store, updates)

    async def watch():
        while True:
            await asyncio.to_thread(releases.check)
            for _ in range(180):
                await asyncio.sleep(5)
                await asyncio.to_thread(releases.refresh)

    @asynccontextmanager
    async def lifespan(app):
        job = asyncio.create_task(watch()) if updates else None
        try:
            yield
        finally:
            if job:
                job.cancel()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.store = store
    app.state.releases = releases

    @app.middleware("http")
    async def boundary(request: Request, call_next):
        path = request.url.path
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")

        def refuse(code=403):
            return JSONResponse({"detail": "请求来源、路径或格式不受支持"}, code)

        node_path = path.startswith("/api/worker/") or path == "/api/releases/notify"
        if not worker_only and not re.fullmatch(r"(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?", host):
            return refuse()
        if lan and (not path.startswith("/api/worker/") or origin or request.method != "POST"):
            return refuse(404)
        if worker_only and not node_path:
            return refuse(404)
        if origin and origin != "http://" + host:
            return refuse()
        if request.headers.get("sec-fetch-site") not in (None, "same-origin", "none"):
            return refuse()
        if path.startswith("/api/") and not node_path and request.headers.get("x-bros") != "1":
            return refuse()
        if request.method == "POST":
            length = request.headers.get("content-length", "")
            if (
                not length.isdigit()
                or len(length) > 8
                or int(length) > 1048576
                or "transfer-encoding" in request.headers
            ):
                return refuse(413)
            if (
                int(length)
                and request.headers.get("content-type", "").split(";")[0].strip() != "application/json"
            ):
                return refuse(415)
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "X-Frame-Options": "DENY",
                "Cross-Origin-Resource-Policy": "same-origin",
                "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            }
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "输入不符合约定，请检查名称、长度和必填项。"}, 422)

    @app.post("/api/releases/notify")
    def update(info: dict, background_tasks: BackgroundTasks):
        db.require(updates, "未启用自动更新", 409)
        try:
            manifest = updater.verify_update(info)
        except (ValueError, TypeError, KeyError):
            raise HTTPException(400, "签名或版本无效") from None
        if releases.wants(manifest):
            background_tasks.add_task(releases.check, manifest)
        return {"ok": True}

    @app.post("/api/worker/pair")
    def pair(body: dto.Pair):
        with store.tx() as c:
            return db.pair(c, body)

    def auth(c, request):
        return db.authenticate(c, request.headers.get("authorization", ""))

    @app.post("/api/worker/check")
    def check(request: Request):
        # Validate saved credentials without claiming work or reporting a heartbeat.
        token = request.headers.get("authorization", "")
        db.require(token.startswith("Bearer "), "缺少节点凭证", 401)
        with store.tx() as c:
            row = c.execute(
                "SELECT id FROM nodes WHERE credential=? AND revoked=0", (db.digest(token[7:]),)
            ).fetchone()
            db.require(row, "配对已失效", 401)
            return {"ok": True, "node_id": row[0]}

    @app.post("/api/worker/poll")
    def poll(body: dto.Poll, request: Request):
        with store.tx() as c:
            n = auth(c, request)
            job = db.claim(c, n, body)
            if not job and db.busy(c, n["id"]):
                return {"job": None}
            if not job and (ticket := db.claim_quota(c, n["id"])):
                return dict(job=None, quota_ticket=ticket)
            v, _, info = releases.active
            if not job and info and updater.version_key(v) > updater.version_key(body.version):
                return {"job": None, "update": info}
            return {"job": job}

    @app.post("/api/worker/beat")
    def beat(body: dto.Beat, request: Request):
        with store.tx() as c:
            return db.heartbeat(c, auth(c, request), body)

    @app.post("/api/worker/finish")
    def finish(body: dto.Receipt, request: Request):
        with store.tx() as c:
            return db.finish(c, auth(c, request), body)

    @app.post("/api/worker/quota")
    def report(body: dto.Quota, request: Request):
        with store.tx() as c:
            return db.save_quota(c, auth(c, request), body)

    if worker_only:
        return app

    @app.post("/api/nodes/{nid}/quota")
    def quota(nid: str):
        with store.tx() as c:
            return db.request_quota(c, nid)

    @app.get("/api/state")
    def state(since: int | None = None):
        with store.tx() as c:
            result = db.state(c, since)
            v, _, info = releases.active
            return {
                **result,
                "version": v,
                "server_version": updater.VERSION,
                "join": join or {"mode": "loopback", "address": None, "command": None},
                "update": dict(
                    available=updater.version_key(v) > updater.version_key(updater.VERSION),
                    version=v,
                    url=f"https://github.com/yyf0202/Bros/releases/tag/v{v}",
                    enabled=updates,
                ),
            }

    @app.get("/api/threads/{tid}")
    def detail(tid: str):
        with store.tx() as c:
            db.get(c, "threads", tid)
            return dict(
                messages=db.rows(c, "SELECT * FROM messages WHERE thread_id=? ORDER BY id", (tid,)),
                events=db.rows(
                    c,
                    "SELECT e.* FROM events e JOIN runs r ON e.run_id=r.id WHERE r.thread_id=? ORDER BY e.id",
                    (tid,),
                ),
            )

    @app.post("/api/bots")
    def bot(body: dto.Bot):
        with store.tx() as c:
            bid = db.uid()
            c.execute("INSERT INTO bots VALUES(?,?,?)", (bid, body.name, body.role))
            db.bump(c)
            return {"id": bid}

    @app.post("/api/bots/{bid}")
    def edit_bot(bid: str, body: dto.Bot):
        with store.tx() as c:
            db.get(c, "bots", bid)
            c.execute("UPDATE bots SET name=?,role=? WHERE id=?", (body.name, body.role, bid))
            db.bump(c)
            return {"id": bid}

    def team(c, members):
        for bid in set(members):
            db.get(c, "bots", bid)
        return json.dumps(list(dict.fromkeys(members)))

    @app.post("/api/projects")
    def project(body: dto.Project):
        with store.tx() as c:
            pid = db.uid()
            c.execute("INSERT INTO projects VALUES(?,?,?)", (pid, body.name, team(c, body.team)))
            db.bump(c)
            return {"id": pid}

    @app.post("/api/projects/{pid}")
    def edit_project(pid: str, body: dto.Change):
        with store.tx() as c:
            old = db.get(c, "projects", pid)
            members = body.team or json.loads(old["team"])
            # Prevent a new ACL from stranding an active execution.
            live = db.rows(
                c,
                f"""SELECT r.bot_id,r.reviewer_id FROM runs r JOIN threads t ON r.thread_id=t.id
                WHERE t.project_id=? AND r.status IN {db.BUSY}""",
                (pid,),
            )
            db.require(
                all(
                    r["bot_id"] in members and (not r["reviewer_id"] or r["reviewer_id"] in members)
                    for r in live
                ),
                "这位伙伴还有工作，请先停止或等它完成，再将其移出。",
            )
            c.execute(
                "UPDATE projects SET name=?,team=? WHERE id=?",
                (body.name or old["name"], team(c, members), pid),
            )
            for t in db.rows(c, "SELECT id,bot_id FROM threads WHERE project_id=?", (pid,)):
                if t["bot_id"] not in members:
                    c.execute("UPDATE threads SET bot_id=? WHERE id=?", (members[0], t["id"]))
            db.bump(c)
            return {"id": pid}

    @app.post("/api/threads")
    def thread(body: dto.Thread):
        with store.tx() as c:
            db.member(c, body.project_id, body.bot_id)
            tid = db.uid()
            c.execute(
                "INSERT INTO threads VALUES(?,?,?,?,?)",
                (tid, body.title, body.project_id, body.bot_id, time.time()),
            )
            db.bump(c)
            return {"id": tid}

    @app.post("/api/memories")
    def memory(body: dto.Memory):
        with store.tx() as c:
            return db.add_memory(c, body)

    @app.post("/api/memories/{mid}/forget")
    def forget(mid: str):
        with store.tx() as c:
            c.execute("DELETE FROM memories WHERE id=?", (mid,))
            db.bump(c)
            return {"ok": True}

    @app.post("/api/threads/{tid}/send")
    def send(tid: str, body: dto.Send):
        with store.tx() as c:
            return db.send(c, tid, body)

    @app.post("/api/runs/{rid}/cancel")
    def cancel(rid: str):
        with store.tx() as c:
            return db.cancel(c, rid)

    @app.post("/api/nodes/pair")
    def pair_code():
        with store.tx() as c:
            return db.new_code(c)

    @app.post("/api/nodes/{nid}/revoke")
    def revoke(nid: str):
        with store.tx() as c:
            return db.revoke(c, nid)

    @app.get("/")
    def root():
        return FileResponse(releases.active[1] / "index.html")

    @app.get("/{asset}")
    def static(asset: str):
        db.require(asset in ("app.css", "app.js"), "资源不存在", 404)
        return FileResponse(releases.active[1] / asset)

    return app
