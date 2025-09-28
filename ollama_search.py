from typing import Union
from rich import print
from ollama import WebFetchResponse, WebSearchResponse, chat, web_fetch, web_search

def fromat_tool_results( results: Union[WebFetchResponse, WebSearchResponse] ,
                        user_search: str):
    
    output = []

    if isinstance(results, WebSearchResponse):
        output.append(f"Search results for '{user_search}':")
        for result in results.results:
            output.append(f'{result.title}' if result.title else f'{result.content}')
            output.append(f'    URL: {result.url}')
            output.append(f'    Content: {result.content}')
            output.append('')
        return '\n'.join(output).rstrip()
    
    if isinstance(results, WebFetchResponse):
        output.append(f"Fetch results for '{user_search}':")
        output.extend(
            [
                f'Title: {results.title}',
                f'URL: {user_search}' if user_search else '',
                f'Content: {results.content}',
            ]
        )
        if results.links:
            output.append(f'Links: {", ".join(results.links)}')
        output.append('')
        return '\n'.join(output).rstrip()
    
    
