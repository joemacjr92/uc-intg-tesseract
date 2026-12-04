FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY intg_tesseract ./intg_tesseract
RUN python -m pip install --no-cache-dir .

RUN mkdir -p /config
COPY driver.json ./

ENV UC_DISABLE_MDNS_PUBLISH="false"
ENV UC_MDNS_LOCAL_HOSTNAME=""
ENV UC_INTEGRATION_INTERFACE="0.0.0.0"
ENV UC_INTEGRATION_HTTP_PORT="9090"
ENV UC_CONFIG_HOME="/config"
ENV PYTHONPATH=/app

LABEL org.opencontainers.image.source=https://github.com/joemacjr92/uc-intg-tesseract
LABEL org.opencontainers.image.description="Tesseract VP integration for Unfolded Circle Remote"

CMD ["python", "-u", "-m", "intg_tesseract"]
