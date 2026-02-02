# LLM API调用优化工具使用指南

## 功能特性

### 1. Prompt压缩
- **基础压缩**：移除多余空白、换行符
- **激进压缩**：移除冗余礼貌用语，保留核心语义
- **Token估算**：自动计算压缩前后的token数量

### 2. 智能缓存
- **自动缓存**：相同prompt的结果自动缓存24小时
- **缓存命中率统计**：实时追踪缓存效果
- **过期自动清理**：超时缓存自动删除

### 3. 成本追踪
- **Token统计**：记录每次调用的token消耗
- **成本计算**：追踪总节省成本
- **使用报告**：生成详细的调用统计

## 快速开始

```python
from llm_optimizer import LLMOptimizer

# 初始化优化器（缓存24小时）
optimizer = LLMOptimizer(cache_dir=".llm_cache", cache_ttl_hours=24)

# 1. 压缩prompt
original = "请问您能帮我分析一下今天的股票市场情况吗？非常感谢！"
compressed = optimizer.compress_prompt(original, method="aggressive")
print(f"原始: {original}")
print(f"压缩: {compressed}")

# 2. 检查缓存
cached = optimizer.get_cached_response(compressed)
if cached:
    print("✅ 使用缓存结果（节省API调用）")
    result = cached['response']
else:
    # 调用大模型API（此处为示例）
    result = call_your_llm_api(compressed)
    
    # 缓存结果（假设消耗150 tokens，成本$0.003）
    optimizer.cache_response(
        prompt=compressed,
        response=result,
        tokens=150,
        cost=0.003
    )

# 3. 查看统计
stats = optimizer.get_stats()
print(stats)
```

## 高级用法

### 与OpenAI集成
```python
import openai
from llm_optimizer import LLMOptimizer

optimizer = LLMOptimizer()

def optimized_gpt_call(prompt: str, model: str = "gpt-4"):
    # 1. 压缩prompt
    compressed = optimizer.compress_prompt(prompt, method="basic")
    
    # 2. 检查缓存
    cached = optimizer.get_cached_response(compressed, model=model)
    if cached:
        return cached['response']
    
    # 3. 调用API
    response = openai.ChatCompletion.create(
        model=model,
        messages=[{"role": "user", "content": compressed}]
    )
    
    result = response.choices[0].message.content
    tokens = response.usage.total_tokens
    
    # 4. 计算成本（GPT-4示例价格）
    cost = tokens * 0.00003  # $0.03/1K tokens
    
    # 5. 缓存结果
    optimizer.cache_response(compressed, result, tokens, model, cost)
    
    return result
```

### 批量优化
```python
# 批量处理多个查询
queries = [
    "分析AAPL股票",
    "分析TSLA股票",
    "分析NVDA股票"
]

for query in queries:
    compressed = optimizer.compress_prompt(query)
    # 检查缓存避免重复调用
    result = optimizer.get_cached_response(compressed)
    if not result:
        # 仅当缓存未命中时调用API
        result = call_api(compressed)
```

### 清理缓存
```python
# 清理12小时前的缓存
optimizer.clear_cache(older_than_hours=12)

# 清空所有缓存
optimizer.clear_cache()
```

## Token估算规则

- **中文字符**: ~1.5字符 = 1 token
- **英文字符**: ~4字符 = 1 token
- **代码**: ~3字符 = 1 token

## 成本节省策略

### 1. Prompt优化
```python
# ❌ 冗余prompt（~150 tokens）
bad_prompt = """
您好！非常感谢您的帮助！
我想请问一下，能否帮我分析一下今天AAPL这只股票的表现情况？
如果可以的话，麻烦您详细说明一下价格变化和成交量的情况。
再次感谢您的帮助！
"""

# ✅ 优化后（~30 tokens）
good_prompt = "分析AAPL股票：价格变化、成交量"
```

### 2. 批量请求合并
```python
# ❌ 多次单独调用（3次API调用）
analyze("AAPL")
analyze("TSLA")
analyze("NVDA")

# ✅ 合并请求（1次API调用）
analyze("分析AAPL、TSLA、NVDA的股票表现")
```

### 3. 结果复用
```python
# 对于重复查询，优先使用缓存
optimizer = LLMOptimizer(cache_ttl_hours=24)

# 第1次调用 → API请求
result1 = get_with_cache("今日股市分析")

# 第2次调用（24小时内）→ 缓存命中，节省成本
result2 = get_with_cache("今日股市分析")  
```

## 预期效果

使用本工具后，预期可实现：

- **Prompt压缩率**: 30-50%
- **缓存命中率**: 40-60%（重复查询场景）
- **总成本降低**: 50-70%

## 实际案例

### 股票分析场景
假设每日分析500只股票，每次调用消耗150 tokens（$0.0045）：

**未优化**:
- 500次调用 × $0.0045 = $2.25/天
- 月成本: $67.5

**优化后**:
- Prompt压缩节省40%: $1.35/天
- 缓存命中率50%: $0.675/天
- 月成本: $20.25
- **节省: 70% ($47.25/月)**

## 注意事项

1. **缓存时效**：根据数据实时性调整cache_ttl
2. **存储空间**：定期清理缓存避免占用过多磁盘
3. **Token估算**：实际token数可能略有偏差，建议结合API返回的实际值

## 扩展功能

可集成到现有项目：
- 股票分析工具
- 聊天机器人
- 文档问答系统
- 代码生成工具

---

💡 **提示**: 将此工具集成到您的工作流中，可显著降低LLM API调用成本！
