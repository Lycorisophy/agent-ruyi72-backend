"""
Web 内容获取工具
"""

import re
import httpx

from src.tools.base import BaseTool, Parameter, ToolResult


class WebFetchTool(BaseTool):
    """获取网页内容工具"""
    
    name = "WebFetch"
    description = "获取网页内容"
    category = "web"
    parameters = [
        Parameter(name="url", description="网页 URL", type="string", required=True),
        Parameter(name="max_length", description="最大内容长度", type="integer", required=False, default=10000),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """获取网页内容"""
        url = kwargs.get("url")
        max_length = kwargs.get("max_length", 10000)
        
        # URL 验证
        if not self._is_valid_url(url):
            return ToolResult(
                success=False,
                error="无效的 URL"
            )
        
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                
                content_type = response.headers.get("content-type", "")
                
                # 只处理 HTML 和纯文本
                if "text/html" not in content_type and "text/plain" not in content_type:
                    return ToolResult(
                        success=False,
                        error=f"不支持的内容类型: {content_type}"
                    )
                
                content = response.text
            
            # 提取正文
            text = self._extract_text(content)
            
            # 截断
            if len(text) > max_length:
                text = text[:max_length] + f"\n\n... (内容已截断，原始长度: {len(text)})"
            
            return ToolResult(
                success=True,
                content=text,
                metadata={"url": url, "length": len(text)}
            )
            
        except httpx.TimeoutException:
            return ToolResult(
                success=False,
                error="请求超时"
            )
        except httpx.HTTPError as e:
            return ToolResult(
                success=False,
                error=f"请求失败: {str(e)}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"获取失败: {str(e)}"
            )
    
    def _is_valid_url(self, url: str) -> bool:
        """验证 URL"""
        url_pattern = re.compile(
            r"^https?://"
            r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"
            r"localhost|"
            r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
            r"(?::\d+)?"
            r"(?:/?|[/?]\S+)$",
            re.IGNORECASE
        )
        return bool(url_pattern.match(url))
    
    def _extract_text(self, html: str) -> str:
        """提取 HTML 中的文本"""
        import re
        
        # 移除脚本和样式
        html = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL | re.IGNORECASE)
        
        # 移除注释
        html = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
        
        # 替换标签为换行
        html = re.sub(r"<br\s*/?>", "\n", html, flags=re.IGNORECASE)
        html = re.sub(r"</p>", "\n\n", html, flags=re.IGNORECASE)
        html = re.sub(r"</div>", "\n", html, flags=re.IGNORECASE)
        html = re.sub(r"</h[1-6]>", "\n\n", html, flags=re.IGNORECASE)
        html = re.sub(r"</li>", "\n", html, flags=re.IGNORECASE)
        
        # 移除所有 HTML 标签
        text = re.sub(r"<[^>]+>", "", html)
        
        # 清理空白
        text = re.sub(r"\n\s*\n", "\n\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = text.strip()
        
        return text
