# Enterprise Odoo MCP Server: Multi-Tenant Agentic AI Architecture

A production-ready implementation of the **Model Context Protocol (MCP)** that securely bridges Large Language Models (LLMs) like ChatGPT with **Odoo ERP (Odoo.sh)**[cite: 1]. This system enables autonomous AI agents to interact dynamically with ERP data in real-time while strictly enforcing business logic and security protocols[cite: 1].

## 🚀 Project Overview & Production Context
This architecture was designed and deployed for an international group to integrate their **UAE and regional branches** directly into their ERP ecosystem[cite: 1]. 

The system utilizes a multi-tenant, containerized architecture that scales horizontally. In production, it successfully runs independent, isolated MCP servers on a single VPS infrastructure managed via **Traefik Reverse Proxy** for dynamic SSL/TLS routing, ensuring zero downtime and zero cross-tenant data leakage[cite: 1].

### Key Technical Achievements:
- **Zero-Downtime Multi-Tenancy:** Configured parallel independent MCP instances (`odoo-mcp-app` & `alrebat-mcp-app`) routing via different subdomains over HTTPS using Traefik[cite: 1].
- **Production Safety Measures:** Built-in programmatic human-in-the-loop validation for all destructive/mutating actions (Create, Update, Delete, Archive)[cite: 1].
- **Dynamic ERP Introspection:** Equipped the LLM with generic models search and inspection capabilities, moving away from hardcoded endpoints[cite: 1].

---

## 🛠️ System Architecture

```text
┌─────────────────┐       HTTPS (Traefik)      ┌────────────────────────┐
│  LLM / ChatGPT  │ ─────────────────────────> │   Dynamic Subdomains   │
└─────────────────┘                            └────────────────────────┘
                                                           │
                                        ┌──────────────────┴──────────────────┐
                                        ▼ (Port 8000)                         ▼ (Port 8002)
                            ┌───────────────────────┐             ┌───────────────────────┐
                            │  Instance 1: Core MCP │             │ Instance 2: UAE Branch│
                            │   (odoo-mcp-app)      │             │  (alrebat-mcp-app)   │
                            └───────────────────────┘             └───────────────────────┘
                                        │                                     │
                                        ▼ (XML-RPC)                           ▼ (XML-RPC)
                            ┌───────────────────────┐             ┌───────────────────────┐
                            │    Odoo ERP Core      │             │    Odoo.sh (UAE DB)   │
                            └───────────────────────┘             └───────────────────────┘

```

---

## 🧰 Available MCP Tools

The server exposes a comprehensive suite of tools divided into two layers:

### 🔍 Read & Introspection Tools (Autonomous)

* `check_odoo_connection`: Validates connection state and XML-RPC handshake authentication.


* `inspect_model`: Allows the LLM to query fields and structures of *any* native or custom Odoo model dynamically.


* `search_records`: High-performance querying with native support for domains, limits, field filtering, and dynamic sorting (e.g., `create_date desc`).


* `search_customers` / `search_products` / `search_invoices`: Pre-optimized helper tools for core business entities.



### 🔒 Action & Mutation Tools (Requires Explicit Approval)

To protect corporate data, all data mutation requests return a transaction preview and pause execution until an explicit `"APPROVE"` token is passed by the client:

* `create_record_with_approval`

* `update_record_with_approval`

* `delete_record_with_approval`

* `archive_record_with_approval`

* `call_method_with_approval`: Allows the LLM to trigger specific backend business logic and workflows native to Odoo.



---

## 🐳 Deployment & DevOps Stack

The solution is entirely containerized using **Docker** and **Docker Compose**, plugging seamlessly into central network infrastructures.

### Production Traefik Routing Configuration Snippet:

```yaml
labels:
  - "traefik.enable=true"
  - "traefik.http.routers.alrebat-mcp.rule=Host(`mcp-alrebat.yourdomain.com`)"
  - "traefik.http.routers.alrebat-mcp.entrypoints=websecure"
  - "traefik.http.routers.alrebat-mcp.tls.certresolver=myresolver"
  - "traefik.http.services.alrebat-mcp.loadbalancer.server.port=8000"

```

---

## 🔒 Security Best Practices Implemented

1. **Isolated Environments:** Hardened file permissions (`chmod 600 .env`) and isolated network layers (`n8n_default` internal network bridging).


2. **XML-RPC Tokenization:** Authenticates via Odoo generated User API Keys rather than raw user passwords, strictly restricting exposure.


3. **No Over-Privileged States:** Enforces a structural gateway within `server.py` that intercepts model manipulation before pushing payload commits to Odoo.

