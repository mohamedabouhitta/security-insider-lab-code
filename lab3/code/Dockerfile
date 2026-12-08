FROM python:3.12-slim
RUN pip install --no-cache-dir numpy==2.5.5 pandas==3.1.1 scikit-learn==1.9.1 matplotlib==3.11.2 joblib==1.6.0 \
 && pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
WORKDIR /work/code
