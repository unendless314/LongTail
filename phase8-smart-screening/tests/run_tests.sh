#!/bin/bash
"""
Phase8 智能筛选测试套件执行脚本

运行所有测试并生成报告
"""

echo "🧪 Phase8 智能筛选 - 测试套件"
echo "============================================"

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 计数器
PASSED=0
FAILED=0
SKIPPED=0

# 测试结果数组
declare -a TEST_RESULTS

run_test() {
    local test_name="$1"
    local test_file="$2"
    local requires_api="$3"
    
    echo -e "\n📋 运行测试: $test_name"
    echo "----------------------------------------"
    
    # 检查API密钥要求
    if [ "$requires_api" = "true" ]; then
        if [ -z "$OPENAI_API_KEY" ] && [ -z "$ANTHROPIC_API_KEY" ]; then
            echo -e "${YELLOW}⏭️  跳过 (需要API密钥): $test_name${NC}"
            SKIPPED=$((SKIPPED + 1))
            TEST_RESULTS+=("SKIP: $test_name - 需要API密钥")
            return
        fi
    fi
    
    # 运行测试
    if python3 "$test_file"; then
        echo -e "${GREEN}✅ 通过: $test_name${NC}"
        PASSED=$((PASSED + 1))
        TEST_RESULTS+=("PASS: $test_name")
    else
        echo -e "${RED}❌ 失败: $test_name${NC}"
        FAILED=$((FAILED + 1))
        TEST_RESULTS+=("FAIL: $test_name")
    fi
}

# 切换到测试目录
cd "$(dirname "$0")"

echo "🔍 环境检查..."
if [ -n "$OPENAI_API_KEY" ]; then
    echo "✅ 找到 OPENAI_API_KEY"
fi
if [ -n "$ANTHROPIC_API_KEY" ]; then
    echo "✅ 找到 ANTHROPIC_API_KEY"
fi
if [ -z "$OPENAI_API_KEY" ] && [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "⚠️  未找到API密钥，将跳过真实API测试"
fi

# 单元测试 (不需要API)
echo -e "\n🧬 单元测试"
echo "============================================"

run_test "批量推理模式对比" "stage1/batch_mode_test.py" false
run_test "数据一致性压力测试" "stage1/data_consistency_test.py" false
run_test "动态批次大小防呆" "stage1/dynamic_batch_size_test.py" false

# 基础设施测试
echo -e "\n🗃️ 基础设施测试"
echo "============================================"

run_test "RSS源管理集成测试" "rss_sources/rss_integration_test.py" false
run_test "存储系统集成测试" "storage/storage_integration_test.py" false

# 真实API测试
echo -e "\n🚀 真实环境测试"  
echo "============================================"

run_test "真实LLM API测试" "stage1/real_data_test.py" true

# 集成测试  
echo -e "\n🔗 集成测试"
echo "============================================"

run_test "端到端集成测试" "integration/integration_test.py" true

# 生成测试报告
echo -e "\n📊 测试报告"
echo "============================================"
echo -e "总测试数: $((PASSED + FAILED + SKIPPED))"
echo -e "${GREEN}✅ 通过: $PASSED${NC}"
echo -e "${RED}❌ 失败: $FAILED${NC}"
echo -e "${YELLOW}⏭️  跳过: $SKIPPED${NC}"

echo -e "\n📋 详细结果:"
for result in "${TEST_RESULTS[@]}"; do
    if [[ $result == PASS:* ]]; then
        echo -e "  ${GREEN}$result${NC}"
    elif [[ $result == FAIL:* ]]; then
        echo -e "  ${RED}$result${NC}"
    else
        echo -e "  ${YELLOW}$result${NC}"
    fi
done

# 成功率计算
if [ $((PASSED + FAILED)) -gt 0 ]; then
    success_rate=$((PASSED * 100 / (PASSED + FAILED)))
    echo -e "\n🎯 成功率: $success_rate%"
else
    echo -e "\n⚠️  没有运行任何测试"
fi

# 退出代码
if [ $FAILED -gt 0 ]; then
    echo -e "\n${RED}❌ 测试套件执行失败${NC}"
    exit 1
else
    echo -e "\n${GREEN}🎉 测试套件执行成功${NC}"
    exit 0
fi