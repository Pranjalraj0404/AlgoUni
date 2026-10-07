# PolygonMigration — Problem Onboarding & Migration Platform

> **AlgoUniversity SDE + Teaching Intern Assignment Solution**  
> A Django-based web application designed to seamlessly fetch, process, tag, and migrate competitive programming problems and test cases from the [Polygon Codeforces Platform](https://polygon.codeforces.com/) to a local PostgreSQL database and cloud/local storage.

---

## Executive Summary & Architecture

PolygonMigration acts as a bridge between the Polygon problem creation platform and internal learning management systems. It automates problem statement extraction, test case retrieval, metadata tagging, and cloud file distribution while keeping storage providers completely decoupled.

```
                  ┌──────────────────────────────────────────────┐
                  │          Polygon Codeforces API              │
                  └──────────────────────┬───────────────────────┘
                                         │  (API Key & Secret)
                                         ▼
                  ┌──────────────────────────────────────────────┐
                  │         PolygonMigration Web App             │
                  │              (Django 5.2)                    │
                  └──────┬───────────────┬───────────────┬───────┘
                         │               │               │
                         ▼               ▼               ▼
        ┌──────────────────┐   ┌────────────────┐   ┌─────────────────────────────┐
        │  PostgreSQL DB   │   │  Redis Cache   │   │ Pluggable Storage Interface │
        │ (Problems, Tags) │   │(API & Testcases│   │ (Azure / Local Filesystem)  │
        └──────────────────┘   └────────────────┘   └─────────────────────────────┘
```

---

## Key Features

- **Polygon API Integration:** Automated fetching of problem statements, constraints, input/output formats, sample cases, checkers, and reference solutions using signed Polygon API keys.
- **Custom User Model & RBAC:** Role-based access control requiring staff authentication (`admin@algouni.com`) for executing migrations.
- **Rich HTML Rendering:** Native rendering of mathematical legend blocks, HTML problem statements, and testcase previews.
- **Flexible Metadata & Tagging:** Dynamic tagging system allowing staff to assign difficulty levels (`Easy`, `Medium`, `Hard`) and multiple search tags.
- **Decoupled Storage Interface (`problems/storage.py`):** Abstracted storage layer supporting:
  - **Azure Blob Storage** (Production cloud deployment)
  - **Local Filesystem Storage** (Development & fallback mode preserving `test_cases/{problem_id}/{test_number}` and `.a` extensions)
- **Performance Caching:** Integrated Redis caching layer to minimize external Polygon API calls and improve testcase retrieval speeds.

---

## Architecture & Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Framework** | Django 5.2, Python 3.13 | Core Web Application Framework |
| **Database** | PostgreSQL 15+ | Persistent storage for problem statements & metadata |
| **Cache Layer** | Redis / Memurai | High-performance caching for API responses |
| **Storage Abstraction** | Custom Python Interface | Pluggable file storage system for test cases |
| **Frontend** | Bootstrap 5, Vanilla JS, CSS3 | Administrative migration interface |

---

## Project Structure

```
d:\Algouni\
├── PolygonMigration/             # Django Project Root
│   ├── PolygonMigration/         # Settings, WSGI, ASGI configuration
│   ├── problems/                 # Core Migration Logic
│   │   ├── migrations/           # Database migration files (0001, 0002)
│   │   ├── templates/problems/   # Index UI template (HTML unescaped)
│   │   ├── AzureTestcase.py      # Azure Blob Manager implementation
│   │   ├── polygon_api.py        # Polygon API client & testcase logic
│   │   ├── storage.py            # Storage Provider Abstraction (Azure & Local)
│   │   ├── models.py             # Problem, Tag, Test Case models
│   │   └── views.py              # Problem fetching & migration controllers
│   ├── contents/                 # Topic & Content Management
│   ├── users/                    # Custom User Model & Auth
│   ├── .env                      # Environment Variables (Secrets)
│   ├── .env.example              # Template Environment File
│   ├── create_admin.py           # Superuser creation automation script
│   └── manage.py                 # Django CLI Tool
└── requirement.txt               # Dependencies Manifest
```

---

## Environment Setup & Installation

### 1. Prerequisites
- **Python 3.8+**
- **PostgreSQL Database** running on port `5432`
- **Redis** or **Memurai** running on port `6379`
- **Polygon Account** with API Key & Secret generated from [Polygon Settings](https://polygon.codeforces.com/)

### 2. Clone Repository & Setup Virtual Environment
```bash
# Activate Virtual Environment
python -m venv venv
.\venv\Scripts\activate      # Windows
# source venv/bin/activate   # Linux / Mac

# Install Dependencies
pip install -r requirement.txt
```

### 3. Environment Configuration (`.env`)
Copy `.env.example` to `.env` in `PolygonMigration/` and update your settings:

```env
# Django Settings
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration (PostgreSQL)
DB_NAME=polygon_migration
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432

# Redis Cache
REDIS_HOST=localhost
REDIS_PORT=6379

# Polygon API Credentials
POLYGON_API_KEY=your_polygon_api_key
POLYGON_API_SECRET=your_polygon_api_secret

# Storage Provider Configuration
STORAGE_PROVIDER=azure # Options: 'azure' or 'local'

# Azure Credentials (If STORAGE_PROVIDER=azure)
AZURE_STORAGE_ACCOUNT_URL=https://youraccount.blob.core.windows.net
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id
AZURE_USERNAME=your-username
AZURE_PASSWORD=your-password
AZURE_CONTAINER_NAME=testcases
```

### 4. Database Setup & Migrations
```bash
cd PolygonMigration
python manage.py makemigrations
python manage.py migrate
```

### 5. Create Superuser & Run Server
```bash
# Create admin account
python create_admin.py

# Start Django Development Server
python manage.py runserver
```
Access the application at [http://localhost:8000/](http://localhost:8000/).

---

## Step-by-Step Migration Walkthrough

1. **Authentication:** Go to `/users/login/` and sign in using `admin@algouni.com` / `admin`.
2. **Fetch Problem:** Enter a Polygon Problem ID (e.g., `596789` - "Number of Islands") and click **Fetch Problem**.
3. **Review & Tag:** Inspect the problem statement, constraints, and test cases. Select a difficulty level (e.g. `Medium`) and add tags (e.g. `grid`, `dfs`).
4. **Database Migration:** Click **Create/Update problem in Database** to persist problem statements and metadata into PostgreSQL.
5. **Storage Migration:** Click **Migrate Test Cases to Azure** (or Local Storage). Test cases are converted into the exact expected format:
   - Input file: `test_cases/{problem_id}/{test_number}`
   - Output file: `test_cases/{problem_id}/{test_number}.a`
6. **Verification:** Verify uploaded test cases in your Azure Blob Console or local `media/test_cases/` folder.

---

## Storage Architecture (`problems/storage.py`)

The application enforces a **Storage Interface Pattern** (`BaseStorageProvider`) so storage implementations can be swapped seamlessly without altering views or business logic:

```python
class BaseStorageProvider(ABC):
    @abstractmethod
    def upload_test_case(self, problem_id, test_number, input_data, output_data): pass

    @abstractmethod
    def delete_test_cases(self, problem_id): pass
```

- **`AzureStorageProvider`**: Connects via `UsernamePasswordCredential` and uploads blobs to Azure Storage.
- **`LocalStorageProvider`**: Writes test cases locally to `media/test_cases/{problem_id}/{test_number}` and `.a` files when offline or testing.

---

## Submission Details

- **Author:** SDE + Teaching Intern Candidate
- **Repository:** Private GitHub Repository (Collaborator: `nalinabrol`)
- **Submission Email:** `nalin@algouniversity.com`