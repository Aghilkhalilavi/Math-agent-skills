#!/usr/bin/env python3
"""Local stdio-only MCP server. Exposes typed computation; no filesystem, shell or network tool."""
from mcp.server.fastmcp import FastMCP
from agent_runtime import dispatch, ROUTE_CONTRACT

mcp=FastMCP('Math Agent 3.0')
@mcp.tool()
def solve_math(job_json:str)->dict:
    """Solve a bounded typed JSON math job. Consult math_routes for allowable keys; returns scoped evidence, not a proof of arbitrary claims."""
    return dispatch({'job_json':job_json})
@mcp.tool()
def math_routes()->str:
    """Return the supported operations and fixed coordinate/input conventions."""
    return ROUTE_CONTRACT
if __name__=='__main__':mcp.run(transport='stdio')
