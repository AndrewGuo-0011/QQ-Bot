"""
QQ 群机器人主服务
接收 go-cqhttp 上报的消息，解析指令，调用通义百炼大模型，回复消息
"""
import logging
from typing import Tuple

from fastapi import FastAPI, Request
import httpx
from openai import OpenAI

from config import Config

# ========== 日志配置 ==========
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)

# ========== 初始化 ==========
app = FastAPI(title="QQ Bot")

# 通义百炼客户端
if Config.DASHSCOPE_API_KEY:
    llm_client = OpenAI(
        api_key=Config.DASHSCOPE_API_KEY,
        base_url=Config.DASHSCOPE_BASE_URL,
    )
    logger.info(f"通义百炼客户端初始化成功，模型：{Config.DASHSCOPE_MODEL}")
else:
    llm_client = None
    logger.warning("未配置 DASHSCOPE_API_KEY，大模型功能将不可用")


# ========== 工具函数 ==========

def parse_command(content: str) -> Tuple[str, str]:
    """
    解析指令和参数
    例如：'问 今天天气怎么样？' -> ('问', '今天天气怎么样？')
    """
    content = content.strip()
    if not content:
        return "", ""
    
    parts = content.split(maxsplit=1)
    cmd = parts[0]
    args = parts[1] if len(parts) > 1 else ""
    return cmd, args


async def call_llm(prompt: str, user_id: int = None) -> str:
    """
    调用通义百炼大模型
    """
    if not llm_client:
        return "❌ 大模型服务未配置，请联系管理员设置 DASHSCOPE_API_KEY"
    
    try:
        logger.info(f"调用大模型，用户：{user_id}，提示词长度：{len(prompt)}")
        
        completion = llm_client.chat.completions.create(
            model=Config.DASHSCOPE_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "你是一个 QQ 群聊天机器人助手，回答要简洁、有条理、友好。",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=Config.TEMPERATURE,
        )
        
        reply = completion.choices[0].message.content
        logger.info(f"大模型返回，长度：{len(reply)}")
        return reply
        
    except Exception as e:
        logger.error(f"调用大模型失败：{e}", exc_info=True)
        return f"❌ 调用大模型时出错：{str(e)}"


async def send_group_message(group_id: int, message: str):
    """
    通过 go-cqhttp HTTP API 发送群消息
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{Config.CQHTTP_API_URL}/send_group_msg",
                json={
                    "group_id": group_id,
                    "message": message,
                },
                timeout=10,
            )
            
            if response.status_code == 200:
                logger.info(f"消息已发送到群 {group_id}")
            else:
                logger.error(f"发送消息失败，状态码：{response.status_code}")
                
    except Exception as e:
        logger.error(f"发送群消息时出错：{e}", exc_info=True)


def check_permission(group_id: int, user_id: int) -> Tuple[bool, str]:
    """
    检查权限
    返回：(是否允许, 错误消息)
    """
    # 检查群白名单
    if Config.GROUP_WHITELIST is not None:
        if group_id not in Config.GROUP_WHITELIST:
            return False, "❌ 本群未开通机器人服务"
    
    # 检查用户白名单
    if Config.USER_WHITELIST is not None:
        if user_id not in Config.USER_WHITELIST:
            return False, "❌ 你没有使用大模型的权限"
    
    return True, ""


# ========== 指令处理 ==========

async def handle_help_command() -> str:
    """处理帮助指令"""
    prefix = Config.COMMAND_PREFIX
    return f"""🤖 机器人指令帮助

{prefix}问 <问题> —— 向大模型提问
{prefix}help —— 显示此帮助信息

示例：
{prefix}问 什么是人工智能？
{prefix}问 用 Python 写一个快速排序"""


async def handle_ask_command(args: str, user_id: int) -> str:
    """处理提问指令"""
    if not args:
        return f"❌ 用法：{Config.COMMAND_PREFIX}问 <你的问题>"
    
    return await call_llm(args, user_id)


# ========== FastAPI 路由 ==========

@app.get("/")
async def root():
    """健康检查接口"""
    return {
        "status": "ok",
        "service": "QQ Bot",
        "llm_configured": llm_client is not None,
    }


@app.post("/qq/event")
async def handle_qq_event(request: Request):
    """
    接收 go-cqhttp 上报的事件
    """
    try:
        data = await request.json()
        
        # 只处理群消息
        if data.get("post_type") != "message":
            return {"status": "ignored"}
        if data.get("message_type") != "group":
            return {"status": "ignored"}
        
        # 提取消息内容
        message = data.get("raw_message") or data.get("message", "")
        group_id = data.get("group_id")
        user_id = data.get("user_id")
        
        if not isinstance(message, str):
            return {"status": "ignored"}
        
        logger.info(f"收到群 {group_id} 用户 {user_id} 的消息：{message[:50]}...")
        
        # 只处理以指定前缀开头的消息
        if not message.startswith(Config.COMMAND_PREFIX):
            return {"status": "ignored"}
        
        # 去掉前缀，解析指令
        content = message[len(Config.COMMAND_PREFIX):].strip()
        cmd, args = parse_command(content)
        
        if not cmd:
            return {"status": "ignored"}
        
        logger.info(f"解析指令：cmd={cmd}, args={args[:50] if args else ''}")
        
        # 检查权限
        allowed, error_msg = check_permission(group_id, user_id)
        if not allowed:
            await send_group_message(group_id, error_msg)
            return {"status": "permission_denied"}
        
        # 根据指令分发处理
        reply = None
        
        if cmd in ("help", "帮助", "h"):
            reply = await handle_help_command()
        
        elif cmd in ("问", "ask", "q"):
            reply = await handle_ask_command(args, user_id)
        
        else:
            reply = f"❌ 未知指令：{cmd}\n使用 {Config.COMMAND_PREFIX}help 查看帮助"
        
        # 发送回复
        if reply and group_id:
            await send_group_message(group_id, reply)
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"处理消息时出错：{e}", exc_info=True)
        return {"status": "error", "message": str(e)}


# ========== 启动入口 ==========

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"启动机器人服务，监听 {Config.BOT_HOST}:{Config.BOT_PORT}")
    uvicorn.run(
        "bot:app",
        host=Config.BOT_HOST,
        port=Config.BOT_PORT,
        reload=False,  # 生产环境建议关闭热重载
    )
