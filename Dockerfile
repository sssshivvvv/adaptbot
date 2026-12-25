# AdaptBot (ICRA 2025): replay of the recorded experiments, without any paid language model.
#
#   docker build -t adaptbot .
#   docker run --rm --network none adaptbot
#
# The image holds the released code (folder code/) and, in /opt/records, the recorded experiments that the
# authors published in commit d65fe35 of this repository and removed from later commits.
# See docker/README.md for the parts of the demo.
FROM python:3.11-slim-bookworm

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# Versions of October 2024, when the experiments were published
RUN pip install --no-cache-dir --retries 10 --timeout 60 \
    rdflib==7.0.0 networkx==3.3 matplotlib==3.9.2 openai==1.51.2 httpx==0.27.2 \
    nltk==3.9.1 numpy==1.26.4 tiktoken==0.8.0

# The tokenizer file is downloaded once, so that the demo needs no network
ENV TIKTOKEN_CACHE_DIR=/opt/tiktoken
RUN python -c "import tiktoken; tiktoken.encoding_for_model('gpt-4').encode('ok')"

# Recorded experiments (only the text files of code/, about 4000 small files)
ARG RECORDS=d65fe35b20b3f15ec43995d67f9031613393980f
COPY docker/fetch_records.sh /tmp/fetch_records.sh
RUN bash /tmp/fetch_records.sh "$RECORDS" /opt/records

WORKDIR /adaptbot
COPY code /adaptbot/code
COPY docker /adaptbot/docker

RUN useradd --create-home demo
USER demo
ENV MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp
CMD ["python", "docker/adaptbot_demo.py"]
