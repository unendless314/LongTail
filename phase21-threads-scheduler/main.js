#!/usr/bin/env node

const fs = require('fs');
const path = require('path');
const moment = require('moment-timezone');

// 載入模組
const Config = require('./src/config');
const ThreadsClient = require('./src/threadsClient');
const FileParser = require('./src/fileParser');
const PostExecutor = require('./src/scheduler');

class ThreadsSchedulerApp {
    constructor() {
        this.config = null;
        this.client = null;
        this.parser = null;
        this.executor = null;
        this.startTime = new Date();
    }

    async run() {
        try {
            console.log('🚀 Threads 自動排程發文系統啟動中...\n');

            // 1. 載入配置
            await this.loadConfiguration();

            // 2. 基礎配置驗證
            this.validateConfiguration();

            // 3. 初始化客戶端
            this.initializeClients();

            // 4-5. Token 有效性檢查和狀態顯示
            await this.validateTokenAndShowStatus();

            // 6. 掃描 posts/ 目錄
            const files = await this.scanPostsDirectory();

            if (files.length === 0) {
                console.log('📝 沒有發現待處理檔案，程式結束');
                return;
            }

            // 7. 解析檔案（保持檔案分組）
            const filePlansDict = await this.parseAllFiles(files);

            if (Object.keys(filePlansDict).length === 0) {
                console.log('📝 沒有有效的發文內容，程式結束');
                return;
            }

            // 8. 檢查時間有效性，標記過期檔案
            this.checkAllTimeValidity(filePlansDict);

            // 9-11. 執行發文計劃
            const executionResults = await this.executor.executeFilePlans(filePlansDict);

            // 12. 顯示 Session API 用量統計
            this.displaySessionUsage();

            const successfulFiles = executionResults.filter(result => result.success).map(result => result.filePath);
            const failedFiles = executionResults.filter(result => !result.success);

            if (failedFiles.length > 0) {
                console.log('⚠️  以下檔案發文未全部成功，已保留原檔案以供重試:');
                failedFiles.forEach(({ filePath, failedPosts }) => {
                    const fileName = path.basename(filePath);
                    console.log(`   - ${fileName} (${failedPosts} 則失敗)`);
                });
                console.log();
            }

            // 13. 處理已發文檔案
            await this.processCompletedFiles(successfulFiles);

            // 14. 記錄完成日誌
            this.logCompletion();

            console.log('✅ 所有發文計劃執行完成！');

        } catch (error) {
            console.error('❌ 程式執行失敗:', error.message);
            console.error('詳細錯誤:', error.stack);
            process.exit(1);
        }
    }

    async loadConfiguration() {
        try {
            console.log('📋 載入配置檔案...');
            this.config = new Config();
            console.log('✅ 配置檔案載入成功');
        } catch (error) {
            throw new Error(`配置載入失敗: ${error.message}`);
        }
    }

    validateConfiguration() {
        try {
            console.log('🔍 驗證配置設定...');
            this.config.validateConfig();
            console.log('✅ 配置驗證通過');
        } catch (error) {
            throw new Error(`配置驗證失敗: ${error.message}`);
        }
    }

    initializeClients() {
        try {
            console.log('🔧 初始化系統模組...');

            this.client = new ThreadsClient(this.config);
            this.parser = new FileParser(this.config);
            this.executor = new PostExecutor(this.client, this.config);

            console.log('✅ 系統模組初始化完成');
        } catch (error) {
            throw new Error(`模組初始化失敗: ${error.message}`);
        }
    }

    async validateTokenAndShowStatus() {
        try {
            console.log('🔐 驗證 Threads API Token...');

            const tokenValidation = await this.client.validateToken();

            if (!tokenValidation.success) {
                throw new Error(`Token 驗證失敗: ${tokenValidation.error}`);
            }

            if (!tokenValidation.isValid) {
                throw new Error('Token 已過期，請更新環境變數中的 Token');
            }

            // 顯示 Token 狀態
            console.log('✅ Token 驗證成功');
            console.log(`📅 Token 剩餘有效期：${tokenValidation.remainingDays} 天`);

            if (tokenValidation.shouldWarn) {
                console.log('⚠️  Token 即將過期，請準備更新');
            }

            // 顯示系統資訊
            console.log(`🕐 當前時間：${moment().tz(this.config.timezone).format('YYYY-MM-DD HH:mm:ss')} (${this.config.timezone})`);
            console.log(`⚙️  發文間隔：${this.config.postInterval} 秒`);
            console.log(`📝 日誌等級：${this.config.logLevel}`);
            console.log();

        } catch (error) {
            throw new Error(`Token 檢查失敗: ${error.message}`);
        }
    }

