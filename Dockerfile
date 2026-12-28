FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir pillow

WORKDIR /app
COPY . /app

RUN python3 build_web.py --out /app/dist

ENV OLI_TOKEN=""
# the profiles of the listeners are in /data, which needs a volume to outlive the container. OLI_PROFILES=0 turns them off
ENV OLI_PROFILES="1" OLI_DATA="/data"
VOLUME /data
EXPOSE 8080

# Mount your music library at /music (read-only is fine if _Player/ is already built)
# and an optional transcode cache at /cache.
ENTRYPOINT ["python3", "/app/serve.py", "/music", "--host", "0.0.0.0", "--port", "8080", "--web-dir", "/app/dist", "--cache-dir", "/cache"]
