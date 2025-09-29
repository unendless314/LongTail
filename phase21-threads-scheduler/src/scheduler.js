const winston = require('winston');
const path = require('path');
const moment = require('moment-timezone');

class PostExecutor {
    constructor(threadsClient, config) {
        this.client = threadsClient;
        this.config = config;
        this.logger = this.createLogger();
        this.timezone = config.timezone;
        this.postInterval = config.postInterval;
    }

    createLogger() {
        const logDir = this.config.getAbsolutePath(this.config.settings.paths.logs);
        const logLevel = this.config.logLevel;

        return winston.createLogger({
            level: logLevel,
            format: winston.format.combine(
                winston.format.timestamp({ format: 'YYYY-MM-DD HH:mm:ss' }),
                winston.format.printf(({ timestamp, level, message, module }) => {
                    const moduleTag = module ? `[${module}]` : '[scheduler]';
                    return `[${timestamp}] [${level.toUpperCase()}] ${moduleTag} ${message}`;
                })
            ),
            transports: [
                new winston.transports.Console({
                    format: winston.format.colorize({ all: true })
                }),
                new winston.transports.File({
                    filename: path.join(logDir, `${moment().format('YYYY-MM-DD')}.log`)
                })
            ]
        });
    }

    async executeFilePlans(filePlansDict) {
        try {
            this.logger.info(`開始執行發文計劃，共 ${Object.keys(filePlansDict).length} 個檔案`);

            // 排序檔案
            const sortedFiles = this.sortFilesByPriority(filePlansDict);

            // 顯示執行摘要
            this.displayExecutionSummary(filePlansDict, sortedFiles);

            const results = [];

            // 按順序執行每個檔案
            for (let i = 0; i < sortedFiles.length; i++) {
                const { filePath } = sortedFiles[i];
                const posts = filePlansDict[filePath];

                this.logger.info(`開始處理檔案: ${path.basename(filePath)} (${posts.length} 則貼文)`);

                let executionResult = { success: false, failedPosts: posts.length };

                try {
                    executionResult = await this.executeSingleFilePlan(filePath, posts);

                    if (executionResult.success) {
                        this.logger.info(`檔案處理完成: ${path.basename(filePath)}`);
                    } else {
                        this.logger.warn(`檔案 ${path.basename(filePath)} 有 ${executionResult.failedPosts} 則貼文失敗，保留原檔案以供重試`);
                    }
                } catch (error) {
                    this.logger.error(`檔案處理失敗: ${path.basename(filePath)} - ${error.message}`);
                }

                results.push({
                    filePath,
                    success: executionResult.success,
                    failedPosts: executionResult.failedPosts
                });

                // 檔案間的間隔 - 如果不是最後一個檔案
                if (i < sortedFiles.length - 1) {
                    await this.waitForInterval(5); // 檔案間間隔 5 秒
                }
            }

            this.logger.info('所有檔案處理完成');

            return results;

        } catch (error) {
            this.logger.error(`執行發文計劃失敗: ${error.message}`);
            throw error;
        }
    }