    async scanPostsDirectory() {
        console.log('📁 掃描發文目錄...');

        const files = [];
        const csvDir = this.config.getAbsolutePath(this.config.settings.paths.posts_csv);
        const jsonDir = this.config.getAbsolutePath(this.config.settings.paths.posts_json);

        // 掃描 CSV 檔案
        if (fs.existsSync(csvDir)) {
            const csvFiles = fs.readdirSync(csvDir)
                .filter(file => path.extname(file).toLowerCase() === '.csv')
                .map(file => path.join(csvDir, file));
            files.push(...csvFiles);
        }

        // 掃描 JSON 檔案
        if (fs.existsSync(jsonDir)) {
            const jsonFiles = fs.readdirSync(jsonDir)
                .filter(file => path.extname(file).toLowerCase() === '.json')
                .map(file => path.join(jsonDir, file));
            files.push(...jsonFiles);
        }

        console.log(`📄 發現 ${files.length} 個檔案待處理`);

        if (files.length > 0) {
            console.log('檔案清單:');
            files.forEach((file, index) => {
                console.log(`  ${index + 1}. ${path.basename(file)}`);
            });
            console.log();
        }

        return files;
    }

    async parseAllFiles(files) {
        console.log('📖 解析檔案內容...');

        const filePlansDict = {};
        let totalPosts = 0;

        for (const filePath of files) {
            try {
                console.log(`   解析: ${path.basename(filePath)}`);

                const result = await this.parser.parseFile(filePath);

                if (result.success && result.data.length > 0) {
                    filePlansDict[filePath] = result.data;
                    totalPosts += result.data.length;

                    const summary = this.parser.getFileSummary(result);
                    console.log(`     ✅ ${summary.totalPosts} 則貼文, ${summary.postsWithImages} 則含圖片, ${summary.postsWithSchedule} 則有排程`);
                } else {
                    console.log(`     ⚠️  檔案為空或格式錯誤，跳過`);
                }

            } catch (error) {
                console.log(`     ❌ 解析失敗: ${error.message}`);
                // 繼續處理其他檔案
            }
        }

        console.log(`📊 總計 ${Object.keys(filePlansDict).length} 個有效檔案，${totalPosts} 則貼文\n`);

        return filePlansDict;
    }

    checkAllTimeValidity(filePlansDict) {
        console.log('⏰ 檢查時間排程...');

        let hasWarnings = false;

        Object.entries(filePlansDict).forEach(([filePath, posts]) => {
            const fileName = path.basename(filePath);

            posts.forEach((post, index) => {
                if (post.time && post.time.length > 0) {
                    const timeCheck = this.executor.checkTimeValidity(post.time);

                    if (timeCheck.shouldWarn) {
                        console.log(`⚠️  ${fileName} 第 ${index + 1} 則: ${timeCheck.message}`);
                        hasWarnings = true;
                    }
                }
            });

            // 檢查跨日發文
            const crossDayWarnings = this.executor.detectCrossDayPosts(posts);
            if (crossDayWarnings.length > 0) {
                crossDayWarnings.forEach(warning => {
                    console.log(`⚠️  ${fileName}: ${warning.message}`);
                });
                hasWarnings = true;
            }
        });

        if (!hasWarnings) {
            console.log('✅ 時間排程檢查通過');
        }

        console.log();
    }

