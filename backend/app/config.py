import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/cotizaciones")
RABBITMQ_URL: str = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
EXCHANGE_NAME: str = os.getenv("EXCHANGE_NAME", "contenedor.eventos")
SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-que-debe-cambiarse-en-produccion")
ALGORITHM: str = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS: int = 8
