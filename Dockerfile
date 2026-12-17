# The official Playwright image bundles a working headless Chromium (plus its system libraries)
# that matches the "playwright" pin in requirements.txt, so URL capture works out of the box --
# building from a plain python:slim image here would otherwise need `playwright install --with-deps`
# and a long list of manually-installed system packages.
FROM mcr.microsoft.com/playwright/python:v1.48.0-jammy

WORKDIR /app

COPY requirements.txt .
# requirements.txt only pins a floor (playwright>=1.48,<2), so pip is free to resolve a newer
# playwright than whatever browser build the base image shipped with -- reinstall the browser
# right after, matching whatever version pip actually picked, rather than relying on the two
# staying in lockstep.
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium

COPY . .

# Overridden by docker-compose/.env for a real deployment; this just gives the container a
# sane, always-writable default so the app works before any env vars are set.
ENV LEAD_EXTRACTOR_DATA_PATH=/data

EXPOSE 8502

CMD ["python", "server.py"]
