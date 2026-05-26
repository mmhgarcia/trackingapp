from contextlib import asynccontextmanager
from fastapi import FastAPI
import asyncpg
from .config import DATABASE_URL
from .core.event_store import EventStore
from .core.logging_config import setup_logging
from .core.middleware import CorrelationIDMiddleware
from .api.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    app.state.pool = pool
    app.state.event_store = EventStore(pool)
    yield
    await pool.close()


app = FastAPI(title="Document Flow Engine", version="0.1.0", lifespan=lifespan)
app.add_middleware(CorrelationIDMiddleware)
app.include_router(router, prefix="/api")
