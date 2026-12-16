FROM python:3.13-bookworm
WORKDIR /grader
COPY scripts/v2/__init__.py scripts/v2/core.py scripts/v2/execution.py scripts/v2/worker.py /grader/v2/
COPY scripts/operations_core.py /grader/
ENV PYTHONDONTWRITEBYTECODE=1
USER 65534:65534
ENTRYPOINT ["python","-m","v2.worker"]
