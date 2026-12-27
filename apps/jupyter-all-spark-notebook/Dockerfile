# syntax=docker/dockerfile:1

ARG VERSION
FROM quay.io/jupyter/all-spark-notebook:${VERSION}

ENV JUPYTER_ENABLE_LAB=yes
USER root

RUN git clone --depth=1 https://github.com/Bash-it/bash-it.git ~/.bash_it && \
  bash ~/.bash_it/install.sh --silent

RUN apt-get update && \
    apt-get install -y --no-install-recommends nodejs npm texlive-latex-extra texlive-xetex \
        ca-certificates build-essential \
        postgresql-client libpq-dev wget curl vim raptor2-utils && \
    rm -rf /var/lib/apt/lists/*

RUN npm install -g bash-language-server dockerfile-language-server-nodejs \
    pyright sql-language-server typescript-language-server \
    unified-language-server vscode-css-languageserver-bin \
    vscode-html-languageserver-bin vscode-json-languageserver-bin \
    yaml-language-server

USER $NB_UID

# PyPI has no CPython 3.14 wheels for Gensim 4.4. Use conda-forge on both architectures.
RUN conda install --yes --freeze-installed -c conda-forge gensim && conda clean --all --yes

COPY ./defaults/requirements.txt /
RUN python -m pip install --no-cache-dir -r /requirements.txt && python -m pip check && python -c "import gensim"

COPY ./defaults/config/ /home/$NB_USER/.jupyter/
