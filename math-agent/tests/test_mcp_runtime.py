import asyncio, json, os, sys, unittest
from pathlib import Path
try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    HAVE=True
except ImportError:HAVE=False
@unittest.skipUnless(HAVE,'optional MCP SDK not installed')
class MCPTest(unittest.TestCase):
    def test_stdio_roundtrip(self):
        async def main():
            server=Path(__file__).resolve().parents[1]/'mcp_server.py'
            async with stdio_client(StdioServerParameters(command=sys.executable,args=[str(server)],env={'PYTHONDONTWRITEBYTECODE':'1'})) as (read,write):
                async with ClientSession(read,write) as s:
                    await s.initialize();tools=await s.list_tools()
                    self.assertEqual({t.name for t in tools.tools},{'math_routes','solve_math'})
                    a=await s.call_tool('solve_math',{'job_json':'{"kind":"nonadjacent_subsets","n":9,"k":3}'})
                    self.assertFalse(a.isError);self.assertIn('35',json.dumps([c.model_dump() for c in a.content],ensure_ascii=False))
                    b=await s.call_tool('solve_math',{'job_json':'{"kind":"shell"}'})
                    self.assertFalse(b.isError);self.assertIn('UNSUPPORTED',json.dumps([c.model_dump() for c in b.content]))
        asyncio.run(asyncio.wait_for(main(),30))
