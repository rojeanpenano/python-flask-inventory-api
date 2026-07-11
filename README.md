# Inventory Management API

A cloud-based inventory backend built with **Python + Flask**, deployed serverless on **Azure Functions**, with **Azure Cosmos DB** for data and **Azure Blob Storage** for images. Developed during my backend engineering internship at **Hacktiv Colab Inc.** (July–August 2025).

The API manages the full inventory lifecycle — items, categories, suppliers, stock transactions, and product images — through modular CRUD endpoints with strict request validation.

## Architecture

```
                        ┌─────────────────────────────┐
                        │       Azure Functions       │
                        │  (catch-all HTTP trigger)   │
                        │   function_app.py → wsgi    │
                        └──────────────┬──────────────┘
                                       │ WsgiMiddleware
                        ┌──────────────▼──────────────┐
                        │          Flask app          │
                        │           app.py            │
                        └──────────────┬──────────────┘
              ┌───────────┬────────────┼────────────┬───────────┐
              ▼           ▼            ▼            ▼           ▼
           items      categories   suppliers  transactions   images
        (blueprint)  (blueprint)  (blueprint)  (blueprint) (blueprint)
              │           │            │            │           │
              ▼           ▼            ▼            ▼           ▼
        ┌─────────────────────────────────────────────┐   ┌───────────┐
        │              Azure Cosmos DB                │   │Azure Blob │
        │  Inventory · Categories · Supplier ·        │   │  Storage  │
        │  Transaction (containers)                   │   └───────────┘
        └─────────────────────────────────────────────┘
```

- **Modular blueprints** — each domain (items, categories, suppliers, transactions, images) is an independent Flask blueprint with its own routes, registered in a minimal `app.py`.
- **Dual run modes** — the same Flask app runs locally (`python app.py`) or serverless: `function_app.py` exposes a catch-all Azure Functions HTTP trigger and forwards every request to Flask through `WsgiMiddleware`.
- **Validation at the boundary** — every write endpoint validates its JSON body against a Pydantic model before touching the database. Invalid requests return `400` with structured field-level errors.

## Project structure

```
├── app.py                    # Flask app — blueprint composition only
├── function_app.py           # Azure Functions entry (catch-all HTTP route)
├── wsgi.py                   # WsgiMiddleware bridge (Functions → Flask)
├── startup.py                # sys.path setup for Azure's .python_packages
├── models.py                 # Pydantic request models (create / put / patch variants)
├── routes/
│   ├── items.py              # /api/items
│   ├── categories.py         # /api/categories
│   ├── suppliers.py          # /api/suppliers
│   ├── transactions.py       # /api/transactions
│   └── images.py             # /api/upload-image
├── database_and_storage/
│   ├── db_client.py          # Cosmos DB client (env-configured)
│   └── blob_client.py        # Blob Storage client (auto-creates container)
├── utils/
│   └── helpers.py            # Container access, lookups, code generation
├── sample-images/            # Sample files for testing image upload
├── host.json                 # Azure Functions host configuration
└── requirements.txt
```

## API reference

### Items — `/api/items`

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/items` | List all items |
| `POST` | `/api/items` | Create an item (name, price, quantity, category) |
| `PUT` | `/api/items/<id>` | Full update of an item |
| `PATCH` | `/api/items/<id>` | Partial update |
| `DELETE` | `/api/items/<id>` | Delete an item |

### Categories — `/api/categories`

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/categories` | List all categories |
| `POST` | `/api/categories` | Create a category |
| `PUT` | `/api/categories/<id>` | Full update |
| `PATCH` | `/api/categories/<id>` | Partial update |
| `DELETE` | `/api/categories/<id>` | Delete a category |

### Suppliers — `/api/suppliers`

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/suppliers` | List all suppliers |
| `POST` | `/api/suppliers` | Create a supplier (single / multi-corp type) |
| `PUT` | `/api/suppliers/<id>` | Full update (name is immutable by design) |
| `PATCH` | `/api/suppliers/<id>` | Partial update |
| `DELETE` | `/api/suppliers/<id>` | Delete a supplier |

### Transactions — `/api/transactions`

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/transactions` | List transactions |
| `POST` | `/api/transactions` | Record a Stock In / Stock Out transaction |
| `PATCH` | `/api/transactions/<id>` | Update buyer info, payment method, remarks, status |
| `DELETE` | `/api/transactions/<id>` | Delete a transaction |

### Images — `/api/upload-image`

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/upload-image` | Multipart file upload → Azure Blob Storage; returns the blob URL |

## Transaction integrity

Stock transactions touch two Cosmos DB containers (`Transaction` and `Inventory`), which have no shared native transaction. The `POST /api/transactions` endpoint handles this with a **two-pass design with compensating rollback**:

1. **Pass A — validate everything, mutate nothing.** Every line item is checked for existence and (for Stock Out) stock sufficiency; totals, discounts, and payment sufficiency are computed. Any failure rejects the request before the database changes.
2. **Pass B — mutate, with rollback.** Inventory quantities are updated, then the transaction record is written. If the write fails, all mutated quantities are restored to their original values, keeping inventory consistent.

Transaction records store **price snapshots** per line item, so historical transactions remain accurate even after item prices change.

Business rules enforced by validation:

- `Stock Out` requires `BuyerName`, `BuyerPaymentAmount`, and `PaymentMethod` (enforced by a conditional Pydantic validator).
- Payment must cover the computed amount due, including the optional discount.
- Supported payment methods: Cash, Card, GCash, Maya.

## Running locally

Requirements: Python 3.10+, an Azure Cosmos DB account, and an Azure Storage account.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
#    Create a .env file in the project root:
COSMOS_CONN_STRING=<your Cosmos DB connection string>
COSMOS_DB_NAME=<your Cosmos database name>
BLOB_CONN_STRING=<your Storage account connection string>
BLOB_CONTAINER_NAME=<your blob container name>

# 3. Run the Flask dev server
python app.py
```

The Cosmos database is expected to contain the containers `Inventory`, `Categories`, `Supplier`, and `Transaction`. The blob container is created automatically if it doesn't exist.

### Running as an Azure Function

The repo includes the full Azure Functions configuration (`function_app.py`, `host.json`). With the [Azure Functions Core Tools](https://learn.microsoft.com/azure/azure-functions/functions-run-local) installed:

```bash
func start
```

All Flask routes are served through a single anonymous HTTP trigger.

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python |
| Web framework | Flask 3 (blueprints) |
| Validation | Pydantic |
| Serverless runtime | Azure Functions (WSGI middleware) |
| Database | Azure Cosmos DB (NoSQL) |
| File storage | Azure Blob Storage |
| Config | python-dotenv |
| API testing | Postman |

## Roadmap

- Parameterized Cosmos DB queries throughout the data helpers
- Authentication and role-based authorization
- Pagination and filtering on list endpoints
- Automated tests (pytest) and CI
- Configurable discount rules (currently a fixed rate)
