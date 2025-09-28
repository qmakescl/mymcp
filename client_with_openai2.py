from dotenv import load_dotenv
import os

load_dotenv()

import asyncio
import json
from openai import AsyncOpenAI
from fastmcp import Client as MCPClient
from typing import Any, Dict, List, Optional

llm_client = AsyncOpenAI()
mcp_client = MCPClient("server.py")

# MCP -> OpenAI tool schema 변환
def to_openai_schema(tool: Any) -> Dict[str, Any]:
    raw_schema = ( getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None) or getattr(tool, "parameters", None) )

    if raw_schema is None:
        # raw_schema 가 비어 있을 때 기본 스키마 설정
        schema: Dict[str, Any] = {"type": "object", "properties": {}, "additionalProperties": True}
    elif isinstance(raw_schema, dict):
        # dictionary 이면 그대로 가져오기
        schema = raw_schema
    elif hasattr(raw_schema, "model_json_schema"):
        # json 스키마를 가지고 있으면 이를 반환
        schema = raw_schema.model_json_schema()
    elif isinstance(raw_schema, list):
        # list 인 경우 변환
        props, required = {}, []
        for p in raw_schema:
            props[ p["name"] ] = {
                "type": p["type"],
                "description": p.get("description", ""),
            }
            if p.get("required", True):
                required.append( p["name"] )
        schema = {"type": "object", "properties": props}
        if required:
            schema["required"] = required   
    else:
        # 그 외의 경우 기본 스키마 설정
        schema = {"type": "object", "properties": {}, "additionalProperties": True}

    # 필수키 보강
    schema.setdefault("type", "object")
    schema.setdefault("properties", {})
    if "required" not in schema:
        schema["required"] = list(schema["properties"].keys())

    # Tool 정의 스키마 반환(JSON)
    return {
        "type": "function",
        "name": tool.name,
        "description": getattr(tool, "description", "") or "",
        "parameters": schema,
    }

async def query_llm(question: str, tool_schemas: List[ Dict[str, Any] ]) -> str:
    response = await llm_client.responses.create(
        model = "gpt-4o-mini",
        input = [ {"role": "user", "content": question} ],
        tools = tool_schemas,
    )

    # 도구 호출 여부에 따라 호출이 없으면 답변 바로 반환
    tool_calls = [o for o in response.output if getattr(o, "type", "") == "function_call"]
    if not tool_calls:
        print("No tool call")
        return response.output_text

    # next_innput에 user 질문 유지 : 도구 호출이 있으면 도구 호출 결과를 반영하여 다시 질문
    next_input:List[Any] = [ {"role": "user", "content": question} ]

    # 각 tool 의 호출 처리
    for call in tool_calls:
        tool_name = call.name
        args = call.arguments
        print(f"Tool call: {tool_name}, id: {call.call_id}, args: {args}")

        if isinstance(args, str):
            args = json.loads(args)
            print(f"args (str): {args}")
        
        result = await mcp_client.call_tool(tool_name, args or {})

        # 호출을 메시지에 반영
        next_input.append( call )

        # 실행결과를 function_call_output 으로 추가
        next_input.append( {
            "type": "function_call_output",
            "call_id": call.call_id,
            "output": str(result),
        } )

        # 도구 호출 결과를 반영한 LLM 재호출
        final = await llm_client.responses.create(
            model = "gpt-4o-mini",
            input = next_input
        )
        return final.output_text

        

        # 도구 호출 결과를 어시스턴트 메시지로 추가
        #next_input.append( {"role": "assistant", "content": None, "function_call": {"name": tool_name, "arguments": json.dumps(tool_args)} } )
        #next_input.append( {"role": "function", "name": tool_name, "content": str(tool_result)} )


async def main():
    async with mcp_client:
        print(f"MCP Client connected: {mcp_client.is_connected()}")

        mcp_tools = await mcp_client.list_tools()

        tool_schemas = [to_openai_schema(tool) for tool in mcp_tools]

        while True:
            question = input("Ask a question: ")
            if question.strip().lower() in {"exit", "quit"}:
                break
            answer = await query_llm(question, tool_schemas)
            print(f"LLM answer: {answer}")
    
    print(f"MCP Client connected: {mcp_client.is_connected()}")

if __name__ == "__main__":
    asyncio.run(main())

