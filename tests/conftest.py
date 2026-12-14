import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://ngo_app:ngo_app@localhost:5432/ngo",
)
os.environ.setdefault(
    "JWT_SECRET",
    "test-secret-at-least-32-characters-long",
)
