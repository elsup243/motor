FROM python:3.11-slim

# Empêcher Python de mettre en cache les fichiers compilés (.pyc)
ENV PYTHONDONTWRITEBYTECODE 1
# Ne pas bufferiser la sortie standard (logs temps réel)
ENV PYTHONUNBUFFERED 1

WORKDIR /app

# Installation de dépendances système pour PostgreSQL et lib de rendu (ReportLab)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copier et installer les dépendances Python
COPY requirements.txt /app/
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Copier le code source
COPY . /app/

# Port exposé pour Django
EXPOSE 8000
