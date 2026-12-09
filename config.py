"""全局配置。要换模型，只需要改这一个地方。"""

MODEL_NAME = "gemini-3.5-flash-lite"

# researcher 最多循环搜索几轮，防止无限循环
MAX_ITERATIONS = 3