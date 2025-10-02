#!/usr/bin/env node
/**
 * 自動為 JSON 檔案的第一則貼文添加時間戳記
 *
 * 使用方式：
 *   node scripts/add-timestamps.js [options]
 *
 * 選項：
 *   --start-time HH:mm   指定開始時間（選填，預設為下一個整點）
 *   --interval N         檔案間隔分鐘數（預設：60）
 *   --dir PATH           JSON 檔案目錄（預設：posts/json）
 *   --dry-run            模擬執行，不實際修改檔案
 */

const fs = require('fs');
const path = require('path');

// 計算下一個整點時間
function getNextFullHour() {
  const now = new Date();
  const next = new Date(now);

  // 設定為下一個整點
  next.setHours(now.getHours() + 1);
  next.setMinutes(0);
  next.setSeconds(0);
  next.setMilliseconds(0);

  return next;
}

// 解析命令列參數
function parseArgs() {
  const args = process.argv.slice(2);
  const options = {
    startTime: null, // null 表示使用下一個整點
    interval: 60,
    dir: path.join(__dirname, '../posts/json'),
    dryRun: false
  };

  for (let i = 0; i < args.length; i++) {
    switch (args[i]) {
      case '--start-time':
        options.startTime = args[++i];
        break;
      case '--interval':
        options.interval = parseInt(args[++i]);
        break;
      case '--dir':
        options.dir = args[++i];
        break;
      case '--dry-run':
        options.dryRun = true;
        break;
      case '--help':
      case '-h':
        console.log(`
自動為 JSON 檔案的第一則貼文添加時間戳記

使用方式：
  node scripts/add-timestamps.js [options]

選項：
  --start-time HH:mm   指定開始時間（選填，預設為下一個整點）
  --interval N         檔案間隔分鐘數（預設：60）
  --dir PATH           JSON 檔案目錄（預設：posts/json）
  --dry-run            模擬執行，不實際修改檔案
  --help, -h           顯示此說明

範例：
  # 使用預設值（自動計算下一個整點開始，每小時一個檔案）
  node scripts/add-timestamps.js

  # 指定明天早上9點開始
  node scripts/add-timestamps.js --start-time "2025-10-02 09:00"

  # 使用下一個整點，但間隔改為30分鐘
  node scripts/add-timestamps.js --interval 30

  # 模擬執行，不實際修改檔案
  node scripts/add-timestamps.js --dry-run
        `);
        process.exit(0);
    }
  }

  return options;
}

// 解析自訂時間字串（支援 "YYYY-MM-DD HH:mm" 或 "HH:mm" 格式）
function parseCustomTime(timeStr) {
  if (!timeStr) return null;

  // 完整格式：YYYY-MM-DD HH:mm
  if (timeStr.includes(' ') && timeStr.length > 10) {
    const [datePart, timePart] = timeStr.split(' ');
    const [year, month, day] = datePart.split('-').map(Number);
    const [hours, minutes] = timePart.split(':').map(Number);

    const date = new Date(year, month - 1, day, hours, minutes, 0, 0);
    return date;
  }

  // 簡短格式：HH:mm（使用今天或明天）
  if (timeStr.includes(':')) {
    const [hours, minutes] = timeStr.split(':').map(Number);
    const now = new Date();
    const date = new Date(now.getFullYear(), now.getMonth(), now.getDate(), hours, minutes, 0, 0);

    // 如果指定時間已過，使用明天
    if (date <= now) {
      date.setDate(date.getDate() + 1);
    }

    return date;
  }

  return null;
}

// 計算時間戳記
function calculateTimestamp(startDate, fileIndex, intervalMinutes) {
  const date = new Date(startDate);
  date.setMinutes(date.getMinutes() + (fileIndex * intervalMinutes));

  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  const hour = String(date.getHours()).padStart(2, '0');
  const minute = String(date.getMinutes()).padStart(2, '0');
  const second = String(date.getSeconds()).padStart(2, '0');

  return `${year}-${month}-${day} ${hour}:${minute}:${second}`;
}

