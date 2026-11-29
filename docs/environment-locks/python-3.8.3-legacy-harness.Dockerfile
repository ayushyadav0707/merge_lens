FROM docker.io/library/python@sha256:13af390c7ababf48b675e151c354de224f2ae6ec17ee08fe04ad3df8d0736501
ENV PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1
COPY legacy-harness.lock /inputs/legacy-harness.lock
COPY wheels /inputs/wheels/
RUN python -m pip --isolated install --no-index --only-binary=:all: --no-deps --require-hashes \
    --find-links=/inputs/wheels -r /inputs/legacy-harness.lock \
    && python -m pip check \
    && rm -rf /inputs/wheels
COPY mergelens_pytest.py /usr/local/lib/python3.8/site-packages/mergelens_pytest.py
USER 10001:10001