    displaySessionUsage() {
        const usage = this.client.getSessionUsage();
        const endTime = new Date();
        const duration = Math.round((endTime - this.startTime) / 1000);

        console.log('\n=== 執行統計 ===');
        console.log(`📊 ${usage.message}`);
        console.log(`⏱️  執行時間: ${Math.floor(duration / 60)} 分 ${duration % 60} 秒`);
        console.log(`📅 完成時間: ${moment().tz(this.config.timezone).format('YYYY-MM-DD HH:mm:ss')}`);
    }

    async processCompletedFiles(files) {
        if (!this.config.settings.file_processing.backup_processed) {
            console.log('📁 檔案保持原位置（未啟用備份功能）');
            return;
        }

        if (!files || files.length === 0) {
            console.log('📁 沒有成功的檔案需要備份');
            return;
        }

        console.log('\n📁 處理已完成檔案...');

        const processedDir = this.config.getAbsolutePath(this.config.settings.paths.processed);

        // 確保 processed 目錄存在
        if (!fs.existsSync(processedDir)) {
            fs.mkdirSync(processedDir, { recursive: true });
        }

        for (const filePath of files) {
            try {
                const fileName = path.basename(filePath);
                const timestamp = moment().format('YYYY-MM-DD_HH-mm-ss');
                const backupFileName = `${timestamp}_${fileName}`;
                const backupPath = path.join(processedDir, backupFileName);

                // 複製檔案到 processed 目錄
                fs.copyFileSync(filePath, backupPath);

                // 根據設定決定是否刪除原檔案
                if (this.config.settings.file_processing.delete_after_post) {
                    fs.unlinkSync(filePath);
                    console.log(`   ✅ 已移動: ${fileName} → processed/${backupFileName}`);
                } else {
                    console.log(`   ✅ 已備份: ${fileName} → processed/${backupFileName}`);
                }

            } catch (error) {
                console.log(`   ❌ 處理失敗: ${path.basename(filePath)} - ${error.message}`);
            }
        }
    }

    logCompletion() {
        const completionMessage = `Threads 發文系統執行完成 - ${moment().tz(this.config.timezone).format('YYYY-MM-DD HH:mm:ss')}`;

        if (this.executor && this.executor.logger) {
            this.executor.logger.info(completionMessage);
        }

        // 清理舊日誌檔案
        if (this.config.settings.logging.auto_cleanup) {
            this.cleanupOldLogs();
        }
    }

    cleanupOldLogs() {
        try {
            const logDir = this.config.getAbsolutePath(this.config.settings.paths.logs);
            const retentionDays = this.config.settings.logging.retention_days;

            if (!fs.existsSync(logDir)) return;

            const files = fs.readdirSync(logDir);
            const cutoffDate = moment().subtract(retentionDays, 'days');

            let cleanedCount = 0;

            files.forEach(file => {
                const filePath = path.join(logDir, file);
                const stats = fs.statSync(filePath);
                const fileDate = moment(stats.mtime);

                if (fileDate.isBefore(cutoffDate)) {
                    fs.unlinkSync(filePath);
                    cleanedCount++;
                }
            });

            if (cleanedCount > 0) {
                console.log(`🧹 清理了 ${cleanedCount} 個過期日誌檔案`);
            }

        } catch (error) {
            console.log(`⚠️  日誌清理失敗: ${error.message}`);
        }
    }
}

// 全域錯誤處理
process.on('uncaughtException', (error) => {
    console.error('💥 未捕獲的異常:', error.message);
    console.error(error.stack);
    process.exit(1);
});

process.on('unhandledRejection', (reason, promise) => {
    console.error('💥 未處理的 Promise 拒絕:', reason);
    process.exit(1);
});

// 優雅退出處理
process.on('SIGINT', () => {
    console.log('\n🛑 收到中斷信號，程式即將退出...');
    process.exit(0);
});

process.on('SIGTERM', () => {
    console.log('\n🛑 收到終止信號，程式即將退出...');
    process.exit(0);
});

// 主程式入口
async function main() {
    const app = new ThreadsSchedulerApp();
    await app.run();
}

// 執行程式
if (require.main === module) {
    main().catch((error) => {
        console.error('❌ 程式執行失敗:', error.message);
        process.exit(1);
    });
}

module.exports = ThreadsSchedulerApp;