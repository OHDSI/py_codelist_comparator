# ---- Builder Stage ----
# This stage builds a requirements.txt file from the poetry.lock file.
FROM python:3.12-slim as builder

WORKDIR /app

# Install poetry
RUN pip install poetry

# Copy the dependency files
COPY py_codelist_comparator/poetry.lock py_codelist_comparator/pyproject.toml ./

# Export the dependencies to a requirements.txt file
# We don't include dev dependencies in the final image.
RUN poetry export -f requirements.txt --output requirements.txt --without-hashes

# ---- Final Stage ----
# This stage creates the final, lean image for production.
FROM python:3.12-slim

WORKDIR /app

# Create a non-root user and group for security
RUN addgroup --system app && adduser --system --group app

# Copy the requirements.txt from the builder stage
COPY --from=builder /app/requirements.txt .

# Install the dependencies using pip
# --no-cache-dir keeps the image size down
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code
COPY py_codelist_comparator/src ./src

# Switch to the non-root user
USER app

# Expose the port the app runs on
EXPOSE 8000

# Command to run the application using uvicorn
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]