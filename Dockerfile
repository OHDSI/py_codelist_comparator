# Stage 1: Builder
# This stage installs dependencies and builds the application.
FROM python:3.12-slim as builder

# Set working directory
WORKDIR /app

# Install poetry
RUN pip install poetry

# Copy dependency definitions
COPY py_codelist_comparator/poetry.lock py_codelist_comparator/pyproject.toml /app/

# Install dependencies
RUN poetry config virtualenvs.create false && \
    poetry install --no-dev --no-interaction --no-ansi

# Copy the application source code
COPY py_codelist_comparator/src/ /app/src/

# Stage 2: Runtime
# This stage creates the final, lean image.
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Create a non-root user and group
RUN addgroup --system app && adduser --system --group app

# Copy installed packages from the builder stage
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages

# Copy the application source code from the builder stage
COPY --from=builder /app/src/ /app/src/

# Switch to the non-root user
USER app

# Expose the port the app runs on
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
