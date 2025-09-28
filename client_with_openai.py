from dotenv import load_dotenv
import os

load_dotenv()

import asyncio
from openai import AsyncOpenAI
from fastmcp import Client as MCPClient

llm_client = AsyncOpenAI()
mcp_client = MCPClient("server.py")

async def query_llm(question: str) -> str:
    response = await llm_client.responses.create(
        model="gpt-4o-mini",
        input=[ {"role": "user", "content": question} ],
    )
    return response.output_text

async def main():
    async with mcp_client:
        print(f"MCP Client connected: {mcp_client.is_connected()}")

        tools = await mcp_client.list_tools()
        print("Available tools:")
        for tool in tools:
            print(f" - {tool.name}, {tool}")
            print( getattr(tool, "inputSchema", "") )

        while True:
            question = input("Ask a question: ")
            if question.strip().lower() in {"exit", "quit"}:
                break
            answer = await query_llm(question)
            print(f"LLM answer: {answer}")
    
    print(f"MCP Client connected: {mcp_client.is_connected()}")

if __name__ == "__main__":
    asyncio.run(main())

