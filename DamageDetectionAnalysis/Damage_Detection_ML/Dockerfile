# Stage 1: Builder - Installs Dependencies
FROM python:3.7

# Set the working directory
WORKDIR /tmp/build

COPY requirements.txt .

COPY keras_saving_patch.py .

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc-dev \
    libglib2.0-0 \
    libgl1 \
    libgl1-mesa-glx \
    libsm6 \
    libxext6 \
    libxrender1 \
    \
    # 1. Install CORE FOUNDATION first to satisfy setup script requirements (e.g., libtiff needs numpy)
    && pip install --no-cache-dir \
        numpy==1.18.5 \
        tensorflow==1.15.0 \
        setuptools==58.2.0 \
    \
    # 2. Install other packages
    && pip install --no-cache-dir --no-deps \
        Pillow==7.0.0 \
        imageio==2.31.2 \
        matplotlib==3.1.3 \
        scikit-image==0.16.2 \
    \
    # 3. Install the remaining dependencies from the requirements file
    && pip install --no-cache-dir -r requirements.txt \
    \
    # 4. *** STEP 2B: APPLY THE PATCH ***
    # Overwrite the original Keras saving.py file with your corrected version.
    && cp keras_saving_patch.py /usr/local/lib/python3.7/site-packages/keras/engine/saving.py \
    \
    # Cleanup
    && apt-get clean && rm -rf /var/lib/apt/lists/*


# Set up environment variables
ENV PYTHONUNBUFFERED 1
ENV RNDIR /app/PulseAI_DamageView

# Set application working directory
WORKDIR /app

COPY ./PulseAI_DamageView $RNDIR
COPY run_inference_pipeline.py .

ENTRYPOINT ["python", "run_inference_pipeline.py"]