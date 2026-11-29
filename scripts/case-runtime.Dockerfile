FROM pinned_base AS dependencies
USER 0:0
RUN --network=none ["install", "-d", "-o", "10001", "-g", "10001", "/opt/mergelens-venv", "/tmp/mergelens-build"]
USER 10001:10001
ENV HOME=/tmp/mergelens-build TMPDIR=/tmp/mergelens-build PIP_CONFIG_FILE=/dev/null
COPY requirements.lock /inputs/requirements.lock
COPY wheels /inputs/wheels
COPY mergelens_pytest.py /inputs/mergelens_pytest.py
RUN --network=none ["/usr/local/bin/python", "-I", "-m", "venv", "--without-pip", "/opt/mergelens-venv"]
RUN --network=none ["/usr/local/bin/python", "-I", "-m", "pip", "--python", "/opt/mergelens-venv", "--isolated", "--disable-pip-version-check", "--no-cache-dir", "install", "--no-index", "--only-binary=:all:", "--no-deps", "--require-hashes", "--find-links", "/inputs/wheels", "-r", "/inputs/requirements.lock"]
RUN --network=none ["/usr/local/bin/python", "-I", "-m", "pip", "--python", "/opt/mergelens-venv", "--isolated", "--disable-pip-version-check", "check"]
RUN --network=none ["/opt/mergelens-venv/bin/python", "-I", "-c", "import shutil, sysconfig; shutil.copyfile('/inputs/mergelens_pytest.py', sysconfig.get_path('purelib') + '/mergelens_pytest.py')"]

FROM pinned_base
COPY --from=dependencies /opt/mergelens-venv /opt/mergelens-venv
ENV PATH="/opt/mergelens-venv/bin:$PATH"
USER 10001:10001
