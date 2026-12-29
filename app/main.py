import os
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .domain import Estimate, Job, Transition
from .store import Conflict, Store


def create_app(path=None, demo=None):
    store = Store(path or os.getenv("FORMA_DB", "forma.sqlite"),
                  demo if demo is not None else os.getenv("FORMA_DEMO", "1") == "1")
    api = FastAPI(title="Forma 3D", version="1.0.0")

    @api.get("/api/jobs")
    def jobs():
        return {"jobs": store.list_jobs(), "now": int(time.time())}

    @api.post("/api/quote")
    def quote(data: Estimate):
        return data.quote()

    @api.post("/api/jobs", status_code=201)
    def add(job: Job):
        return {"id": store.add(job)}

    @api.patch("/api/jobs/{job_id}", status_code=204)
    def change(job_id: int, transition: Transition):
        try:
            store.change(job_id, transition.action)
        except KeyError:
            raise HTTPException(404, "Peça não encontrada.") from None
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from exc

    api.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "web",
                               html=True), name="web")
    return api
