#!/usr/bin/env python3
"""
LLM API调用优化工具
功能：压缩prompt、缓存结果、统计token使用
"""

import hashlib
import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any

class LLMOptimizer:
    def __init__(self, cache_dir: str = ".llm_cache", cache_ttl_hours: int = 24):
        """
        初始化LLM优化器
        
        Args:
            cache_dir: 缓存目录路径
            cache_ttl_hours: 缓存有效期（小时）
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.cache_ttl = timedelta(hours=cache_ttl_hours)
        self.stats_file = self.cache_dir / "stats.json"
        self._load_stats()
    
    def _load_stats(self):
        """加载统计数据"""
        if self.stats_file.exists():
            with open(self.stats_file, 'r', encoding='utf-8') as f:
                self.stats = json.load(f)
        else:
            self.stats = {
                "total_calls": 0,
                "cached_calls": 0,
                "tokens_saved": 0,
                "cost_saved": 0.0
            }
    
    def _save_stats(self):
        """保存统计数据"""
        with open(self.stats_file, 'w', encoding='utf-8') as f:
            json.dump(self.stats, f, indent=2, ensure_ascii=False)
    
    def compress_prompt(self, text: str, method: str = "basic") -> str:
        """
        压缩prompt文本
        
        Args:
            text: 原始文本
            method: 压缩方法 (basic/aggressive)
        
        Returns:
            压缩后的文本
        """
        if method == "basic":
            # 基础压缩：移除多余空白、换行
            text = re.sub(r'\s+', ' ', text)
            text = re.sub(r'\n+', '\n', text)
            text = text.strip()
        
        elif method == "aggressive":
            # 激进压缩：移除冗余词汇、简化表达
            text = re.sub(r'\s+', ' ', text)
            # 移除常见冗余词
            redundant_phrases = [
                r'请问', r'能否', r'可以吗', r'谢谢', r'麻烦',
                r'非常感谢', r'不好意思', r'打扰了'
            ]
            for phrase in redundant_phrases:
                text = re.sub(phrase, '', text)
            text = text.strip()
        
        return text
    
    def get_cache_key(self, prompt: str, model: str = "default") -> str:
        """生成缓存键"""
        content = f"{model}:{prompt}"
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def get_cached_response(self, prompt: str, model: str = "default") -> Optional[Dict[str, Any]]:
        """
        从缓存获取响应
        
        Args:
            prompt: 用户prompt
            model: 模型名称
        
        Returns:
            缓存的响应，如果不存在或过期则返回None
        """
        cache_key = self.get_cache_key(prompt, model)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        if not cache_file.exists():
            return None
        
        with open(cache_file, 'r', encoding='utf-8') as f:
            cached = json.load(f)
        
        # 检查是否过期
        cached_time = datetime.fromisoformat(cached['timestamp'])
        if datetime.now() - cached_time > self.cache_ttl:
            cache_file.unlink()  # 删除过期缓存
            return None
        
        # 更新统计
        self.stats["cached_calls"] += 1
        self.stats["tokens_saved"] += cached.get("tokens", 0)
        self._save_stats()
        
        return cached
    
    def cache_response(self, prompt: str, response: str, 
                      tokens: int, model: str = "default", 
                      cost: float = 0.0):
        """
        缓存响应
        
        Args:
            prompt: 用户prompt
            response: 模型响应
            tokens: 消耗的token数
            model: 模型名称
            cost: 调用成本
        """
        cache_key = self.get_cache_key(prompt, model)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        cache_data = {
            "prompt": prompt,
            "response": response,
            "tokens": tokens,
            "cost": cost,
            "model": model,
            "timestamp": datetime.now().isoformat()
        }
        
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, indent=2, ensure_ascii=False)
        
        # 更新统计
        self.stats["total_calls"] += 1
        self._save_stats()
    
    def estimate_tokens(self, text: str) -> int:
        """
        估算文本的token数量（粗略估算）
        英文：~4字符=1token
        中文：~1.5字符=1token
        """
        # 统计中英文字符
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        english_chars = len(text) - chinese_chars
        
        tokens = int(chinese_chars / 1.5 + english_chars / 4)
        return tokens
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        cache_hit_rate = 0
        if self.stats["total_calls"] > 0:
            cache_hit_rate = (self.stats["cached_calls"] / 
                            self.stats["total_calls"]) * 100
        
        return {
            "总调用次数": self.stats["total_calls"],
            "缓存命中次数": self.stats["cached_calls"],
            "缓存命中率": f"{cache_hit_rate:.2f}%",
            "节省token数": self.stats["tokens_saved"],
            "节省成本": f"${self.stats['cost_saved']:.4f}"
        }
    
    def clear_cache(self, older_than_hours: Optional[int] = None):
        """
        清理缓存
        
        Args:
            older_than_hours: 清理多少小时之前的缓存，None则清空所有
        """
        if older_than_hours is None:
            # 清空所有缓存
            for cache_file in self.cache_dir.glob("*.json"):
                if cache_file.name != "stats.json":
                    cache_file.unlink()
            print("✅ 已清空所有缓存")
        else:
            # 清理过期缓存
            cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
            removed = 0
            for cache_file in self.cache_dir.glob("*.json"):
                if cache_file.name == "stats.json":
                    continue
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cached = json.load(f)
                cached_time = datetime.fromisoformat(cached['timestamp'])
                if cached_time < cutoff_time:
                    cache_file.unlink()
                    removed += 1
            print(f"✅ 已清理 {removed} 个过期缓存")


# 使用示例
if __name__ == "__main__":
    optimizer = LLMOptimizer()
    
    # 示例1: 压缩prompt
    original_prompt = """
    请问能否帮我分析一下今天的股票市场情况？
    我想了解一下哪些股票涨幅比较大，
    并且成交量也比较活跃的。非常感谢！
    """
    
    compressed = optimizer.compress_prompt(original_prompt, method="aggressive")
    print("原始prompt:", original_prompt)
    print("压缩后:", compressed)
    print(f"Token估算: {optimizer.estimate_tokens(original_prompt)} → {optimizer.estimate_tokens(compressed)}")
    print("")
    
    # 示例2: 缓存使用
    test_prompt = "分析AAPL股票"
    
    # 第一次调用（模拟）
    cached = optimizer.get_cached_response(test_prompt)
    if cached:
        print("✅ 命中缓存！")
        print(f"响应: {cached['response']}")
    else:
        print("❌ 无缓存，需要调用API")
        # 模拟API响应
        response = "AAPL当前价格180美元，涨幅2.5%"
        optimizer.cache_response(test_prompt, response, tokens=150, cost=0.003)
        print(f"响应: {response}")
    print("")
    
    # 第二次调用（命中缓存）
    cached = optimizer.get_cached_response(test_prompt)
    if cached:
        print("✅ 命中缓存！节省API调用")
        print(f"响应: {cached['response']}")
    print("")
    
    # 统计信息
    stats = optimizer.get_stats()
    print("📊 使用统计：")
    for key, value in stats.items():
        print(f"  {key}: {value}")
