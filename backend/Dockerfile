# Small official Python image
FROM python:3.12-slim

# Don't write .pyc files; print logs immediately (useful in Docker logs)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Copy requirements FIRST and install. Docker caches each step, so as long as
# requirements.txt does not change, rebuilding after a code change is fast.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Then copy the code
COPY . .

EXPOSE 8000

# On start: first bring the database schema up to date, THEN start the server.
# "&&" = only start the server if the migrations succeeded.
# Doing this at start-up means the cloud deployment migrates itself too.
# 0.0.0.0 = listen on all network interfaces, so it is reachable from outside
# the container (127.0.0.1 would only be reachable from inside it).
# ${PORT:-8000}: cloud hosts like Render tell the app which port to use via the
# PORT environment variable; locally it isn't set, so 8000 is used.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
