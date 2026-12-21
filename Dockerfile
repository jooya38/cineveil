FROM node:22-slim AS ui
WORKDIR /ui
COPY package*.json ./
RUN npm ci --no-audit --no-fund
COPY index.html tsconfig.json ./
COPY src ./src
RUN npm run build

FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 CINEVEIL_HOST=0.0.0.0 CINEVEIL_THREADS=2 PORT=7860 HOME=/home/user HF_HUB_DISABLE_XET=1
RUN pip install --no-cache-dir torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir transformers==4.57.6 huggingface_hub==0.36.0 scikit-learn==1.6.1 sentencepiece safetensors
RUN useradd -m -u 1000 user
USER user
WORKDIR /home/user
COPY --from=ui /ui/dist ./dist
COPY src/media.json src/data.json ./src/
COPY server.py pipeline.py retrieval.py korean.py conversation.py film_answers.py question_plan.py intent_index.py ./
COPY scripts/catalog.py ./scripts/catalog.py
COPY deploy/bootstrap.py ./deploy/bootstrap.py
RUN python deploy/bootstrap.py public
EXPOSE 7860
CMD ["sh","-c","python deploy/bootstrap.py private && exec python server.py"]
