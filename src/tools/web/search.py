"""
Web 搜索工具
"""

import httpx

from src.tools.base import BaseTool, Parameter, ToolResult


class WebSearchTool(BaseTool):
    """网络搜索工具"""
    
    name = "WebSearch"
    description = "搜索互联网获取相关信息"
    category = "web"
    parameters = [
        Parameter(name="query", description="搜索查询", type="string", required=True),
        Parameter(name="max_results", description="最大结果数量", type="integer", required=False, default=5),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行搜索"""
        query = kwargs.get("query")
        max_results = kwargs.get("max_results", 5)
        
        try:
            # 使用 DuckDuckGo API（免费无需 API Key）
            url = "https://api.duckduckgo.com/"
            params = {
                "q": query,
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1",
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
            
            # 提取结果
            results = []
            
            # 主题摘要
            if data.get("AbstractText"):
                results.append({
                    "title": data.get("Heading", query),
                    "snippet": data["AbstractText"],
                    "url": data.get("AbstractURL", ""),
                })
            
            # 相关主题
            for topic in data.get("RelatedTopics", [])[:max_results]:
                if "Text" in topic:
                    results.append({
                        "title": topic.get("Text", "")[:100],
                        "snippet": topic["Text"],
                        "url": topic.get("FirstURL", ""),
                    })
            
            if not results:
                return ToolResult(
                    success=True,
                    content="未找到相关结果",
                    metadata={"query": query}
                )
            
            # 格式化输出
            output = []
            for i, r in enumerate(results[:max_results], 1):
                output.append(f"{i}. {r['title']}\n   {r['snippet']}")
                if r.get("url"):
                    output.append(f"   URL: {r['url']}")
                output.append("")
            
            return ToolResult(
                success=True,
                content="\n".join(output),
                metadata={"query": query, "count": len(results)}
            )
            
        except httpx.TimeoutException:
            return ToolResult(
                success=False,
                error="搜索请求超时"
            )
        except httpx.HTTPError as e:
            return ToolResult(
                success=False,
                error=f"搜索请求失败: {str(e)}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"搜索失败: {str(e)}"
            )
