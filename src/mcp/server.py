"""FastMCP app shared by streamable HTTP (/mcp) and stdio."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from src.mcp.tools import register

_INSTRUCTIONS = (
    "DAPP VectorDB tools. Semantic search and embedding use a local "
    "all-mpnet-base-v2 model. vector_sql_query accepts one read-only SELECT "
    "against m_staging, m_embeddings, m_fact, or m_episodic. Database "
    "credentials stay on this server."
)

mcp = FastMCP(
    "dapp-memory",
    instructions=_INSTRUCTIONS,
    json_response=True,
    stateless_http=True,
    streamable_http_path="/mcp",
    # API key is the gate. Host allowlists reject private-IP Pavilion callers
    # and in-process tests (Host: testserver) with 421.
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    ),
)
register(mcp)

# Built at import so FastAPI can mount it and enter session_manager in its lifespan.
# A mounted sub-app's own lifespan does not run.
mcp_http_app = mcp.streamable_http_app()
