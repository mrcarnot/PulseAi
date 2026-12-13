# Dockerfile (use this)
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PORT=8080
WORKDIR /app

ENV PATH="/home/myuser/.local/bin:$PATH"

# Install OS packages required to build mysqlclient + a few helpful tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
 && rm -rf /var/lib/apt/lists/*

# Create non-root user (optional but recommended)
RUN adduser --disabled-password --gecos "" myuser && mkdir /home/myuser/.cache
RUN chown -R myuser:myuser /app /home/myuser
USER myuser

# The build context is the REPOSITORY ROOT (see WebApp/cloudbuild.yaml), because
# the web app imports the PulseRules project that lives next to WebApp/.
# Copy dependencies first (leveraging docker cache)
COPY --chown=myuser:myuser WebApp/PulseAI/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy the rest of the code, then the PulseRules package and rules
COPY --chown=myuser:myuser WebApp/PulseAI/ /app
COPY --chown=myuser:myuser PulseRules/pulserules /app/PulseRules/pulserules
COPY --chown=myuser:myuser PulseRules/rules /app/PulseRules/rules

# Collect static files into STATIC_ROOT (make sure collectstatic does NOT require DB at import)
# If collectstatic triggers DB access in settings, you may run this step in CI instead.
# collectstatic only needs some key to import the settings; the real one is set at run time.
RUN DJANGO_SECRET_KEY=collectstatic-only python manage.py collectstatic --noinput || true

# Expose port and run gunicorn using $PORT provided by Cloud Run
CMD exec gunicorn PulseAI.wsgi:application --bind :$PORT --workers 2 --threads 4 --timeout 120