    async executeSingleFilePlan(filePath, postsList) {
        let previousThreadId = null;
        let mainThreadId = null; // 主貼文ID，所有後續貼文都回覆到這裡
        let threadBroken = false;
        let fileSucceeded = true;
        let failedPosts = 0;

        for (let i = 0; i < postsList.length; i++) {
            const post = postsList[i];
            const isFirstPost = i === 0;
            const postNumber = i + 1;
            let postSucceeded = false;

            try {
                // 時間排程處理
                if (post.time) {
                    const timeCheck = this.checkTimeValidity(post.time);

                    if (timeCheck.isExpired) {
                        this.logger.warn(`貼文 ${postNumber} 時間已過期 (${timeCheck.message})，立即執行`);
                    } else {
                        this.logger.info(`等待貼文 ${postNumber} 排程時間: ${post.time}`);
                        await this.waitForScheduledTime(post.time);
                    }
                } else if (!isFirstPost) {
                    // 非第一則貼文且無指定時間，使用間隔
                    this.logger.info(`等待貼文間隔 ${this.postInterval} 秒`);
                    await this.waitForInterval(this.postInterval);
                }

                // 決定 replyToId 參數
                let replyToId = null;
                if (!isFirstPost && !threadBroken) {
                    if (previousThreadId) {
                        replyToId = previousThreadId;
                    } else if (mainThreadId) {
                        replyToId = mainThreadId;
                    }

                    if (replyToId) {
                        this.logger.info(`貼文 ${postNumber} 將回覆到上一則 Thread: ${replyToId}`);
                    }
                }

                // 執行發文
                this.logger.info(`發布貼文 ${postNumber}/${postsList.length}: ${post.content.substring(0, 50)}...`);

                const result = await this.client.postSingleThread(
                    post.content,
                    post.image || null,
                    replyToId,
                    {
                        rootThreadId: isFirstPost ? null : mainThreadId,
                        label: `貼文 ${postNumber}`
                    }
                );

                if (result.success) {
                    this.logger.info(`貼文 ${postNumber} 發布成功 - Thread ID: ${result.threadId}`);
                    previousThreadId = result.threadId;
                    postSucceeded = true;
                    threadBroken = false;

                    // 如果是第一則貼文，設定為主 Thread ID
                    if (isFirstPost) {
                        mainThreadId = result.threadId;
                        if (postsList.length > 1) {
                            this.logger.info(`開始連續發文序列，主 Thread ID: ${result.threadId}`);
                        }
                    }
                } else {
                    const errorMessage = result.error || 'Unknown error';
                    const isTransient = result.transient === true;

                    if (isTransient) {
                        this.logger.warn(`貼文 ${postNumber} 暫時無法完成串接: ${errorMessage}`);
                    } else {
                        this.logger.error(`貼文 ${postNumber} 發布失敗: ${errorMessage}`);
                    }

                    // 如果不是第一則，標記 Thread 中斷
                    if (!isFirstPost) {
                        threadBroken = true;
                        this.logger.warn('Thread 串接中斷，後續貼文將以獨立發文方式處理');
                    }

                    if (!isTransient) {
                        // 重試機制
                        const retryTarget = previousThreadId || mainThreadId || null;
                        const retryResult = await this.retryFailedPost(post, postNumber, retryTarget);
                        if (retryResult && retryResult.success) {
                            previousThreadId = retryResult.threadId;
                            postSucceeded = true;

                            // 如果是第一則貼文重試成功，設定為主 Thread ID
                            if (isFirstPost) {
                                mainThreadId = retryResult.threadId;
                                if (postsList.length > 1) {
                                    this.logger.info(`重試成功，開始連續發文序列，主 Thread ID: ${retryResult.threadId}`);
                                }
                            } else {
                                threadBroken = false; // 非第一則重試成功，重新嘗試串接
                            }
                        }
                    }
                }

            } catch (error) {
                this.logger.error(`貼文 ${postNumber} 處理錯誤: ${error.message}`);
                threadBroken = true;
            }

            if (!postSucceeded) {
                fileSucceeded = false;
                failedPosts += 1;
            }
        }

        return {
            success: fileSucceeded,
            failedPosts: failedPosts
        };
    }

    sortFilesByPriority(filePlansDict) {
        const files = Object.keys(filePlansDict).map(filePath => {
            const posts = filePlansDict[filePath];

            // 根據 PRD：第一則貼文的時間決定整個檔案的執行順序
            let firstPostTime = null;
            if (posts.length > 0 && posts[0].time && posts[0].time.length > 0) {
                firstPostTime = new Date(posts[0].time);
            }

            return {
                filePath: filePath,
                firstPostTime: firstPostTime,
                isImmediate: firstPostTime === null
            };
        });

        // 排序邏輯：
        // 1. 無時間檔案 (立即執行) 優先
        // 2. 有時間檔案按時間早晚排序
        // 3. 同時間檔案按檔名字母排序
        return files.sort((a, b) => {
            // 立即執行的檔案排在前面
            if (a.isImmediate && !b.isImmediate) return -1;
            if (!a.isImmediate && b.isImmediate) return 1;

            // 都是立即執行，按檔名排序
            if (a.isImmediate && b.isImmediate) {
                return path.basename(a.filePath).localeCompare(path.basename(b.filePath));
            }

            // 都有時間，按時間排序
            if (a.firstPostTime && b.firstPostTime) {
                const timeDiff = a.firstPostTime.getTime() - b.firstPostTime.getTime();
                if (timeDiff !== 0) return timeDiff;

                // 時間相同，按檔名排序
                return path.basename(a.filePath).localeCompare(path.basename(b.filePath));
            }

            return 0;
        });
    }

    checkTimeValidity(targetTimeString) {
        const now = moment().tz(this.timezone);
        const targetTime = moment.tz(targetTimeString, this.timezone);

        if (!targetTime.isValid()) {
            return {
                isValid: false,
                isExpired: false,
                message: `無效的時間格式: ${targetTimeString}`,
                shouldWarn: true
            };
        }

        const diffMs = targetTime.diff(now);
        const diffHours = Math.abs(diffMs) / (1000 * 60 * 60);

        if (diffMs < 0) {
            // 過期時間
            let message;
            if (diffHours < 1) {
                message = `輕微過期 (${Math.floor(diffHours * 60)} 分鐘前)`;
            } else if (diffHours < 24) {
                message = `過期 ${Math.floor(diffHours)} 小時`;
            } else {
                message = `嚴重過期 (${Math.floor(diffHours / 24)} 天前)`;
            }

            return {
                isValid: true,
                isExpired: true,
                message: message,
                shouldWarn: true
            };
        } else {
            // 未來時間
            const diffDays = diffMs / (1000 * 60 * 60 * 24);

            return {
                isValid: true,
                isExpired: false,
                message: diffDays > 1 ? '跨日發文' : '正常排程',
                shouldWarn: diffDays > 1
            };
        }
    }