// 格式化顯示時間
function formatDisplayTime(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  const hour = String(date.getHours()).padStart(2, '0');
  const minute = String(date.getMinutes()).padStart(2, '0');

  const now = new Date();
  const isToday = date.toDateString() === now.toDateString();
  const isTomorrow = date.toDateString() === new Date(now.getTime() + 86400000).toDateString();

  let dateLabel = `${year}-${month}-${day}`;
  if (isToday) dateLabel += ' (今天)';
  if (isTomorrow) dateLabel += ' (明天)';

  return `${dateLabel} ${hour}:${minute}`;
}

// 處理單一 JSON 檔案
function processJsonFile(filePath, timestamp, dryRun) {
  try {
    const content = fs.readFileSync(filePath, 'utf8');
    const data = JSON.parse(content);

    if (!Array.isArray(data) || data.length === 0) {
      console.warn(`⚠️  ${path.basename(filePath)} - 檔案格式錯誤或為空`);
      return false;
    }

    // 檢查第一則是否已有時間
    if (data[0].time && data[0].time.trim() !== '') {
      console.log(`⏭️  ${path.basename(filePath)} - 已有時間 (${data[0].time})，跳過`);
      return false;
    }

    // 更新第一則的時間
    data[0].time = timestamp;

    if (dryRun) {
      console.log(`🔍 [模擬] ${path.basename(filePath)} - 將設定為 ${timestamp}`);
      return true;
    }

    // 寫回檔案（保持格式美觀）
    fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf8');
    console.log(`✅ ${path.basename(filePath)} - 已設定為 ${timestamp}`);
    return true;

  } catch (error) {
    console.error(`❌ ${path.basename(filePath)} - 處理失敗: ${error.message}`);
    return false;
  }
}

// 主程式
function main() {
  const options = parseArgs();

  // 決定開始時間
  let startDate;
  if (options.startTime) {
    startDate = parseCustomTime(options.startTime);
    if (!startDate) {
      console.error(`❌ 無效的時間格式: ${options.startTime}`);
      console.error(`   支援格式: "YYYY-MM-DD HH:mm" 或 "HH:mm"`);
      process.exit(1);
    }
  } else {
    startDate = getNextFullHour();
  }

  const now = new Date();
  const minutesUntilStart = Math.round((startDate - now) / 60000);

  console.log('\n📅 批次添加時間戳記工具\n');
  console.log(`執行時間: ${formatDisplayTime(now)}`);
  console.log(`開始發布: ${formatDisplayTime(startDate)} ${minutesUntilStart > 0 ? `(${minutesUntilStart} 分鐘後)` : ''}`);
  console.log(`檔案間隔: ${options.interval} 分鐘`);
  console.log(`目錄: ${options.dir}`);
  console.log(`模式: ${options.dryRun ? '🔍 模擬執行' : '✏️  實際執行'}\n`);

  // 檢查目錄是否存在
  if (!fs.existsSync(options.dir)) {
    console.error(`❌ 目錄不存在: ${options.dir}`);
    process.exit(1);
  }

  // 讀取所有 JSON 檔案並排序
  const files = fs.readdirSync(options.dir)
    .filter(file => file.endsWith('.json'))
    .sort();

  if (files.length === 0) {
    console.log('📭 目錄中沒有找到 JSON 檔案');
    process.exit(0);
  }

  console.log(`找到 ${files.length} 個 JSON 檔案\n`);

  // 處理每個檔案
  let processedCount = 0;
  let skippedCount = 0;
  let errorCount = 0;

  files.forEach((file, index) => {
    const filePath = path.join(options.dir, file);
    const timestamp = calculateTimestamp(startDate, index, options.interval);

    const result = processJsonFile(filePath, timestamp, options.dryRun);

    if (result === true) {
      processedCount++;
    } else if (result === false) {
      skippedCount++;
    } else {
      errorCount++;
    }
  });

  // 顯示摘要
  console.log('\n📊 執行摘要：');
  console.log(`  ✅ 成功處理: ${processedCount}`);
  console.log(`  ⏭️  跳過: ${skippedCount}`);
  console.log(`  ❌ 錯誤: ${errorCount}`);

  if (options.dryRun) {
    console.log('\n💡 這是模擬執行，沒有實際修改檔案。移除 --dry-run 以實際執行。');
  } else if (processedCount > 0) {
    console.log(`\n✨ 完成！第一個檔案將在 ${minutesUntilStart} 分鐘後發布。`);
  }
}

// 執行
main();
