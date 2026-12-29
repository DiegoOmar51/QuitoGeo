ARG PYTHON_IMAGE
FROM ${PYTHON_IMAGE}

ARG TORCH_INDEX_URL
WORKDIR /app

COPY ml/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir torch --index-url ${TORCH_INDEX_URL} \
    && pip install --no-cache-dir -r /tmp/requirements.txt