    displayExecutionSummary(filePlansDict, sortedFiles) {
        console.log('\n=== 執行計劃摘要 ===');

        const totalFiles = sortedFiles.length;
        const immediateFiles = sortedFiles.filter(f => f.isImmediate).length;
        const scheduledFiles = totalFiles - immediateFiles;

        console.log(`📁 檔案總數: ${totalFiles}`);
        console.log(`⚡ 立即執行: ${immediateFiles} 個檔案`);
        console.log(`⏰ 排程執行: ${scheduledFiles} 個檔案`);

        console.log('\n執行順序:');
        sortedFiles.forEach((file, index) => {
            const fileName = path.basename(file.filePath);
            const postCount = filePlansDict[file.filePath].length;
            const timeDisplay = file.isImmediate ?
                '立即執行' :
                moment(file.firstPostTime).tz(this.timezone).format('MM/DD HH:mm');

            console.log(`${index + 1}. ${fileName} (${postCount} 則貼文) - ${timeDisplay}`);
        });

        console.log('\n開始執行...\n');
    }

    async waitForScheduledTime(targetTimeString) {
        const now = moment().tz(this.timezone);
        const targetTime = moment.tz(targetTimeString, this.timezone);

        if (targetTime.isBefore(now)) {
            // 時間已過期，不需要等待
            return;
        }

        const totalWaitMs = targetTime.diff(now);
        const totalWaitMinutes = Math.ceil(totalWaitMs / (1000 * 60));

        if (totalWaitMinutes <= 1) {
            // 等待時間很短，直接等待
            await this.sleep(totalWaitMs);
            return;
        }

        // 長時間等待，顯示進度
        this.logger.info(`等待到排程時間: ${targetTime.format('YYYY-MM-DD HH:mm:ss')} (${totalWaitMinutes} 分鐘)`);

        let remainingMs = totalWaitMs;
        while (remainingMs > 60000) { // 超過 1 分鐘時顯示進度
            const remainingMinutes = Math.ceil(remainingMs / (1000 * 60));

            // 每分鐘更新進度
            process.stdout.write(`\r⏰ 等待中... 剩餘 ${remainingMinutes} 分鐘`);

            await this.sleep(60000); // 等待 1 分鐘
            remainingMs -= 60000;
        }

        // 等待剩餘時間
        if (remainingMs > 0) {
            process.stdout.write('\r⏰ 準備發文...     \n');
            await this.sleep(remainingMs);
        }
    }

    async waitForInterval(seconds) {
        if (seconds <= 0) return;

        this.logger.info(`等待 ${seconds} 秒間隔...`);

        if (seconds > 10) {
            // 長間隔顯示倒數
            for (let i = seconds; i > 0; i--) {
                if (i % 10 === 0 || i <= 5) {
                    process.stdout.write(`\r⏳ ${i} 秒...`);
                }
                await this.sleep(1000);
            }
            process.stdout.write('\r            \n');
        } else {
            await this.sleep(seconds * 1000);
        }
    }

    async retryFailedPost(post, postNumber, replyToId = null, maxRetries = 2) {
        for (let attempt = 1; attempt <= maxRetries; attempt++) {
            this.logger.warn(`重試貼文 ${postNumber} (第 ${attempt}/${maxRetries} 次)`);

            try {
                // 等待重試間隔
                await this.waitForInterval(this.config.retryDelay);

                const result = await this.client.postSingleThread(
                    post.content,
                    post.image || null,
                    replyToId // 盡量維持原串接結構
                );

                if (result.success) {
                    this.logger.info(`貼文 ${postNumber} 重試成功 - Thread ID: ${result.threadId}`);
                    return result;
                }

            } catch (error) {
                this.logger.error(`貼文 ${postNumber} 重試 ${attempt} 失敗: ${error.message}`);
            }
        }

        this.logger.error(`貼文 ${postNumber} 重試 ${maxRetries} 次後仍失敗，跳過`);
        return null;
    }

    sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    // 檢測跨日發文警告
    detectCrossDayPosts(posts) {
        const warnings = [];
        let previousDate = null;

        posts.forEach((post, index) => {
            if (post.time) {
                const postDate = moment.tz(post.time, this.timezone).format('YYYY-MM-DD');

                if (previousDate && postDate !== previousDate) {
                    warnings.push({
                        index: index,
                        message: `貼文 ${index + 1} 跨日發文: ${previousDate} → ${postDate}`
                    });
                }

                previousDate = postDate;
            }
        });

        return warnings;
    }

    // 取得執行統計
    getExecutionStats(filePlansDict) {
        let totalPosts = 0;
        let totalFiles = Object.keys(filePlansDict).length;
        let postsWithImages = 0;
        let scheduledPosts = 0;

        Object.values(filePlansDict).forEach(posts => {
            totalPosts += posts.length;
            postsWithImages += posts.filter(p => p.image && p.image.length > 0).length;
            scheduledPosts += posts.filter(p => p.time && p.time.length > 0).length;
        });

        return {
            totalFiles,
            totalPosts,
            postsWithImages,
            scheduledPosts,
            immediatePosts: totalPosts - scheduledPosts
        };
    }
}

module.exports = PostExecutor;
