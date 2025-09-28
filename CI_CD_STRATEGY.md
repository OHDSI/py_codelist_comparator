# CI/CD Strategy

This document outlines the CI/CD strategy implemented for the `py-codelist-comparator` repository. The pipeline is designed to be secure, efficient, and robust, adhering to modern best practices.

## 1. Technology Stack

- **Dependency Management**: [Poetry](https://python-poetry.org/) is the standardized dependency manager for this project. It provides a deterministic build process and a clear separation of dependencies.
- **Code Quality & Linting**:
    - **[pre-commit](https://pre-commit.com/)**: Used to manage and execute a suite of linters and formatters before code is committed.
    - **[Ruff](https://github.com/astral-sh/ruff)**: An extremely fast Python linter and code formatter, used for both linting and formatting.
    - **[Mypy](http://mypy-lang.org/)**: A static type checker for Python, ensuring type safety across the codebase.

## 2. Foundational Improvements

- **Comprehensive Pre-commit Configuration**: A `.pre-commit-config.yaml` file has been added to enforce code quality standards. It includes hooks for:
    - **Ruff**: For formatting and linting.
    - **Mypy**: For static type checking.
    - **Repository Hygiene**: Hooks to fix trailing whitespace, end-of-file issues, and check YAML file syntax.
- **Optimized Multi-Stage Dockerfile**: A multi-stage `Dockerfile` has been implemented to create a lean and secure container image.
    - **Builder Stage**: Installs Poetry, resolves dependencies, and copies the application source.
    - **Runtime Stage**: Uses a slim Python base image, copies only the necessary installed packages and source code from the builder, and runs the application as a non-root user.
- **Optimized Docker Build Context**: A `.dockerignore` file has been added to exclude unnecessary files and directories from the Docker build context, improving build performance and security.

## 3. Workflow Architecture

The CI/CD pipeline is composed of two main workflows: `ci.yml` and `docker.yml`. Both workflows are triggered on `push` and `pull_request` events for the `main` and `develop` branches.

### `ci.yml` (Linting & Testing)

This workflow ensures code quality and correctness. It is structured with two sequential jobs:

1.  **`lint`**:
    - Runs first on an `ubuntu-latest` runner.
    - Uses the `pre-commit/action` to efficiently execute all configured pre-commit hooks, ensuring that all code adheres to the defined quality standards.
2.  **`test`**:
    - Depends on the successful completion of the `lint` job.
    - Runs on a matrix of operating systems (`ubuntu-latest`, `macos-latest`, `windows-latest`) and Python versions (`3.11`, `3.12`) to ensure broad compatibility.
    - Reliably installs Poetry using `pipx` to avoid path issues.
    - Caches dependencies using `actions/cache` to speed up subsequent runs.
    - Executes the test suite using `pytest` and generates an XML coverage report.
    - Uploads the coverage report to [Codecov](https://codecov.io/) using the `codecov/codecov-action`.

### `docker.yml` (Docker Build & Scan)

This workflow builds and scans the Docker image to ensure it is free of critical vulnerabilities.

1.  **Authentication**: Logs in to Docker Hub to prevent rate-limiting on image pulls. This step is skipped for forks or if secrets are not available.
2.  **Buildx Setup**: Uses `docker/setup-buildx-action` to enable BuildKit for efficient, multi-platform builds and advanced caching.
3.  **Build and Cache**:
    - Builds the Docker image using `docker/build-push-action`.
    - Caches Docker layers using the GitHub Actions cache backend (`type=gha,mode=max`) to significantly speed up subsequent builds.
    - The image is loaded locally with a temporary tag for scanning.
4.  **Security Scanning**:
    - Uses `aquasecurity/trivy-action` to scan the locally built image for vulnerabilities.
    - The workflow is configured to fail if any `CRITICAL` or `HIGH` severity vulnerabilities are found.

## 4. Testing and Coverage Strategy

- **Matrix Testing**: The `test` job in the `ci.yml` workflow runs across multiple operating systems and Python versions to ensure the application is robust and compatible with different environments.
- **Code Coverage**:
    - Test coverage is measured using `pytest-cov`.
    - Coverage reports are uploaded to Codecov for analysis and tracking.
    - To prevent data overwrites, each job in the test matrix uses a unique flag (`${{ matrix.os }}-py${{ matrix.python-version }}`) when uploading reports.

## 5. Security Measures

- **Principle of Least Privilege (PoLP)**: Workflows are configured with `contents: read` permissions by default, granting only the necessary access.
- **Action Pinning**: All third-party GitHub Actions are pinned to their full commit SHA to prevent supply chain attacks and ensure workflow reproducibility.
- **Vulnerability Scanning**: The `docker.yml` workflow includes a mandatory security scan using Trivy, which fails the build if critical or high-severity vulnerabilities are detected.
- **Non-Root Container**: The production `Dockerfile` runs the application as a non-root user to enhance container security.
- **Secret Management**: The Docker Hub login credentials and Codecov token are stored as encrypted secrets in the repository settings.
