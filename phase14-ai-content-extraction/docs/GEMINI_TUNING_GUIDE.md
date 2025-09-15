# Gemini API 参数调优指南

## 概述

Phase 14 支持通过 `config/settings.yaml` 完全配置 Gemini API 的所有参数，无需修改代码即可进行调优。

## 配置结构

```yaml
gemini:
  # 基础设置
  model: "gemini-2.5-flash"           # 模型版本
  prompt_file: "config/prompts/default.txt"  # 提示词文件
  timeout: 120                        # API 超时时间（秒）
  max_retries: 3                      # 最大重试次数

  # 重试机制参数
  base_delay: 2.0                     # 重试基础延迟（秒）
  max_delay: 60.0                     # 最大重试延迟（秒）
  jitter: 0.1                         # 延迟抖动比例（0.0-1.0）

  # 生成参数
  generation_config:
    temperature: 0.1                  # 生成温度（0.0-2.0）
    max_output_tokens: 8192           # 最大输出 token 数
    top_p: 0.8                        # 核心采样概率（0.0-1.0）
    top_k: 40                         # 候选词汇数量（1-100）
```

## 参数详解

### 生成质量参数

#### `temperature` (0.0-2.0)
- **作用**: 控制输出的随机性和创造性
- **低值 (0.0-0.3)**: 更一致、更可预测的输出，适合结构化内容
- **中值 (0.4-0.8)**: 平衡一致性和多样性
- **高值 (0.9-2.0)**: 更有创意，但可能不一致

```yaml
# 高一致性配置（推荐用于内容清洗）
temperature: 0.1

# 平衡配置
temperature: 0.5

# 高创造性配置
temperature: 1.0
```

#### `top_p` (0.0-1.0)
- **作用**: 核心采样，控制考虑的词汇范围
- **低值 (0.1-0.5)**: 更保守的词汇选择
- **高值 (0.8-1.0)**: 更丰富的词汇选择

#### `top_k` (1-100)
- **作用**: 限制候选词汇数量
- **低值 (1-20)**: 更集中的词汇选择
- **高值 (40-100)**: 更多样的词汇选择

#### `max_output_tokens`
- **作用**: 限制输出长度
- **短文章**: 4096-8192
- **长文章**: 8192-16384
- **超长内容**: 16384+

### 重试机制参数

#### `timeout` (秒)
- **短超时 (60-90s)**: 快速失败，适合简单内容
- **中等超时 (120-180s)**: 平衡速度和成功率
- **长超时 (240s+)**: 处理复杂内容，提高成功率

#### `max_retries`
- **保守 (1-2)**: 快速处理，降低成本
- **平衡 (3-5)**: 提高成功率
- **激进 (5+)**: 最大化成功率

#### `base_delay` / `max_delay`
- **快速重试**: base_delay=1.0, max_delay=30.0
- **标准重试**: base_delay=2.0, max_delay=60.0
- **保守重试**: base_delay=3.0, max_delay=120.0

## 场景化配置

### 高质量内容清洗
```yaml
generation_config:
  temperature: 0.05        # 极低温度确保一致性
  max_output_tokens: 12288 # 支持长文章
  top_p: 0.7              # 适度限制词汇范围
  top_k: 30               # 集中词汇选择
```

### 快速批量处理
```yaml
timeout: 90               # 较短超时
max_retries: 2           # 减少重试次数
generation_config:
  temperature: 0.2
  max_output_tokens: 6144 # 限制输出长度
  top_p: 0.8
  top_k: 40
```

### 复杂内容处理
```yaml
timeout: 240             # 延长超时
max_retries: 5          # 增加重试
generation_config:
  temperature: 0.1
  max_output_tokens: 16384 # 支持超长内容
  top_p: 0.9              # 增加词汇丰富度
  top_k: 50
```

### A/B 测试配置

#### 配置 A - 保守型
```yaml
generation_config:
  temperature: 0.05
  top_p: 0.6
  top_k: 25
```

#### 配置 B - 平衡型
```yaml
generation_config:
  temperature: 0.15
  top_p: 0.8
  top_k: 40
```

## 监控和优化

### 关键指标
- **成功率**: 目标 > 85%
- **平均处理时间**: 目标 < 2 分钟/URL
- **内容质量**: YAML 格式正确率 > 95%
- **重试率**: 目标 < 30%

### 优化策略

#### 提高成功率
1. 增加 `timeout` 和 `max_retries`
2. 降低 `temperature` 提高一致性
3. 调整 `top_p` 和 `top_k` 平衡质量

#### 提高处理速度
1. 减少 `timeout` 和 `max_retries`
2. 降低 `max_output_tokens`
3. 优化重试延迟参数

#### 提高内容质量
1. 使用低 `temperature` (0.05-0.1)
2. 适中的 `top_p` (0.7-0.8)
3. 合理的 `top_k` (30-50)

## 使用方法

### 创建自定义配置
```bash
# 复制默认配置
cp config/settings.yaml config/my_tuned_settings.yaml

# 编辑参数
vim config/my_tuned_settings.yaml

# 使用自定义配置运行
python3 main.py --config config/my_tuned_settings.yaml
```

### 参数验证
```bash
# 验证配置正确性
python3 test_gemini_client.py
```

## 注意事项

1. **成本控制**: 高 `max_output_tokens` 和频繁重试会增加 API 成本
2. **质量平衡**: 过低的 `temperature` 可能导致内容过于机械化
3. **超时设置**: 过短的 `timeout` 会增加失败率
4. **批量处理**: 大量 URL 处理时建议使用保守的重试配置

## 故障排除

### 常见问题

#### 大量超时错误
- 增加 `timeout` 值
- 检查网络连接
- 降低 `max_output_tokens`

#### YAML 格式错误频繁
- 降低 `temperature` 值
- 调整提示词模板
- 检查 `top_p` 和 `top_k` 设置

#### 内容质量差
- 使用更严格的生成参数
- 优化提示词模板
- 增加内容长度要求

#### API 费用过高
- 减少 `max_retries`
- 降低 `max_output_tokens`
- 使用更短的 `timeout`