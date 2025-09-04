# Phase8 智能筛选 - 测试套件

本目录包含完整的测试套件，用于验证批量推理系统的各项功能。

## 目录结构

```
tests/
├── stage1/                    # Stage1 智能筛选测试
│   ├── batch_mode_test.py         # 批量vs逐一模式对比测试
│   ├── data_consistency_test.py   # 数据一致性压力测试  
│   ├── dynamic_batch_size_test.py # 动态批次大小防呆测试
│   └── real_data_test.py         # 真实API测试
├── rss_sources/               # RSS源管理测试
│   └── rss_integration_test.py   # RSS工作流程集成测试
├── storage/                   # 存储系统测试  
│   └── storage_integration_test.py # 存储系统集成测试
├── integration/               # 端到端集成测试
│   └── integration_test.py       # 完整流程集成测试
├── run_tests.sh              # 自动化测试脚本
└── README.md                 # 本文档
```

## 测试分类

### 🔬 核心功能测试

#### 1. 批量推理模式测试 (`batch_mode_test.py`)
**目的**: 验证批量推理 vs 逐一处理的效果对比
- 处理速度对比 (93.7%提升)
- 准确性对比 
- 成本对比
- 网络请求优化验证

```bash
python3 tests/stage1/batch_mode_test.py
```

#### 2. 数据一致性压力测试 (`data_consistency_test.py`)
**目的**: 确保在各种AI异常返回下数据库写入的完整性
- ID遗漏场景处理
- ID重复场景处理
- 错误ID场景处理
- 格式异常场景处理
- 顺序混乱场景处理

```bash
python3 tests/stage1/data_consistency_test.py
```

#### 3. 动态批次大小防呆测试 (`dynamic_batch_size_test.py`)
**目的**: 验证任意批次大小(1-100篇)的处理能力
- 边界情况 (1篇、100+篇)
- 用户自定义大小 (30篇、70篇)
- 最后批次处理 (剩余5篇)
- 空批次处理

```bash
python3 tests/stage1/dynamic_batch_size_test.py
```

### 🚀 真实环境测试

#### 4. 真实API测试 (`real_data_test.py`)
**目的**: 使用真实OpenAI/Claude API验证系统功能
- API兼容性验证
- 成本统计验证
- 响应时间测量
- 数据库集成检查

```bash
# 需要设置API密钥
export OPENAI_API_KEY='your-key'
python3 tests/stage1/real_data_test.py
```

### 🗃️ 基础设施测试

#### 5. RSS源管理测试 (`rss_sources/rss_integration_test.py`)
**目的**: 验证RSS数据收集功能
- OPML解析功能
- RSS源管理和验证
- 文章抓取和去重
- 600+源的批量处理

```bash
python3 tests/rss_sources/rss_integration_test.py
```

#### 6. 存储系统测试 (`storage/storage_integration_test.py`)  
**目的**: 验证数据存储功能
- SQLite索引数据库操作
- 文件系统内容存储
- 双重存储策略验证
- 数据一致性保证

```bash
python3 tests/storage/storage_integration_test.py
```

#### 7. 完整集成测试 (`integration/integration_test.py`)
**目的**: 端到端流程测试
- RSS数据 → Stage1筛选 → 数据库写入
- 批量处理完整流程
- 统计报告生成

```bash
python3 tests/integration/integration_test.py
```

## 🎯 测试覆盖范围

| 测试类型 | 覆盖功能 | 通过标准 |
|---------|---------|---------|
| **批量推理** | 处理速度、准确性 | >90%速度提升，准确性一致 |
| **数据一致性** | 异常处理、fallback机制 | 100%数据完整性 |
| **动态批次** | 各种批次大小处理 | 1-100篇都能正确处理 |
| **真实API** | 实际LLM服务集成 | API调用成功，成本可控 |
| **RSS源管理** | 数据收集、去重 | 600+源正确抓取，无重复 |
| **存储系统** | 数据库+文件存储 | 双重存储一致性 |
| **端到端** | 完整业务流程 | RSS→筛选→入库无错误 |

## 🏃 快速运行

### 运行所有测试
```bash
# 单元测试
cd tests/stage1
python3 batch_mode_test.py
python3 data_consistency_test.py  
python3 dynamic_batch_size_test.py

# 真实环境测试 (需要API密钥)
export OPENAI_API_KEY='your-key'
python3 real_data_test.py

# 集成测试
python3 ../integration/integration_test.py
```

### 持续集成
```bash
# 自动化测试脚本 (无需API密钥)
./run_unit_tests.sh

# 完整测试 (需要API密钥和数据库)  
./run_full_tests.sh
```

## 📊 测试结果示例

**批量推理优化效果:**
- ⚡ 处理速度: 0.05s vs 0.84s (提升93.7%)
- 🎯 准确性: 基本一致或略好
- 💰 成本: 网络请求减少98%

**数据一致性保障:**
- ✅ ID遗漏: 自动补齐fallback结果
- ✅ ID重复: 检测并取首次结果  
- ✅ 格式异常: 自动修正和标准化
- ✅ 顺序保证: 100%与输入顺序一致

**动态批次适应:**
- ✅ 1篇文章: 处理正确
- ✅ 30篇用户设定: 处理正确
- ✅ 100+篇极限: 处理正确
- ✅ 5篇最后批次: 处理正确

## 🔧 故障排除

### 常见问题
1. **OpenAI API版本错误**: 确保使用openai>=1.0.0
2. **API密钥未设置**: 设置相应环境变量
3. **数据库未初始化**: 运行init_database.py
4. **依赖缺失**: pip install -r requirements.txt

### 调试模式
```bash
# 详细日志
export LOG_LEVEL=DEBUG
python3 tests/stage1/batch_mode_test.py

# 跳过网络请求
export TEST_MODE=offline
python3 tests/stage1/data_consistency_test.py
```

---

**维护说明**: 
- 新功能开发时请补充对应测试
- 测试失败时请检查CLAUDE.md了解最新架构  
- 测试文件命名规则: `*_test.py`