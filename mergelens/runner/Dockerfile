FROM python:3.11-slim
COPY requirements.txt /tmp/mergelens-requirements.txt
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip install --no-cache-dir --no-deps -r /tmp/mergelens-requirements.txt \
    && groupadd --gid 10001 mergelens \
    && useradd --uid 10001 --gid 10001 --no-create-home mergelens
COPY mergelens_pytest.py /usr/local/lib/python3.11/site-packages/mergelens_pytest.py
USER 10001:10001
