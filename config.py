"""
配置管理模块
从环境变量读取配置，适合本地开发和 Linux 部署
"""
import os
from typing import Optional


class Config:
    """机器人配置"""
    
    # ========== 通义百炼配置 ==========
    # 从阿里云百炼平台获取 API Key
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    
    # 通义百炼 OpenAI 兼容接口地址
    # 中国大陆北京地域
    DASHSCOPE_BASE_URL: str = os.getenv(
        "DASHSCOPE_BASE_URL",
        "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    
    # 使用的模型，可选：qwen-plus、qwen-max、qwen3-max 等
    DASHSCOPE_MODEL: str = os.getenv("DASHSCOPE_MODEL", "qwen-plus")
    
    # 模型温度参数，控制创造性 (0-1)
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))
    
    # ========== go-cqhttp 配置 ==========
    # go-cqhttp HTTP API 地址
    CQHTTP_API_URL: str = os.getenv("CQHTTP_API_URL", "http://127.0.0.1:5700")
    
    # ========== 机器人配置 ==========
    # 指令前缀
    COMMAND_PREFIX: str = os.getenv("COMMAND_PREFIX", "#")
    
    # Bot 监听的主机和端口
    BOT_HOST: str = os.getenv("BOT_HOST", "0.0.0.0")
    BOT_PORT: int = int(os.getenv("BOT_PORT", "8000"))
    
    # ========== 可选：权限控制 ==========
    # 允许使用机器人的 QQ 群 ID 列表（空则不限制）
    # 格式：GROUP_WHITELIST=123456,789012
    GROUP_WHITELIST: Optional[list] = None
    
    @classmethod
    def load_group_whitelist(cls):
        """加载群白名单"""
        whitelist_str = os.getenv("GROUP_WHITELIST", "")
        if whitelist_str:
            cls.GROUP_WHITELIST = [
                int(gid.strip()) for gid in whitelist_str.split(",") if gid.strip()
            ]
    
    # 允许使用大模型的 QQ 用户 ID 列表（空则不限制）
    USER_WHITELIST: Optional[list] = None
    
    @classmethod
    def load_user_whitelist(cls):
        """加载用户白名单"""
        whitelist_str = os.getenv("USER_WHITELIST", "")
        if whitelist_str:
            cls.USER_WHITELIST = [
                int(uid.strip()) for uid in whitelist_str.split(",") if uid.strip()
            ]


# 加载白名单配置
Config.load_group_whitelist()
Config.load_user_whitelist()
