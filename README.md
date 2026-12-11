
# FinSight AI

### AI-Powered Financial Intelligence and Analytics Platform

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green)
![React](https://img.shields.io/badge/React-TypeScript-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-blue)
![Redis](https://img.shields.io/badge/Redis-Rate_Limiting-red)
![Docker](https://img.shields.io/badge/Docker-Containerization-blue)
![TensorFlow](https://img.shields.io/badge/TensorFlow-Deep_Learning-orange)

## Project Overview

FinSight AI is a full-stack financial intelligence
platform designed to combine market analysis,
machine learning, explainable AI, portfolio management,
risk analytics and secure account management within
a unified dashboard.

The platform integrates historical market data,
technical indicators and predictive models to support
data-driven financial research.

## Key Features

### Market Intelligence

- Historical stock market data
- Interactive candlestick charts
- Stock search and market exploration
- Indian and international equity analysis
- Company information and fundamental analysis

### Technical Analysis

- Relative Strength Index (RSI)
- Moving Average Convergence Divergence (MACD)
- Simple and exponential moving averages
- Bollinger Bands
- Momentum and volatility analysis
- Volume analysis
- Composite financial intelligence scores

### Machine Learning

- Linear Regression
- Logistic Regression
- Random Forest
- XGBoost
- Long Short-Term Memory (LSTM)
- Baseline model comparisons
- 1-day, 5-day and 10-day prediction horizons
- Feature engineering
- Chronological dataset splitting
- Validation-based model selection
- Walk-forward evaluation

### Explainable AI

- SHAP feature importance
- Global feature rankings
- Signed feature contributions
- Individual prediction explanations
- Model performance visualization

### Portfolio Management

- Multiple user-specific portfolios
- Stock holding management
- Investment valuation
- Unrealized profit and loss
- Stock and sector allocation
- Portfolio concentration analysis
- Historical performance reconstruction

### Risk Analytics

- Sharpe ratio
- Sortino ratio
- Maximum drawdown
- Annualized volatility
- Beta and alpha
- Benchmark comparison
- Monthly performance analysis

### Strategy Backtesting

- Historical trading simulation
- Transaction cost modeling
- Slippage modeling
- Capital allocation
- Equity curves
- Trade history
- Stock-level performance
- CSV export

### Application Security

- Argon2id password hashing
- JWT-based authentication
- HttpOnly refresh token cookies
- Refresh token rotation
- Refresh session revocation
- Resource ownership authorization
- User-specific portfolios and watchlists
- API rate limiting
- Redis-based distributed rate limiting
- Request payload size restrictions
- Security response headers
- Security event logging

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI | Tailwind CSS, Recharts, Lucide |
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| Machine Learning | Scikit-learn, XGBoost |
| Deep Learning | TensorFlow, Keras, LSTM |
| Explainable AI | SHAP |
| Data Processing | Pandas, NumPy |
| Market Data | Yahoo Finance |
| Authentication | JWT, Argon2id |
| Rate Limiting | Redis |
| Deployment | Docker, Docker Compose, Nginx |
| Testing | Pytest, ESLint |

## System Architecture

```mermaid
flowchart TD
    A[React TypeScript Dashboard] --> B[Nginx Reverse Proxy]
    B --> C[FastAPI Backend]

    C --> D[Authentication and Authorization]
    C --> E[Financial Intelligence Engine]
    C --> F[Machine Learning Engine]
    C --> G[Portfolio and Risk Analytics]

    D --> H[PostgreSQL]
    D --> I[Redis Rate Limiter]

    E --> J[Yahoo Finance]
    F --> K[Trained Model Artifacts]
    F --> L[SHAP Explainability]
    G --> H
```

## Machine Learning Pipeline

```mermaid
flowchart LR
    A[Market Data] --> B[Data Cleaning]
    B --> C[Feature Engineering]
    C --> D[Target Generation]
    D --> E[Chronological Splitting]
    E --> F[Model Training]
    F --> G[Validation]
    G --> H[Model Selection]
    H --> I[Test Evaluation]
    I --> J[Predictions]
    J --> K[SHAP Explanations]
```

## Project Structure

```text
FinSight-AI/
├── backend/
│   ├── api/
│   ├── database/
│   ├── models/
│   ├── services/
│   ├── security/
│   ├── ml/
│   └── main.py
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── auth/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── pages/
│   │   └── utils/
│   ├── Dockerfile
│   └── nginx.conf
├── data/
├── ml_models/
├── tests/
├── docs/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .gitignore
└── README.md
```

## Local Installation

### Prerequisites

- Python 3.11
- Node.js
- PostgreSQL
- Git
- Docker Desktop for containerized execution

### Backend Setup

Create and activate a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Configure the local environment variables and
initialize the PostgreSQL database before starting
the backend.

```powershell
python -m uvicorn backend.main:app --reload
```

Backend URL:

http://localhost:8000

API documentation:

http://localhost:8000/docs

### Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL:

http://localhost:5173

## Docker Setup

Configure `.env.docker` with the database credentials,
JWT secret and required application settings.

Start PostgreSQL and Redis:

```powershell
docker compose --env-file .env.docker up -d postgres redis
```

Build the backend:

```powershell
docker compose --env-file .env.docker build backend
```

Initialize the database:

```powershell
docker compose --env-file .env.docker run --rm backend python -m backend.database.init_docker
```

Apply ownership migration:

```powershell
docker compose --env-file .env.docker run --rm backend python -m backend.database.migrate_ownership
```

Start the application:

```powershell
docker compose --env-file .env.docker up -d --build
```

Application URL:

http://localhost:8080

## Environment Variables

| Variable | Purpose |
|---|---|
| DB_HOST | PostgreSQL hostname |
| DB_PORT | PostgreSQL port |
| DB_NAME | Database name |
| DB_USER | Database username |
| DB_PASSWORD | Database password |
| JWT_SECRET_KEY | JWT signing secret |
| APP_ENV | Application environment |
| COOKIE_SECURE | Secure cookie configuration |
| ALLOWED_ORIGINS | Allowed authentication origins |
| REDIS_URL | Redis connection URL |

Never commit real environment files or credentials.

## Machine Learning Artifacts

Trained models and generated datasets are excluded
from the source repository.

The required model artifacts must be generated
using the training pipeline or supplied separately
before running prediction and backtesting modules.

## Testing

Run backend tests:

```powershell
python -m pytest tests/ -v
```

Run frontend checks:

```powershell
cd frontend
npm run build
npm run lint
```

## Security Considerations

The platform implements authentication, resource
ownership checks, password hashing, session rotation,
rate limiting and security headers.

Production use requires further security validation,
HTTPS configuration, dependency auditing and
deployment-specific hardening.

## Limitations

- Market data availability depends on external providers.
- Predictions do not guarantee future stock performance.
- Historical backtesting does not guarantee future returns.
- Transaction costs and slippage are modeled assumptions.
- Historical portfolio reconstruction is not a complete
  transaction-ledger-based performance calculation.
- Existing JWT access tokens may remain valid until expiry
  after refresh session revocation.
- Full containerized integration testing is pending.
- The project is intended for local demonstration.

## Future Improvements

- Real-time market data streaming
- Financial news sentiment analysis
- Additional machine learning models
- Portfolio optimization
- Multi-factor authentication
- Immediate access token revocation
- Enhanced automated security testing

## Disclaimer

FinSight AI is an educational and financial research
project. It does not provide professional investment
advice or execute real financial transactions.

## Author

**Manas Singh**

B.Tech - Computer Science and Engineering
(Cyber Security)

Manipal Institute of Technology, Bengaluru

## Project Status

Core application implemented.
Local integration and security validation ongoing.
